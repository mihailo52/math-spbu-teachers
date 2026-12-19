#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Обновление данных преподавателей Матмеха СПбГУ:
- строгая сверка персон на Pure Portal и публикаций;
- сбор ВКР с diploma.spbu.ru/gp;
- сохранение только работ с точным совпадением ФИО руководителя.

Запуск:
    python proj1.py
Опционально:
    python proj1.py --skip-pure
    python proj1.py --skip-diploma
    python proj1.py --dry-run
"""

import argparse
import csv
import json
import logging
import os
import random
import re
import tempfile
import time
import unicodedata
from urllib.parse import urljoin, urlparse, parse_qs, urlencode, urlunparse

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_FILE = os.path.join(BASE_DIR, "publications.json")
CSV_FILE = os.path.join(BASE_DIR, "01_teachers_base.csv")
LOG_FILE = os.path.join(BASE_DIR, "parser.log")
REPORT_FILE = os.path.join(BASE_DIR, "report.md")

PURE_BASE_URL = "https://pureportal.spbu.ru"
PURE_SEARCH_URL = PURE_BASE_URL + "/search"
DIPLOMA_URL = "https://diploma.spbu.ru/gp"

REQUEST_DELAY = (0.55, 0.90)
TIMEOUT = 35
MAX_PURE_PAGES = 100
MAX_DIPLOMA_PAGES = 100

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; SPbU-MatMech-ResearchCatalog/2.0; "
        "+https://github.com/mihailo52/math-spbu-teachers)"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
}


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(),
        ],
        force=True,
    )


def make_session():
    session = requests.Session()
    retry = Retry(
        total=4,
        connect=4,
        read=3,
        status=4,
        backoff_factor=1.2,
        status_forcelist=(408, 429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET"]),
        respect_retry_after_header=True,
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=8, pool_maxsize=8)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update(HEADERS)
    return session


def fetch(session, url, params=None):
    """GET с вежливой задержкой. None означает сетевую/HTTP-ошибку."""
    try:
        response = session.get(url, params=params, timeout=TIMEOUT)
        time.sleep(random.uniform(*REQUEST_DELAY))
        if response.status_code >= 400:
            logging.warning("HTTP %s: %s", response.status_code, response.url)
            return None
        response.encoding = response.apparent_encoding or "utf-8"
        return response
    except requests.RequestException as exc:
        logging.error("Ошибка запроса %s: %s", url, exc)
        time.sleep(random.uniform(1.0, 2.0))
        return None


def soup_from_response(response):
    return BeautifulSoup(response.text, "lxml") if response is not None else None


def norm_name(value):
    """Нормализация ФИО: Unicode, регистр, ё/е, пробелы и пунктуация."""
    value = unicodedata.normalize("NFKC", str(value or "")).casefold().replace("ё", "е")
    value = re.sub(r"[^\w\s-]", " ", value, flags=re.UNICODE)
    return " ".join(value.split())


def name_tokens(value):
    return tuple(norm_name(value).replace("-", " ").split())


def exact_full_name_match(expected, candidate):
    """
    Полное совпадение набора токенов ФИО. Порядок допускает формат
    «Фамилия, Имя Отчество», но частичные совпадения не принимаются.
    """
    a, b = name_tokens(expected), name_tokens(candidate)
    return bool(a and b and len(a) == len(b) and sorted(a) == sorted(b))


def page_text_name_candidates(soup):
    """Извлекает наиболее вероятные заголовки ФИО со страницы Pure."""
    candidates = []
    for selector in ("h1", "h2.person-name", ".person-details h1",
                     ".person-details h2", ".rendering_person .title"):
        for node in soup.select(selector):
            value = node.get_text(" ", strip=True)
            if value and value not in candidates:
                candidates.append(value)
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    if title:
        candidates.append(title.split("|")[0].strip())
    return candidates


def verify_pure_profile(profile_url, fio, session):
    response = fetch(session, profile_url)
    soup = soup_from_response(response)
    if not soup:
        return False, "profile_unavailable"
    candidates = page_text_name_candidates(soup)
    # Дополнительно рассматриваем хлебные крошки и метаданные, но не весь
    # текст страницы: публикации и соавторы не должны влиять на идентичность.
    for node in soup.select(".person-name, .portal_personal_details, "
                            ".rendering_person .rendering_metadata, "
                            "[itemprop='name']"):
        text = node.get_text(" ", strip=True)
        if text and len(text) < 180:
            candidates.append(text)
    if any(exact_full_name_match(fio, candidate) for candidate in candidates):
        return True, "exact_name"
    return False, "name_not_verified: " + " | ".join(candidates[:4])


def search_pure_profiles(fio, session):
    """Ищет кандидатов по полному ФИО; возвращает только точные профили."""
    response = fetch(
        session,
        PURE_SEARCH_URL,
        params={"q": fio, "section": "persons"},
    )
    soup = soup_from_response(response)
    if not soup:
        return [], "search_unavailable"

    links = soup.find_all("a", href=re.compile(r"/(?:ru/|en/)?persons/"))
    urls = []
    for link in links:
        href = link.get("href", "")
        if not href:
            continue
        url = urljoin(PURE_BASE_URL, href)
        if "/persons/" in url and url not in urls:
            urls.append(url)

    verified = []
    rejected = []
    for url in urls:
        ok, reason = verify_pure_profile(url, fio, session)
        if ok:
            verified.append(url)
        else:
            rejected.append((url, reason))

    if len(verified) > 1:
        return verified, "ambiguous_exact_profiles"
    if not verified:
        return [], "no_exact_profile"
    return verified, "exact_profile"


def extract_publication_rows(soup):
    rows = soup.select("article.publication-row")
    if not rows:
        rows = soup.select(".publication-row")
    publications = []
    for row in rows:
        link = row.find("a", href=re.compile(r"/publications/"))
        if not link:
            continue
        title = link.get_text(" ", strip=True)
        if not title or len(title) < 3:
            continue
        year_node = row.select_one("span.record-year, .record-year")
        year = year_node.get_text(" ", strip=True) if year_node else ""
        venue = ""
        meta = row.select_one("div.record-meta, .record-meta")
        if meta:
            spans = meta.find_all("span")
            for index, span in enumerate(spans):
                if span.get_text(" ", strip=True) == year and index + 1 < len(spans):
                    venue = spans[index + 1].get_text(" ", strip=True)
                    break
        publications.append({
            "title": title,
            "year": year,
            "venue": venue,
            "url": urljoin(PURE_BASE_URL, link["href"]),
        })
    return publications


def parse_pure_profile(profile_url, session):
    """Собирает профиль и все страницы публикаций; success=False при сбое."""
    first_response = fetch(session, profile_url)
    first_soup = soup_from_response(first_response)
    if not first_soup:
        return None

    interests = []
    for node in first_soup.find_all(class_=re.compile(r"keyword|concept|tag", re.I)):
        value = node.get_text(" ", strip=True)
        if value and len(value) < 100 and value not in interests:
            interests.append(value)

    projects = []
    for node in first_soup.find_all("a", href=re.compile(r"/(?:ru/)?projects/")):
        value = node.get_text(" ", strip=True)
        if value and value not in projects:
            projects.append(value)

    match = re.search(r"/persons/([a-f0-9-]+)", profile_url, re.I)
    if not match:
        logging.warning("Не удалось извлечь UUID Pure из %s", profile_url)
        return None
    person_id = match.group(1)

    publications, seen = [], set()
    for page in range(1, MAX_PURE_PAGES + 1):
        url = f"{PURE_BASE_URL}/persons/{person_id}"
        response = fetch(session, url, params={
            "limit": 20, "page": page, "person": person_id, "tab": "publications"
        })
        page_soup = soup_from_response(response)
        if not page_soup:
            return None
        page_items = extract_publication_rows(page_soup)
        added = 0
        for item in page_items:
            key = item["url"] or (item["title"], item["year"])
            if key not in seen:
                seen.add(key)
                publications.append(item)
                added += 1
        if not page_items or added == 0:
            break
    else:
        logging.warning("Достигнут лимит страниц Pure (%s): %s", MAX_PURE_PAGES, profile_url)

    return {
        "interests": interests,
        "projects": projects,
        "publications": publications,
    }


def publication_signature(items):
    return {
        (norm_name(item.get("title")), str(item.get("year", "")).strip(),
         item.get("url", "").strip())
        for item in (items or [])
    }


def diploma_column_map(header_cells):
    labels = [norm_name(cell.get_text(" ", strip=True)) for cell in header_cells]
    result = {}
    patterns = {
        "student": r"обучающ|студент|выпускник",
        "program": r"образовательн.*программ|программ",
        "title": r"названи|тема",
        "supervisor": r"научн.*руковод|руководител",
        "status": r"статус",
        "year": r"год",
    }
    for key, pattern in patterns.items():
        for index, label in enumerate(labels):
            if re.search(pattern, label):
                result[key] = index
                break
    return result


def find_next_page(soup, current_url):
    for link in soup.find_all("a", href=True):
        label = norm_name(link.get_text(" ", strip=True))
        rel = " ".join(link.get("rel", [])).casefold()
        if ("next" in rel or "след" in label or label in ("далее", ">", "»", "›")):
            target = urljoin(current_url, link["href"])
            if target != current_url:
                return target
    return None


def extract_diploma_page(soup, page_url):
    tables = soup.find_all("table")
    for table in tables:
        rows = table.find_all("tr")
        if len(rows) < 2:
            continue
        header_row = next((row for row in rows if row.find_all("th")), rows[0])
        headers = header_row.find_all(["th", "td"])
        columns = diploma_column_map(headers)
        required = {"student", "program", "title", "supervisor", "status", "year"}
        if not required.issubset(columns):
            continue

        works = []
        header_index = rows.index(header_row)
        for row in rows[header_index + 1:]:
            cells = row.find_all(["td", "th"])
            if not cells:
                continue
            values = {}
            for key, index in columns.items():
                values[key] = cells[index].get_text(" ", strip=True) if index < len(cells) else ""
            if values.get("title") and values.get("supervisor"):
                year_match = re.search(r"\b(?:19|20)\d{2}\b", values["year"])
                works.append({
                    "student": values["student"],
                    "program": values["program"],
                    "title": values["title"],
                    "supervisor": values["supervisor"],
                    "status": values["status"],
                    "year": int(year_match.group(0)) if year_match else values["year"],
                })
        return works, True
    return [], False


def fetch_supervised_works(fio, session):
    """
    Поиск по фамилии даёт более широкий результат (в т.ч. Бартенев /
    Барташевич); в итог попадают только строки с точным ФИО в колонке
    «Научный руководитель».
    """
    surname = fio.split()[0]
    params = {
        "sort": "name",
        "direction": "asc",
        "name": "",
        "title": "",
        "editor": surname,
        "dp_id": "",
        "status": "",
        "year": "",
    }
    next_url = DIPLOMA_URL
    next_params = params
    visited, all_rows = set(), []
    parsed_any_table = False

    for _ in range(MAX_DIPLOMA_PAGES):
        response = fetch(session, next_url, params=next_params)
        next_params = None
        if not response:
            return None, "request_failed"
        current_url = response.url
        if current_url in visited:
            break
        visited.add(current_url)
        soup = soup_from_response(response)
        if not soup:
            return None, "invalid_html"
        rows, recognized = extract_diploma_page(soup, current_url)
        parsed_any_table = parsed_any_table or recognized
        all_rows.extend(rows)
        following = find_next_page(soup, current_url)
        if not following:
            break
        next_url = following
    else:
        logging.warning("Достигнут лимит страниц дипломного портала для %s", fio)

    if not parsed_any_table:
        return None, "table_structure_not_recognized"

    # Никаких совпадений по фамилии/инициалам: только полное ФИО из колонки.
    exact_rows = [
        work for work in all_rows
        if exact_full_name_match(fio, work.get("supervisor", ""))
    ]
    dedup = {}
    for work in exact_rows:
        key = (
            norm_name(work["student"]), norm_name(work["title"]),
            norm_name(work["supervisor"]), str(work["year"])
        )
        dedup[key] = work

    result = list(dedup.values())
    result.sort(
        key=lambda work: int(work["year"]) if str(work["year"]).isdigit() else -1,
        reverse=True,
    )
    return result, "ok"


def atomic_json_write(path, data):
    directory = os.path.dirname(path)
    fd, temp_path = tempfile.mkstemp(prefix=".publications-", suffix=".json", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temp_path, path)
    except Exception:
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        raise


def load_teachers():
    if not os.path.exists(JSON_FILE):
        raise FileNotFoundError(f"Не найден {JSON_FILE}")
    with open(JSON_FILE, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError("Ожидался JSON-массив преподавателей")
    seen = set()
    for entry in data:
        fio = entry.get("fio")
        if not fio or fio in seen:
            raise ValueError(f"Пустое или повторяющееся ФИО в JSON: {fio!r}")
        seen.add(fio)
        entry.setdefault("publications", [])
        entry.setdefault("supervised_works", [])
        entry.setdefault("interests", [])
        entry.setdefault("projects", [])
        entry.setdefault("disciplines", [])
    return data


def write_report(stats):
    content = f"""# Отчёт об обновлении каталога Матмеха СПбГУ

