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
from collections import defaultdict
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
    value = unicodedata.normalize("NFKC", str(value or "")).casefold().replace("ё", "е")
    value = re.sub(r"[^\w\s-]", " ", value, flags=re.UNICODE)
    return " ".join(value.split())


def name_tokens(value):
    return tuple(norm_name(value).replace("-", " ").split())


def exact_full_name_match(expected, candidate):
    a, b = name_tokens(expected), name_tokens(candidate)
    # ФИО должны совпасть полностью; порядок слов может отличаться.
    return bool(len(a) in (2, 3) and len(a) == len(b) and sorted(a) == sorted(b))


def extract_person_id(url):
    match = re.search(r"\(([0-9a-f]{8}-[0-9a-f-]{27,})\)\.html", url, re.I)
    if not match:
        match = re.search(r"/persons/([0-9a-f]{8}-[0-9a-f-]{27,})", url, re.I)
    return match.group(1).lower() if match else None


def canonical_profile_url(url):
    person_id = extract_person_id(url)
    return f"{PURE_BASE_URL}/persons/{person_id}" if person_id else None


def department_match(expected, observed):
    """Консервативная проверка подразделения; отсутствие данных не считается совпадением."""
    e, o = norm_name(expected), norm_name(observed)
    if not e or not o:
        return False
    if e == o or e in o or o in e:
        return True
    # Сравниваем содержательные слова, не учитывая служебные «кафедра/отдел».
    stop = {"кафедра", "отдел", "департамент", "department", "chair", "of", "the"}
    et = {x for x in e.split() if x not in stop}
    ot = {x for x in o.split() if x not in stop}
    return bool(et and ot and (et <= ot or ot <= et))


def profile_metadata(soup):
    names = []
    for selector in ("h1", "h2.person-name", ".person-details h1",
                     ".person-details h2", ".rendering_person .title",
                     "[itemprop='name']"):
        for node in soup.select(selector):
            val = node.get_text(" ", strip=True)
            if val and len(val) < 180 and val not in names:
                names.append(val)
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    if title:
        names.append(title.split("|")[0].strip())

    departments = []
    for node in soup.select("a[href*='/organisations/'], .organisation, "
                            ".organizational-unit, .person-organisation, "
                            ".rendering_person .rendering_metadata"):
        val = node.get_text(" ", strip=True)
        if val and len(val) < 300 and val not in departments:
            departments.append(val)
    return names, departments


def verify_pure_profile(profile_url, fio, session, department=None):
    canonical = canonical_profile_url(profile_url)
    if not canonical:
        return False, "invalid_profile_url"
    response = fetch(session, profile_url)
    soup = soup_from_response(response)
    if not soup:
        return False, "profile_unavailable"
    names, departments = profile_metadata(soup)
    if not any(exact_full_name_match(fio, candidate) for candidate in names):
        return False, "name_not_verified: " + " | ".join(names[:4])
    if department:
        matches = [d for d in departments if department_match(department, d)]
        if not matches:
            return False, "department_not_verified: " + " | ".join(departments[:5])
    return True, "exact_name_and_department"


def search_pure_profiles(fio, session, department=None):
    urls = []
    # Актуальный Pure использует общий поиск /search?section=persons.
    # Старый /persons/search.html возвращает 404 и не является рабочим endpoint.
    search_urls = [
        (PURE_SEARCH_URL, {"q": fio, "section": "persons"}),
    ]
    for search_url, params in search_urls:
        response = fetch(session, search_url, params=params)
        soup = soup_from_response(response)
        if not soup:
            continue
        for link in soup.find_all("a", href=True):
            href = link["href"]
            if "/persons/" not in href:
                continue
            full = urljoin(PURE_BASE_URL, href)
            canonical = canonical_profile_url(full)
            if canonical and canonical not in urls:
                urls.append(canonical)

    verified = []
    for url in urls:
        ok, reason = verify_pure_profile(url, fio, session, department)
        if ok:
            verified.append(url)
        else:
            logging.info("Pure candidate rejected for %s: %s (%s)", fio, url, reason)
    if len(verified) > 1:
        return verified, "ambiguous_exact_profiles"
    if not verified:
        return [], "no_exact_name_and_department_profile"
    return verified, "exact_profile"


def extract_publication_rows(soup):
    """Извлекает записи по ссылкам на публикации, не привязываясь к одному CSS-классу."""
    publications, seen = [], set()
    for link in soup.find_all("a", href=True):
        href = link["href"]
        if not re.search(r"/publications/[0-9a-f-]{20,}", href, re.I):
            continue
        title = link.get_text(" ", strip=True)
        if not title or len(title) < 3:
            continue
        node = link
        best_text = ""
        for _ in range(6):
            if not getattr(node, "parent", None):
                break
            node = node.parent
            txt = node.get_text(" ", strip=True)
            if len(txt) > len(title) and len(txt) < 2500:
                best_text = txt
                if node.name in ("article", "li"):
                    break
        year_match = re.search(r"\b(?:19|20)\d{2}\b", best_text)
        url = urljoin(PURE_BASE_URL, href.split("?")[0])
        if url in seen:
            continue
        seen.add(url)
        publications.append({
            "title": title,
            "year": year_match.group(0) if year_match else "",
            "venue": "",
            "url": url,
        })
    return publications


