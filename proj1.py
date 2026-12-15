import csv
import json
import logging
import random
import os
import re
import time
from urllib.parse import quote, urljoin
from bs4 import BeautifulSoup
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from tqdm import tqdm

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("parser.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
}

BASE_LIST_URL = "https://math.spbu.ru/rus/all-depatment/npr-rating.html"
PURE_BASE_URL = "https://pureportal.spbu.ru"
JSON_FILE = 'publications.json'

def get_session():
    session = requests.Session()
    retry_strategy = Retry(
        total=10,
        backoff_factor=2,
        status_forcelist=[408, 429, 500, 502, 503, 504, 410],
        allowed_methods=["GET"]
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session

def fetch_soup(url, session):
    try:
        resp = session.get(url, headers=HEADERS, timeout=30)
        if resp.status_code in (404, 410):
            logging.warning(f"Страница не найдена или удалена ({resp.status_code}): {url}")
            return None
        resp.raise_for_status()
        resp.encoding = resp.apparent_encoding
        return BeautifulSoup(resp.text, "lxml")
    except Exception as e:
        logging.error(f"Ошибка при загрузке {url}: {e}")
        time.sleep(random.uniform(1, 3))
        return None

def parse_pure_profile_details(profile_url, session):
    """Парсит профиль Pure с пагинацией всех страниц публикаций."""
    if profile_url == "not_found":
        return {"interests": [], "projects": [], "publications": []}

    soup = fetch_soup(profile_url, session)
    if not soup:
        return {"interests": [], "projects": [], "publications": []}

    interests = []
    kw_blocks = soup.find_all(class_=re.compile(r"keyword|concept|tag", re.I))
    for kw in kw_blocks:
        text = kw.get_text(strip=True)
        if text and len(text) < 80 and text not in interests:
            interests.append(text)

    projects = []
    proj_links = soup.find_all("a", href=re.compile(r"/ru/projects/"))
    for p in proj_links:
        title = p.get_text(strip=True)
        if title and title not in projects:
            projects.append(title)

    all_publications = []

    # Извлекаем person_id из URL профиля
    person_id_match = re.search(r"/persons/([a-f0-9\-]+)/?$", profile_url)
    if not person_id_match:
        logging.warning(f"Не удалось извлечь person_id из URL: {profile_url}")
        return {"interests": interests, "projects": projects, "publications": all_publications}

    person_id = person_id_match.group(1)

    # Запрашиваем все страницы публикаций
    # Правильный URL: https://pureportal.spbu.ru/persons/{person_id}?limit=20&page={page}&person={person_id}&tab=publications
    page = 1
    seen_urls = set()  # Для отслеживания дубликатов
    max_pages = 50  # Защита от бесконечного цикла
    empty_pages_count = 0

    while page <= max_pages:
        publications_url = f"{PURE_BASE_URL}/persons/{person_id}?limit=20&page={page}&person={person_id}&tab=publications"

        soup_page = fetch_soup(publications_url, session)
        if not soup_page:
            break

        # Извлекаем публикации с текущей страницы
        pub_rows = soup_page.find_all("article", class_="publication-row")
        if not pub_rows:
            empty_pages_count += 1
            if empty_pages_count >= 3:  # 3 пустые страницы подряд — заканчиваем
                break
            page += 1
            continue

        new_publications_on_page = 0
        for row in pub_rows:
            title_link = row.find("a", href=re.compile(r"/publications/[a-f0-9\-]+$"))
            if not title_link:
                continue

            pub_url = urljoin(PURE_BASE_URL, title_link["href"])
            if pub_url in seen_urls:
                continue  # Уже видели эту публикацию

            seen_urls.add(pub_url)
            title = title_link.get_text(" ", strip=True)

            if not title or len(title) < 5:
                continue

            # Извлекаем год
            year_span = row.find("span", class_="record-year")
            year = year_span.get_text(strip=True) if year_span else ""

            # Извлекаем venue/тип (следующий span после года)
            venue = ""
            record_meta = row.find("div", class_="record-meta")
            if record_meta:
                spans = record_meta.find_all("span")
                for i, span in enumerate(spans):
                    if span.get_text(strip=True) == year and i + 1 < len(spans):
                        venue = spans[i + 1].get_text(strip=True)
                        break

            all_publications.append({
                "title": title,
                "year": year,
                "venue": venue,
                "url": pub_url,
            })
            new_publications_on_page += 1

        logging.info(f"Страница {page}: найдено {new_publications_on_page} новых публикаций")

        # Если на странице нет новых уникальных публикаций — заканчиваем
        if new_publications_on_page == 0:
            empty_pages_count += 1
            if empty_pages_count >= 2:
                break
        else:
            empty_pages_count = 0

        page += 1

    logging.info(f"Всего найдено {len(all_publications)} публикаций для {profile_url}")

    return {
        "interests": interests,
        "projects": projects,
        "publications": all_publications,
    }

def main():
    session = get_session()

    # 1. Загружаем СУЩЕСТВУЮЮ базу, чтобы не удалять старые данные
    if os.path.exists(JSON_FILE):
        with open(JSON_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Преобразуем в словарь по ФИО для удобства проверки
        data_map = {item["fio"]: item for item in data}
        logging.info(f"Загружена существующая база: {len(data_map)} записей.")
    else:
        data_map = {}
        logging.info("Файл базы не найден, начинаем с начала.")

    # 2. Загружаем базовый список преподавателей
    BASE_LIST_URL_local = "https://math.spbu.ru/rus/all-depatment/npr-rating.html"
    logging.info("ЭТАП 1: Загрузка таблицы преподавателей...")
    soup = fetch_soup(BASE_LIST_URL_local, session)
    if not soup:
        logging.error("Не удалось загрузить список преподавателей.")
        return

    table = soup.find("table")
    if not table:
        logging.error("Таблица на странице не найдена.")
        return

    rows = table.find_all("tr")
    teachers = []

    for row in rows[1:]:
        cols = [td.get_text(strip=True) for td in row.find_all(["td", "th"])]
        if len(cols) < 4:
            continue

        offset = 1 if cols[0].isdigit() else 0
        if len(cols) - offset < 4:
            continue

        fio = cols[offset]
        if fio in data_map:
            # Преподаватель уже есть в базе, пропускаем его парсинг
            # Но оставляем его данные в итоговом списке
            teachers.append({
                "FIO": fio,
                "Position": cols[offset + 1] if len(cols) > offset + 1 else "",
                "Department": cols[offset + 2] if len(cols) > offset + 2 else "",
                "Rating_Publications": cols[offset + 3] if len(cols) > offset + 3 else "0",
            })
            continue

        teachers.append({
            "FIO": fio,
            "Position": cols[offset + 1] if len(cols) > offset + 1 else "",
            "Department": cols[offset + 2] if len(cols) > offset + 2 else "",
            "Rating_Publications": cols[offset + 3] if len(cols) > offset + 3 else "0",
        })

    logging.info(f"Всего преподавателей в списке: {len(teachers)} (новых: {len(teachers) - sum(1 for t in teachers if t['FIO'] in data_map)})")

    # 3. Обрабатываем каждого преподавателя
    for row in tqdm(teachers, desc="Processing teachers"):
        fio = row["FIO"]
        dept = row["Department"]

        entry = data_map.get(fio)
        needs_profile = False
        needs_disciplines = False

        if not entry:
            needs_profile = True
            needs_disciplines = True
            entry = {
                "fio": fio,
                "department": dept,
                "pure_profile_url": "not_found",
                "interests": [],
                "projects": [],
                "publications": [],
                "disciplines": [],
                "supervised_works": []
            }
        else:
            # Проверяем, нужно ли обновить публикации/профиль
            if not entry.get("publications") and entry.get("pure_profile_url") != "not_found":
                needs_profile = True
            # Проверяем, нужно ли обновить дисциплины
            curr_disc = entry.get("disciplines", [])
            if not curr_disc or any("Дисциплины по профилю" in d for d in curr_disc):
                needs_disciplines = True

        # Парсим Pure при необходимости
        if needs_profile:
            p_url = search_pure_profile(fio, session)
            entry["pure_profile_url"] = p_url
            if p_url != "not_found":
                details = parse_pure_profile_details(p_url, session)
                entry["interests"] = details.get("interests", [])
                entry["projects"] = details.get("projects", [])
                entry["publications"] = details.get("publications", [])

        # Парсим расписание и реальные дисциплины при необходимости
        if needs_disciplines:
            real_disc = fetch_timetable_disciplines(fio, session)
            if real_disc:
                entry["disciplines"] = real_disc
            time.sleep(0.3)

        data_map[fio] = entry

    # 4. Сохраняем обновленную базу
    final_data = list(data_map.values())
    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(final_data, f, ensure_ascii=False, indent=2)

    total_teachers = len(data_map)
    found_profiles = sum(1 for r in final_data if r.get("pure_profile_url") and r.get("pure_profile_url") != "not_found")
    total_pubs = sum(len(r["publications"]) for r in final_data if "publications" in r)

    # Генерация отчета
    report_content = f"""# Отчет о сборе академических данных (Матмех СПбГУ)

- **Всего преподавателей в базе:** {total_teachers}
- **Найдено профилей в Pure СПбГУ:** {found_profiles}
- **Всего собрано публикаций из Pure:** {total_pubs}

## Созданные файлы
1. `publications.json` — полная база публикаций в формате JSON.
2. `parser.log` — журнал ошибок и сетевых запросов.
"""
    with open("report.md", "w", encoding="utf-8") as f:
        f.write(report_content)

    logging.info("Готово! Созданы файлы: publications.json, report.md")


def fetch_timetable_disciplines(fio, session):
    """Извлекает реальные преподаваемые дисциплины из расписания timetable.spbu.ru"""
    surname = fio.split()[0]
    search_url = f"https://timetable.spbu.ru/api/v1/educators/search/{surname}"
    try:
        r = session.get(search_url, timeout=15)
        if r.status_code != 200:
            return []
        data = r.json().get("Educators", [])
        target_id = None
        for ed in data:
            if ed.get("FullName", "").strip().lower() == fio.strip().lower():
                target_id = ed.get("Id")
                break
        if not target_id and data:
            if len(data) == 1:
                target_id = data[0].get("Id")
        if not target_id:
            return []

        ev_url = f"https://timetable.spbu.ru/EducatorEvents/{target_id}"
        r_ev = session.get(ev_url, timeout=15, cookies={"_culture": "ru-RU"})
        if r_ev.status_code != 200:
            return []

        soup = BeautifulSoup(r_ev.text, "lxml")
        disciplines = set()
        for div in soup.find_all(class_="studyevent-subject"):
            txt = div.get_text(strip=True)
            clean = re.sub(
                r',\s*(зачёт|экзамен|практическое занятие|лекция|семинар|текущий контроль|пересдача|комиссия|сам\. работа).*$',
                '', txt, flags=re.IGNORECASE
            )
            clean = re.sub(r'Подгруппа\s*\d+', '', clean).strip()
            if clean and len(clean) > 2:
                disciplines.add(clean)
        return sorted(list(disciplines))
    except Exception as e:
        logging.warning(f"Ошибка при получении дисциплин из расписания для {fio}: {e}")
        return []

def search_pure_profile(fio, session):
    parts = fio.split()
    surname = parts[0] if parts else fio
    first_name = parts[1] if len(parts) > 1 else ""
    middle_name = parts[2] if len(parts) > 2 else ""

    # Поиск по полному ФИО (фамилия + имя + отчество) для точности
    search_query = f"{surname} {first_name} {middle_name}".strip()
    search_url = f"{PURE_BASE_URL}/search?q={quote(search_query)}&section=persons"
    soup = fetch_soup(search_url, session)
    time.sleep(5.0)
    if not soup:
        return "not_found"

    person_links = soup.find_all("a", href=re.compile(r"/persons/"))
    for link in person_links:
        link_text = link.get_text(" ", strip=True).lower()
        # Строгая проверка: все три части ФИО должны присутствовать
        has_surname = surname.lower() in link_text
        has_first_name = first_name.lower() in link_text
        has_middle_name = middle_name.lower() in link_text if middle_name else True

        if has_surname and has_first_name and has_middle_name:
            # Дополнительная проверка: заходим в профиль и смотрим кафедру
            profile_url = urljoin(PURE_BASE_URL, link["href"])
            if _verify_profile_department(profile_url, session):
                return profile_url
    return "not_found"


def _verify_profile_department(profile_url, session):
    """Проверяет, что профиль принадлежит преподавателю с нужной кафедрой (МатМех/СПбГУ)"""
    soup = fetch_soup(profile_url, session)
    time.sleep(2.0)
    if not soup:
        return False
    text = soup.get_text(" ", strip=True).lower()
    # Ключевые слова, указывающие на МатМех/Информатику/Физику/Математику СПбГУ
    mathmech_keywords = [
        "математик", "физик", "информатик", "механик",
        "кафедра", "спбгу", "санкт-петербургский государственный университет",
        "mathematics", "physics", "computer science", "informatics",
        "applied mathematics", "software engineering", "matmech"
    ]
    # Исключающие слова (психология, медицина, экономика и т.д.)
    exclude_keywords = [
        "психолог", "психология", "medical", "medicine", "клиник", "больница",
        "экономик", "экономика", "менеджмент", "юрид", "право", "law",
        "филолог", "историк", "социолог", "политолог", "journalism", "media",
        "art", "design", "архитект", "биолог", "химик", "геолог"
    ]
    for kw in exclude_keywords:
        if kw in text:
            return False
    for kw in mathmech_keywords:
        if kw in text:
            return True
    # Если не нашли явных маркеров — считаем подозрительным
    return False


if __name__ == "__main__":
    main()