Дата запуска: {time.strftime('%Y-%m-%d %H:%M:%S')}

## Pure Portal

- Проверено преподавателей: {stats['pure_checked']}
- Найдено однозначных точных профилей: {stats['pure_profiles']}
- Не найдено / ФИО не подтверждено: {stats['pure_unverified']}
- Неоднозначных профилей: {stats['pure_ambiguous']}
- Расхождений в публикациях: {stats['pure_discrepancies']}
- Исправлено списков публикаций: {stats['pure_fixed']}
- Ошибок загрузки/парсинга: {stats['pure_errors']}

## Выпускные квалификационные работы

- Проверено преподавателей: {stats['diploma_checked']}
- Преподавателей с подтверждёнными ВКР: {stats['diploma_with_works']}
- Подтверждённых ВКР: {stats['diploma_total_works']}
- Ошибок / неизвестной структуры источника: {stats['diploma_errors']}

Сортировка `supervised_works`: год по убыванию.

## Важное замечание

Публикации и ВКР учитываются раздельно. В `supervised_works` записываются только строки,
для которых ФИО в колонке «Научный руководитель» полностью совпало с ФИО преподавателя
после нормализации регистра, пробелов и `ё/е`. При невозможности подтвердить источник
предыдущие публикации сохраняются, а не заменяются пустым результатом.
"""
    with open(REPORT_FILE, "w", encoding="utf-8") as handle:
        handle.write(content)


def main():
    parser = argparse.ArgumentParser(description="Обновление каталога преподавателей Матмеха СПбГУ")
    parser.add_argument("--skip-pure", action="store_true", help="Не обращаться к Pure Portal")
    parser.add_argument("--skip-diploma", action="store_true", help="Не обращаться к diploma.spbu.ru")
    parser.add_argument("--dry-run", action="store_true", help="Не сохранять JSON, только проверить и залогировать")
    args = parser.parse_args()

    setup_logging()
    teachers = load_teachers()
    session = make_session()
    stats = collections_default_stats()

    logging.info("Загружено преподавателей: %d", len(teachers))

    # Pure: каждый из 295 профилей проверяется заново, независимо от заполненности.
    if not args.skip_pure:
        for entry in teachers:
            fio = entry["fio"]
            stats["pure_checked"] += 1
            old_url = entry.get("pure_profile_url", "not_found")
            profile_url = None

            if old_url and old_url != "not_found":
                ok, reason = verify_pure_profile(old_url, fio, session)
                if ok:
                    profile_url = old_url
                else:
                    logging.warning("Pure: профиль не подтверждён для %s (%s)", fio, reason)

            if not profile_url:
                candidates, status = search_pure_profiles(fio, session)
                if status == "ambiguous_exact_profiles" or len(candidates) > 1:
                    stats["pure_ambiguous"] += 1
                    logging.warning("Pure: неоднозначные точные профили для %s: %s", fio, candidates)
                    continue
                if len(candidates) == 1:
                    profile_url = candidates[0]
                else:
                    stats["pure_unverified"] += 1
                    logging.warning("Pure: профиль не найден/не подтверждён для %s (%s)", fio, status)
                    continue

            stats["pure_profiles"] += 1
            details = parse_pure_profile(profile_url, session)
            if details is None:
                stats["pure_errors"] += 1
                logging.error("Pure: не удалось полностью собрать профиль %s (%s)", fio, profile_url)
                continue

            old_pubs = entry.get("publications", [])
            new_pubs = details["publications"]
            if publication_signature(old_pubs) != publication_signature(new_pubs):
                stats["pure_discrepancies"] += 1
                logging.warning(
                    "Pure: расхождение для %s: было %d, стало %d",
                    fio, len(old_pubs), len(new_pubs)
                )
                if not args.dry_run:
                    entry["publications"] = new_pubs
                    stats["pure_fixed"] += 1
            if not args.dry_run:
                entry["pure_profile_url"] = profile_url
                entry["interests"] = details["interests"]
                entry["projects"] = details["projects"]

    # ВКР: при ошибке источника старое значение не подменяем пустым списком.
    if not args.skip_diploma:
        for entry in teachers:
            fio = entry["fio"]
            stats["diploma_checked"] += 1
            works, status = fetch_supervised_works(fio, session)
            if works is None:
                stats["diploma_errors"] += 1
                logging.error("ВКР: не удалось проверить %s (%s)", fio, status)
                continue
            stats["diploma_with_works"] += bool(works)
            stats["diploma_total_works"] += len(works)
            if not args.dry_run:
                entry["supervised_works"] = works
            logging.info("ВКР: %s — %d подтверждённых работ", fio, len(works))

    if not args.dry_run:
        atomic_json_write(JSON_FILE, teachers)
        write_report(stats)
    logging.info("Итог: %s", stats)


def collections_default_stats():
    return {
        "pure_checked": 0, "pure_profiles": 0, "pure_unverified": 0,
        "pure_ambiguous": 0, "pure_discrepancies": 0, "pure_fixed": 0,
        "pure_errors": 0, "diploma_checked": 0, "diploma_with_works": 0,
        "diploma_total_works": 0, "diploma_errors": 0,
    }


if __name__ == "__main__":
    main()
