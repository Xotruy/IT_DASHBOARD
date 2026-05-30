import os
import sqlite3
from модуль1 import is_target_vacancy, create_database, process_and_load_data
from модуль3 import clean_text, determine_profession, analyze_and_group

def test_mod1_basics():
    assert is_target_vacancy("System Analyst") == True
    assert is_target_vacancy("Водитель-курьер") == False

def test_mod1_processing():
    with open("fake_test.jsonl", "w", encoding="utf-8") as f:
        f.write('{"id": "1", "name": "System Analyst", "employer": "Test", "description": "test", "url": "http", "download_status": "ok"}\n')
        
    conn = create_database("test_temp.db")
    process_and_load_data("fake_test.jsonl", conn)
    conn.close()
    
    if os.path.exists("fake_test.jsonl"):
        os.remove("fake_test.jsonl")
    if os.path.exists("test_temp.db"):
        os.remove("test_temp.db")

def test_mod3_basics():
    assert clean_text("Опыт работы!") == "опыт работы"
    assert determine_profession("Системный аналитик") == "System Analyst"

def test_mod3_analytics():
    analyze_and_group()
    assert os.path.exists("dashboard_data.json")
