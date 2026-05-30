import json
import sqlite3

TARGET_PROFESSIONS = [
    "system analyst", "системный аналитик",
    "it project manager", "менеджер it-проектов", "менеджер it проектов", "руководитель it",
    "product manager", "продакт-менеджер", "продакт менеджер",
    "technical writer", "технический писатель"
]

def create_database(db_name="vacancies.db"):
    """Создает базу данных и таблицу для хранения вакансий."""
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vacancies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hh_id TEXT UNIQUE,
            name TEXT,
            employer TEXT,
            description TEXT,
            url TEXT
        )
    ''')
    conn.commit()
    return conn

def is_target_vacancy(vacancy_name):
    """Проверяет, относится ли вакансия к 7 категории."""
    name_lower = vacancy_name.lower()
    for prof in TARGET_PROFESSIONS:
        if prof in name_lower:
            return True
    return False

def process_and_load_data(file_path, conn):
    """Потоковое чтение JSONL файла и загрузка отфильтрованных данных в БД."""
    cursor = conn.cursor()
    count = 0
    
    with open(file_path, 'r', encoding='utf-8') as file:
        for line in file:
            try:
                data = json.loads(line.strip())
                
                if data.get("download_status") == "ok" and data.get("name"):
                    if is_target_vacancy(data["name"]):
                        cursor.execute('''
                            INSERT OR IGNORE INTO vacancies 
                            (hh_id, name, employer, description, url)
                            VALUES (?, ?, ?, ?, ?)
                        ''', (
                            data.get("id"),
                            data.get("name"),
                            data.get("employer"),
                            data.get("description"),
                            data.get("url")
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