def parse_pure_profile(profile_url, session):
    """Собирает профиль из актуальной вкладки ?tab=publications.

    Важно: Pure не поддерживает старые URL /publications.html и комбинацию
    ?page=0&limit=20&tab=publications. Страницы выдачи следует открывать по
    ссылкам пагинации, которые сам портал отдаёт в HTML.
    """
    canonical = canonical_profile_url(profile_url)
    person_id = extract_person_id(profile_url)
    if not canonical or not person_id:
        return None

    first_response = fetch(session, canonical)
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

    publications, seen = [], set()
    publications_url = canonical + "?tab=publications"
    queue = [publications_url]
    visited_pages = set()
    successful_pages = 0

    while queue and len(visited_pages) < MAX_PURE_PAGES:
        page_url = queue.pop(0)
        if page_url in visited_pages:
            continue
        visited_pages.add(page_url)
        response = fetch(session, page_url)
        soup = soup_from_response(response)
        if not soup:
            continue

        items = extract_publication_rows(soup)
        if items or re.search(r"результат|results|публикац", soup.get_text(" ", strip=True), re.I):
            successful_pages += 1
        for item in items:
            if item["url"] not in seen:
                seen.add(item["url"])
                publications.append(item)

        # Не конструируем параметры page/limit самостоятельно: используем
        # только ссылки пагинации, реально присутствующие в HTML Pure.
        for link in soup.find_all("a", href=True):
            href = link["href"].strip()
            if not href or href.startswith(("#", "javascript:")):
                continue
            target = urljoin(PURE_BASE_URL, href)
            parsed_target = urlparse(target)
            parsed_base = urlparse(canonical)
            if parsed_target.path.rstrip("/") != parsed_base.path.rstrip("/"):
                continue
            query = parse_qs(parsed_target.query)
            if query.get("tab", [""])[0] != "publications":
                continue
            # Ссылки должны отличаться параметрами страницы/смещения.
            if not any(key in query for key in ("page", "offset", "start", "limitstart")):
                continue
            if target not in visited_pages and target not in queue:
                queue.append(target)

    if not publications:
        logging.warning(
            "Pure: вкладка публикаций открыта, но записи не распознаны для %s; "
            "проверено страниц: %d", profile_url, successful_pages
        )
        return None

    logging.info("Pure: собрано публикаций: %d; страниц: %d; профиль: %s",
                 len(publications), successful_pages, profile_url)
    return {"interests": interests, "projects": projects, "publications": publications}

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


def diploma_page_links(soup, page_url):
    """Ссылки на страницы именно текущей выдачи ВКР."""
    containers = soup.select(
        "nav, .pagination, ul.pagination, .pager, [class*='pagination'], "
        "[aria-label*='pagination' i]"
    )
    anchors = []
    for container in containers:
        anchors.extend(container.find_all("a", href=True))
    anchors.extend(
        a for a in soup.find_all("a", href=True)
        if "next" in [str(x).lower() for x in a.get("rel", [])]
    )
    found = []
    page_keys = {"page", "p", "start", "offset", "limitstart", "pageindex",
                 "currentpage", "pagenumber", "paged"}
    for link in anchors:
        href = link.get("href", "").strip()
        if not href or href.startswith(("javascript:", "#", "mailto:")):
            continue
        target = urljoin(page_url, href)
        parsed, current = urlparse(target), urlparse(page_url)
        if parsed.netloc != current.netloc or parsed.path != current.path:
            continue
        # Ссылки пагинации иногда содержат только номер страницы.
        # Сохраняем фильтр editor и остальные параметры текущей выдачи.
        current_query = parse_qs(current.query, keep_blank_values=True)
        target_query = parse_qs(parsed.query, keep_blank_values=True)
        for key, value in current_query.items():
            target_query.setdefault(key, value)
        target = urlunparse(parsed._replace(query=urlencode(target_query, doseq=True)))
        parsed = urlparse(target)
        label = norm_name(link.get_text(" ", strip=True))
        query = parse_qs(parsed.query)
        is_page = (
            bool(page_keys.intersection(query))
            or "next" in [str(x).lower() for x in link.get("rel", [])]
            or label in {"далее", "следующая", "след", ">", "»", "›", "→"}
            or bool(re.fullmatch(r"\d+", label))
        )
        if is_page and target != page_url and target not in found:
            found.append(target)
    return found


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
                row_link = row.find("a", href=True)
                work_url = urljoin(page_url, row_link["href"]) if row_link else ""
                works.append({
                    "student": values["student"],
                    "program": values["program"],
                    "title": values["title"],
                    "supervisor": values["supervisor"],
                    "status": values["status"],
                    "year": int(year_match.group(0)) if year_match else values["year"],
                    "url": work_url,
                })
        return works, True
    return [], False


