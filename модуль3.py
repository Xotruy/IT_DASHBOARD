import sqlite3
import json
import re
from collections import Counter
from bs4 import BeautifulSoup

PROFESSIONS = {
    "System Analyst": ["system analyst", "системный аналитик", "system analytics"],
    "IT Project Manager": ["project manager", "менеджер проектов", "руководитель проектов"],
    "Product Manager": ["product manager", "продакт", "product owner"],
    "Technical Writer": ["technical writer", "технический писатель"]
}

def clean_text(text):
    """Очистка текста от лишних символов для поиска похожести."""
    text = text.lower()
    text = re.sub(r'[^\w\s]', '', text) 
    return text.strip()

def determine_profession(vacancy_name):
    """Определяет к какому классу относится вакансия."""
    name_lower = vacancy_name.lower()
    for prof_class, keywords in PROFESSIONS.items():
        if any(keyword in name_lower for keyword in keywords):
            return prof_class
    return "Other"

def extract_requirements(html_desc):
    """Извлекает требования из HTML-описания."""
    soup = BeautifulSoup(html_desc, 'html.parser')
    reqs = []
    for header in soup.find_all(['strong', 'b', 'p']):
        text = header.get_text(strip=True).lower()
        if re.search(r'требования|ожидаем|от вас:|что мы ждем|опыт', text):
            ul = header.find_next('ul')
            if ul:
                reqs.extend([li.get_text(strip=True) for li in ul.find_all('li')])
    return list(dict.fromkeys(reqs))

def analyze_and_group():
    conn = sqlite3.connect('vacancies.db')
    cursor = conn.cursor()
    cursor.execute("SELECT name, description FROM vacancies")
    
    grouped_data = {prof: [] for prof in PROFESSIONS.keys()}
    
    print("Анализируем базу данных...")
    for row in cursor.fetchall():
        name, desc = row
        prof_class = determine_profession(name)
        
        if prof_class != "Other":
            reqs = extract_requirements(desc)
            cleaned_reqs = [clean_text(r) for r in reqs if len(r) > 5]
            grouped_data[prof_class].extend(cleaned_reqs)
            
    conn.close()

    
    dashboard_summary = {}
    for prof, reqs in grouped_data.items():
        
        counted_reqs = Counter(reqs)
                top_requirements = [item[0] for item in counted_reqs.most_common(10)]
        dashboard_summary[prof] = top_requirements

    with open('dashboard_data.json', 'w', encoding='utf-8') as f:
        json.dump(dashboard_summary, f, ensure_ascii=False, indent=4)
        
    print("Готово! Обобщенные классы вакансий сохранены в 'dashboard_data.json'")

if __name__ == "__main__":
    analyze_and_group()
