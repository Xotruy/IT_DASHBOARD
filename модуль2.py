import json
import re
from bs4 import BeautifulSoup

def process_json_file(filename='выборка.json'):
    all_requirements = []
    
    with open(filename, 'r', encoding='utf-8') as file:
        for line in file:
            try:
                data = json.loads(line.strip())
                if 'description' not in data:
                    continue
                    
                soup = BeautifulSoup(data['description'], 'html.parser')
                
                for header in soup.find_all(['strong', 'b', 'p']):
                    text = header.get_text(strip=True).lower()
                    if re.search(r'требования|от вас ожидаем|от вас:|что мы ждем', text):
                        ul = header.find_next('ul')
                        if ul:
                            reqs = [li.get_text(strip=True) for li in ul.find_all('li')]
                            all_requirements.extend(reqs)
            except json.JSONDecodeError:
                continue

    with open('all_requirements.txt', 'w', encoding='utf-8') as out_file:
        for req in set(all_requirements): 
            out_file.write(f"{req}\n")
            
    print(f"Извлечено уникальных требований: {len(set(all_requirements))}")

if __name__ == "__main__":
    process_json_file()
