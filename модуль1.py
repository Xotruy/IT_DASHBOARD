import json
import sqlite3
import re
from bs4 import BeautifulSoup

TARGET_PROFESSIONS = [
    "system analyst", "системный аналитик",
    "it project manager", "менеджер it-проектов", "менеджер it проектов", "руководитель it",
    "product manager", "продакт-менеджер", "продакт менеджер",
    "technical writer", "технический писатель"
]

def create_database(db_name="vacancies.db"):
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vacancies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hh_id TEXT UNIQUE,
            name TEXT,
            employer TEXT,
            description TEXT,
            url TEXT,
            salary_from REAL,
            salary_to REAL,
            currency TEXT
        )
    ''')
    conn.commit()
    return conn

def is_target_vacancy(vacancy_name):
    name_lower = vacancy_name.lower()
    for prof in TARGET_PROFESSIONS:
        if prof in name_lower:
            return True
    return False

def extract_salary_from_text(html_desc):
    """Ищет вилку зарплат прямо в тексте описания с помощью регулярных выражений."""
    if not html_desc:
        return None, None, '₽'
        

    soup = BeautifulSoup(html_desc, 'html.parser')
    text = soup.get_text(separator=' ').lower()
    

    text = re.sub(r'(\d)\s+(?=\d)', r'\1', text)
    
    curr = '₽'
    s_from = None
    s_to = None


    match_range = re.search(r'(?:от\s*)?(\d{4,7})\s*[-—]\s*(?:до\s*)?(\d{4,7})\s*(?:руб|р\.|р|₽)', text)
    if match_range:
        s_from, s_to = int(match_range.group(1)), int(match_range.group(2))
        return s_from, s_to, curr


    match_from = re.search(r'от\s*(\d{4,7})\s*(?:руб|р\.|р|₽|на руки|до вычета)', text)
    if match_from:
        s_from = int(match_from.group(1))
        

    match_to = re.search(r'до\s*(\d{4,7})\s*(?:руб|р\.|р|₽|на руки|до вычета)', text)
    if match_to:
        s_to = int(match_to.group(1))


    if s_from or s_to:
        return s_from, s_to, curr


    return None, None, None

def process_and_load_data(file_path, conn):
    cursor = conn.cursor()
    count = 0
    
    with open(file_path, 'r', encoding='utf-8') as file:
        for line in file:
            try:
                data = json.loads(line.strip())
                
                if data.get("download_status") == "ok" and data.get("name"):
                    if is_target_vacancy(data["name"]):
                        
                        desc = data.get("description", "")
                        

                        salary_info = data.get("salary")
                        if salary_info:
                            s_from = salary_info.get("from")
                            s_to = salary_info.get("to")
                            curr = salary_info.get("currency", "₽")
                        else:
  
                            s_from, s_to, curr = extract_salary_from_text(desc)

                        cursor.execute('''
                            INSERT OR IGNORE INTO vacancies 
                            (hh_id, name, employer, description, url, salary_from, salary_to, currency)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            data.get("id"),
                            data.get("name"),
                            data.get("employer"),
                            desc,
                            data.get("url"),
                            s_from,
                            s_to,
                            curr
                        ))
                        count += 1
                        
                        if count % 500 == 0:
                            conn.commit()
            except json.JSONDecodeError:
                continue
                
    conn.commit()
    print(f"Успешно обработано и сохранено {count} целевых вакансий.")

if __name__ == "__main__":
    db_connection = create_database()
    file_name = 'hh_raw_vacancies.jsonl'
    print(f"Начинаем анализ файла {file_name}...")
    process_and_load_data(file_name, db_connection)
    db_connection.close()
