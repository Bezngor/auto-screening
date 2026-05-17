#!/usr/bin/env python3
"""
merge_datasets.py — Слияние scored (68, из vault) + enriched (155, из auto-screening)
Результат: единый all_companies_scored.json (155 записей, каждая со скорингом)
"""

import json, glob, re, sys
from datetime import datetime

# ── 1. Загружаем enriched (155 компаний из Premium) ──
with open('/home/user/projects/auto-screening/data/enriched/all_enriched_with_scores.json') as f:
    enriched = json.load(f)
print(f'[1] Загружено enriched: {len(enriched)} компаний')

# Индекс по ИНН
enriched_by_inn = {}
for c in enriched:
    inn = c.get('inn', '').replace(' ', '').strip()
    if inn:
        enriched_by_inn[inn] = c
print(f'    Проиндексировано: {len(enriched_by_inn)} уникальных INN')

# ── 2. Загружаем scored (68 компаний из vault) ──
scored_path = '/home/user/projects/obsidian/01-active/auto-screening/data/'
scored_orig = {}  # inn -> original company dict
scored_companies = []

for f_path in sorted(glob.glob(scored_path + '*_scored.json')):
    with open(f_path) as f:
        data = json.load(f)
    companies = data.get('companies', data if isinstance(data, list) else [])
    for c in companies:
        inn = c.get('inn', '').replace(' ', '').strip()
        if inn:
            scored_orig[inn] = c
            scored_companies.append(c)

print(f'[2] Загружено scored: {len(scored_orig)} компаний (из {len(scored_companies)} записей)')

# ── 3. Определяем функции скоринга v1.5 ──

OKVED_SCORE = 20  # Есть — 20 баллов
HEADCOUNT_SCORE = 0  # Пока 0, будем заполнять позже
MAX_WO_HEADCOUNT = 70

def parse_revenue(revenue_str):
    """Парсит строку выручки в млн руб"""
    if not revenue_str:
        return 0
    s = revenue_str.replace(' ', '').replace(',', '.')
    if 'млрд' in s:
        return float(s.replace('млрдруб.', '')) * 1000
    if 'млн' in s:
        n = float(s.replace('млнруб.', ''))
        return n
    if 'тыс' in s:
        return float(s.replace('тысруб.', '')) / 1000
    # просто число в рублях
    nums = re.findall(r'[\d.]+', s)
    return float(nums[0]) / 1_000_000 if nums else 0

def score_age(reg_date):
    """Возраст компании: 0-15 баллов"""
    if not reg_date:
        return 0, None
    try:
        if len(reg_date) == 10 and reg_date.count('.') == 2:
            parts = reg_date.split('.')
            dt = datetime(int(parts[2]), int(parts[1]), int(parts[0]))
        elif reg_date.count('-') == 2:
            dt = datetime.strptime(reg_date.strip(), '%Y-%m-%d')
        elif len(reg_date) == 4:
            dt = datetime(int(reg_date), 1, 1)
        else:
            return 0, None
        
        years = (datetime.now() - dt).days / 365.25
        if years < 1: return 0, years
        if years < 3: return 3, years
        if years < 5: return 5, years
        if years < 8: return 10, years
        return 15, years
    except:
        return 0, None

def score_region(address):
    """Регион: 0-15 баллов. ЦФО/Приоритет = 10, остальное = 15"""
    if not address:
        return 10, None
    # Центральные регионы — больше конкуренции
    central = ['Москв', 'Московская', 'Санкт-Петербург', 'Ленинградская']
    for c in central:
        if c in address:
            return 10, address[:20]
    return 15, address[:20]

def score_okved(okved_str):
    """ОКВЭД: 0-20 баллов. Сектор 20 (химия) — 20"""
    if not okved_str:
        return 0, None
    # Если уже есть скоринг, сохраняем
    okved_lower = okved_str.lower()
    # Базово — 20 если есть, 0 если нет
    return 20, okved_str[:30]

def score_revenue(revenue_str):
    """Выручка: 0-20 баллов"""
    rev = parse_revenue(revenue_str)
    if rev == 0: return 0, 0
    if rev < 10: return 5, rev       # <10 млн
    if rev < 50: return 10, rev      # 10-50 млн
    if rev < 500: return 15, rev     # 50-500 млн
    return 20, rev                    # >500 млн

# ── 4. Собираем единый датасет ──
result = []
updated_count = 0
new_count = 0
headcount_present = 0
headcount_missing = 0