def fetch_supervised_works(fio, session):
    """
    Поиск по полному ФИО руководителя с обходом всех страниц пагинации.
    При ошибке/обрыве выдачи возвращает None: прежние данные сохраняются.
    """
    params = {
        "sort": "name", "direction": "asc", "name": "", "title": "",
        "editor": fio.strip(), "dp_id": "", "status": "", "year": "",
    }
    queue = [(DIPLOMA_URL, params)]
    visited, all_rows = set(), []
    parsed_any_table = False

    while queue and len(visited) < MAX_DIPLOMA_PAGES:
        next_url, next_params = queue.pop(0)
        response = fetch(session, next_url, params=next_params)
        if not response:
            return None, "request_failed"
        current_url = response.url
        if current_url in visited:
            continue
        visited.add(current_url)
        soup = soup_from_response(response)
        if not soup:
            return None, "invalid_html"

        rows, recognized = extract_diploma_page(soup, current_url)
        parsed_any_table = parsed_any_table or recognized
        all_rows.extend(rows)

        targets = diploma_page_links(soup, current_url)
        following = find_next_page(soup, current_url)
        if following and following not in targets:
            targets.append(following)
        for target in targets:
            if target not in visited and all(target != item[0] for item in queue):
                queue.append((target, None))

    if queue:
        logging.error("ВКР: достигнут лимит страниц для %s; выдача неполная", fio)
        return None, "page_limit_reached"
    if not parsed_any_table:
        return None, "table_structure_not_recognized"

    exact_rows = [
        work for work in all_rows
        if exact_full_name_match(fio, work.get("supervisor", ""))
    ]
    dedup = {}
    for work in exact_rows:
        key = (norm_name(work["student"]), norm_name(work["title"]),
               norm_name(work["supervisor"]), str(work["year"]))
        if key not in dedup or (not dedup[key].get("url") and work.get("url")):
            dedup[key] = work

    result = list(dedup.values())
    result.sort(key=lambda work: int(work["year"]) if str(work["year"]).isdigit() else -1,
                reverse=True)
    logging.info("ВКР: %s — страниц: %d; строк: %d; точных совпадений: %d",
                 fio, len(visited), len(all_rows), len(result))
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

    # Уже занятые Pure ID: запрещаем один профиль нескольким людям.
    existing_ids = defaultdict(set)
    for person in teachers:
        pid = extract_person_id(person.get("pure_profile_url", ""))
        if pid:
            existing_ids[pid].add(person["fio"])

    # Сигнатуры публикаций существующих профилей нужны для защиты от массового
    # копирования одного и того же набора между однофамильцами.
    existing_signatures = defaultdict(set)
    for person in teachers:
        signature = frozenset(p.get("url", "") for p in person.get("publications", []) if p.get("url"))
        if signature:
            existing_signatures[signature].add(person["fio"])

    # Pure: обновление только после проверки полного ФИО, подразделения и уникальности ID.
    if not args.skip_pure:
        for entry in teachers:
            fio = entry["fio"]
            stats["pure_checked"] += 1
            old_url = entry.get("pure_profile_url", "not_found")
            profile_url = None

            old_id = extract_person_id(old_url)
            if old_url and old_url != "not_found":
                if old_id and existing_ids.get(old_id, set()) - {fio}:
                    logging.warning("Pure: старый ID %s уже назначен другим людям: %s",
                                    old_id, sorted(existing_ids[old_id] - {fio}))
                else:
                    ok, reason = verify_pure_profile(old_url, fio, session, entry.get("department"))
                    if ok:
                        profile_url = canonical_profile_url(old_url)
                    else:
                        logging.warning("Pure: профиль не подтверждён для %s (%s)", fio, reason)

            if not profile_url:
                candidates, status = search_pure_profiles(fio, session, entry.get("department"))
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

            new_id = extract_person_id(profile_url)
            if not new_id or (existing_ids.get(new_id, set()) - {fio}):
                stats["pure_ambiguous"] += 1
                logging.error("Pure: ID профиля уже связан с другим преподавателем: %s / %s",
                              fio, profile_url)
                continue

            stats["pure_profiles"] += 1
            details = parse_pure_profile(profile_url, session)
            if details is None:
                stats["pure_errors"] += 1
                logging.error("Pure: не удалось полностью собрать профиль %s (%s)", fio, profile_url)
                continue

            old_pubs = entry.get("publications", [])
            new_pubs = details["publications"]
            if not new_pubs:
                stats["pure_errors"] += 1
                logging.warning("Pure: пустой/неподтверждённый список для %s; старые данные сохранены", fio)
                continue
            new_signature = frozenset(p.get("url", "") for p in new_pubs if p.get("url"))
            owners = existing_signatures.get(new_signature, set()) - {fio}
            if owners:
                stats["pure_ambiguous"] += 1
                logging.error("Pure: набор публикаций %s совпал с профилем(ями) %s; не обновляю",
                              fio, sorted(owners))
                continue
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
                existing_ids.setdefault(new_id, set()).add(fio)
                old_signature = frozenset(p.get("url", "") for p in old_pubs if p.get("url"))
                if old_signature in existing_signatures:
                    existing_signatures[old_signature].discard(fio)
                    if not existing_signatures[old_signature]:
                        del existing_signatures[old_signature]
                existing_signatures[new_signature].add(fio)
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
