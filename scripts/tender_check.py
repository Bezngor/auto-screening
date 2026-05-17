#!/usr/bin/env python3
"""
tender_check.py — Проверка тендерной активности компаний через zakupki.gov.ru.
По ИНН определяет: есть ли контракты, активные закупки, 44-ФЗ / 223-ФЗ.
"""

import json, re, urllib.request, urllib.parse, time, sys, os

# Загружаем датасет
BASE_DIR = '/home/user/projects/auto-screening'
with open(os.path.join(BASE_DIR, 'data/merged/all_companies_scored.json')) as f:
    data = json.load(f)

print(f'Загружено {len(data)} компаний')

# Берём только прошедшие (top priority) + горячие
targets = sorted([c for c in data if c.get('passed')], 
                  key=lambda x: x.get('total_score', 0), reverse=True)
print(f'Берём {len(targets)} прошедших компаний')

def check_zakupki(inn):
    """Проверяет ИНН на zakupki.gov.ru через curl"""
    import subprocess
    url = f'https://zakupki.gov.ru/epz/order/extendedsearch/results.html?searchString={inn}'
    cmd = ['curl', '-s', '-L', '--max-time', '10',
           '-H', 'User-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36',
           url]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        html = result.stdout
        
        # Ищем признаки наличия контрактов
        has_results = 'Найдено' in html or 'Результаты поиска' in html
        count_match = re.search(r'Найдено[\s\S]{0,100}?(\d+)\s', html)
        found_count = int(count_match.group(1)) if count_match else 0
        
        return {
            'checked': True,
            'has_results': has_results,
            'approx_count': found_count,
            'html_excerpt': html[:200] if has_results else '',
        }
    except Exception as e:
        return {'checked': False, 'error': str(e)}

# Тестируем на первой компании
print(f'\n[ТЕСТ] Проверяем первую компанию: {targets[0]["name"]} (ИНН {targets[0]["inn"]})')
test_result = check_zakupki(targets[0]['inn'])
print(f'  Результат: {json.dumps(test_result, ensure_ascii=False, indent=2)[:300]}')

print(f'\n[ТЕСТ] Проверяем вторую: {targets[1]["name"]}')
test_result2 = check_zakupki(targets[1]['inn'])
print(f'  Результат: {json.dumps(test_result2, ensure_ascii=False, indent=2)[:300]}')