for c in enriched:
    inn = c.get('inn', '').replace(' ', '').strip()
    merged = dict(c)  # копируем все premium-поля
    
    # Добавляем структуру blocks, если нет
    merged['blocks'] = merged.get('blocks', {})
    blocks = merged['blocks']
    
    # Если компания есть в scored — копируем скоринг
    if inn in scored_orig:
        sc = scored_orig[inn]
        # Копируем блоки скоринга
        for bk, bv in sc.get('blocks', {}).items():
            if bk not in blocks or not blocks[bk]:
                blocks[bk] = bv
        # Копируем headcount
        hc = sc.get('blocks', {}).get('headcount', {})
        hc_score_raw = hc.get('score') if isinstance(hc, dict) else None
        # None, строка "None" или 0 — всё считается отсутствием
        if hc_score_raw is not None and str(hc_score_raw) not in ('None', '0'):
            blocks['headcount'] = hc
            headcount_present += 1
        else:
            headcount_missing += 1
        # Если есть total_score
        merged['total_score'] = sc.get('total_score', 0)
        merged['max_possible'] = sc.get('max_possible', 100)
        merged['passed'] = sc.get('passed', False)
        updated_count += 1
    else:
        # Новая компания — partial scoring без headcount
        # Вычисляем баллы из premium-данных
        reg_date = c.get('registration_date', '')
        age_score, age_val = score_age(reg_date)
        reg_score, reg_info = score_region(c.get('address', ''))
        okv_score, okv_info = score_okved(c.get('okved_main', ''))
        rev_score, rev_val = score_revenue(c.get('revenue', ''))
        
        total = age_score + reg_score + okv_score + rev_score
        passed = total >= 50
        
        merged['total_score'] = total
        merged['max_possible'] = MAX_WO_HEADCOUNT
        merged['passed'] = passed
        merged['pending_reason'] = 'hh.ru headcount needed' if passed else 'low_score'
        
        # Заполняем blocks
        blocks['age'] = {'score': age_score, 'years': round(age_val, 1) if age_val else None}
        blocks['region'] = {'score': reg_score}
        blocks['okved'] = {'score': okv_score}
        blocks['revenue'] = {'score': rev_score, 'amount_mmln': round(rev_val, 1) if rev_val else 0}
        blocks['headcount'] = {'score': 0, 'source': 'pending'}
        
        # Копируем LPR и website если есть
        if c.get('director'):
            blocks['lpr'] = {'director': c['director'], 'source': 'rusprofile_premium'}
        if c.get('site'):
            blocks['website'] = {'url': c['site'], 'source': 'rusprofile_premium'}
        
        new_count += 1
        headcount_missing += 1  # у новых никогда нет headcount
    
    result.append(merged)

print(f'\n[3] Слияние завершено:')
print(f'    Обновлено (были в scored): {updated_count}')
print(f'    Добавлено новых: {new_count}')
print(f'    Всего: {len(result)}')
print(f'    С headcount: {headcount_present}')
print(f'    Без headcount: {headcount_missing}')

# Статистика по прошедшим
passed = [c for c in result if c.get('passed')]
failed = [c for c in result if not c.get('passed')]
print(f'\n[4] Скоринг (с порогом 50):')
print(f'    Passed: {len(passed)}')
print(f'    Failed: {len(failed)}')
print(f'    Средний балл (passed): {sum(c.get("total_score", 0) for c in passed) / len(passed) if passed else 0:.0f}')

# ── 5. Сохраняем ──
output_dir = '/home/user/projects/auto-screening/data/merged/'
import os
os.makedirs(output_dir, exist_ok=True)

with open(output_dir + 'all_companies_scored.json', 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
print(f'\n[5] Сохранено: {output_dir}all_companies_scored.json')

# ── 6. Краткая сводка ──
print(f'\n=== СВОДКА ===')
print(f'Всего компаний: {len(result)}')
print(f'Прошли порог 50: {len(passed)}')
print(f'Не прошли: {len(failed)}')
print(f'Без headcount (нужен hh.ru): {headcount_missing}')

# Топ-10 по баллам
sorted_by_score = sorted(result, key=lambda c: c.get('total_score', 0), reverse=True)
print(f'\n=== ТОП-10 прошедших ===')
for c in sorted_by_score[:10]:
    hc = c.get('blocks', {}).get('headcount', {}).get('score', 0)
    score_info = f'{c.get("total_score", 0)}/100'
    print(f'  {c.get("name", "?")[:45]:45s} | score={score_info:7s} | headcount={hc}/30 | rev={c.get("revenue", "?")[:20]}')

print(f'\n=== ТОП-10 новых (из 91) ===')
new_sorted = sorted([c for c in result if c.get('pending_reason')], key=lambda c: c.get('total_score', 0), reverse=True)
for c in new_sorted[:10]:
    print(f'  {c.get("name", "?")[:45]:45s} | score={c.get("total_score", 0):3d}/70 | dir={c.get("director", "?")[:25]}')
