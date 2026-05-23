# -*- coding: utf-8 -*-
"""
Пересчёт скоринга v1.6:
1. max_possible = реальный максимум (база + сайт + гз)
2. b4_no_erp = 0 (отсутствие ERP на сайте = нейтрально)
3. Проходной порог = 50% от max_possible
4. Пересчёт total_score
"""

import json, copy, math

DATA_PATH = '/home/user/projects/auto-screening/data/merged/all_companies_scored.json'

with open(DATA_PATH) as f:
    data = json.load(f)

# === Конфигурация максимумов ===
BASE_MAX = {
    'okved': 20,
    'headcount': 30,
    'revenue': 20,
    'age': 15,
    'region': 15,
}

SITE_MAX = {
    'c1': 8,       # tools_mentioned
    'c2': 3,       # mentions_erp_mes (max 3, не штрафуем за отсутствие)
    'c4': 3,       # equipment_description
    'e2_investment': 2,  # expansion news
    'b3_expansion': 3,   # expansion of capacities
    'd1_confirmed': 8,   # director on site
}
SITE_MAX_TOTAL = sum(SITE_MAX.values())  # 27

GZ_MAX = {
    'e2_stability': 3,
    'b3_active': 5,
    'b3_massive': 2,
}
GZ_MAX_TOTAL = sum(GZ_MAX.values())  # 10

BASE_TOTAL = sum(BASE_MAX.values())  # 100

def calculate_max_possible(has_headcount):
    """Расчёт максимально возможного балла для компании"""
    base = BASE_TOTAL if has_headcount else (BASE_TOTAL - BASE_MAX['headcount'])
    return base + SITE_MAX_TOTAL + GZ_MAX_TOTAL

def calculate_website_bonus(website_scores):
    """Расчёт бонуса за анализ сайта (без b4_no_erp!)"""
    if not website_scores:
        return 0, {}
    
    bonus = 0
    details = {}
    for key, max_val in SITE_MAX.items():
        val = website_scores.get(key, 0)
        if isinstance(val, (int, float)):
            bonus += val
            details[key] = val
    
    return bonus, details

def calculate_gz_bonus(gz_scores):
    """Расчёт бонуса за госзакупки"""
    if not gz_scores:
        return 0, {}
    
    bonus = 0
    details = {}
    for key, max_val in GZ_MAX.items():
        val = gz_scores.get(key, 0)
        if isinstance(val, (int, float)):
            bonus += val
            details[key] = val
    
    return bonus, details

def calculate_total_score(blocks):
    """Расчёт total_score компании"""
    total = 0
    
    # Базовые блоки
    for key, max_val in BASE_MAX.items():
        block = blocks.get(key, {})
        score = block.get('score', 0)
        if isinstance(score, (int, float)):
            total += score
    
    # Бонус за сайт
    ws = blocks.get('website_scores', {})
    if ws:
        site_bonus, _ = calculate_website_bonus(ws)
        total += site_bonus
    
    # Бонус за госзакупки
    gz = blocks.get('gz_scores', {})
    if gz:
        gz_bonus, _ = calculate_gz_bonus(gz)
        total += gz_bonus
    
    return total

# === Главный цикл пересчёта ===
stats = {
    'total': len(data),
    'was_passed': 0,
    'will_pass': 0,
    'was_failed': 0,
    'will_fail': 0,
    'changed_status': [],  # (name, old_score, new_score, old_status, new_status)
    'score_changes': [],   # companies where score changed significantly
}

for c in data:
    name = c.get('name', '?')
    inn = c.get('inn', '?')
    blocks = c.get('blocks', {})
    
    old_score = c.get('total_score', 0)
    old_max = c.get('max_possible', 100)
    old_passed = c.get('passed', False)
    
    # Определяем, есть ли headcount
    hc_block = blocks.get('headcount', {})
    has_headcount = hc_block.get('score', 0) > 0 or hc_block.get('max', 0) > 0
    
    # Исправляем website_scores — убираем b4_no_erp
    ws = blocks.get('website_scores', {})
    if ws and 'b4_no_erp' in ws:
        ws['b4_no_erp'] = 0
        blocks['website_scores'] = ws
    
    # Пересчитываем website_additional_score
    site_bonus, _ = calculate_website_bonus(ws)
    if ws:
        blocks['website_additional_score'] = site_bonus
    
    # Новый max_possible
    new_max = calculate_max_possible(has_headcount)
    
    # Новый total_score
    new_total = calculate_total_score(blocks)
    
    # Порог прохода: 50% от max_possible
    threshold = new_max * 0.5
    new_passed = new_total >= threshold
    
    # Сохраняем
    c['total_score'] = new_total
    c['max_possible'] = new_max
    c['passed'] = new_passed
    c['pending_reason'] = None if new_passed else f'Скор {new_total}/{new_max} ниже порога {threshold:.0f}'
    
    # Статистика
    if old_passed:
        stats['was_passed'] += 1
    else:
        stats['was_failed'] += 1
    
    if new_passed:
        stats['will_pass'] += 1
    else:
        stats['will_fail'] += 1
    
    if old_passed != new_passed:
        stats['changed_status'].append({
            'name': name,
            'inn': inn,
            'old_score': old_score,
            'new_score': new_total,
            'old_max': old_max,
            'new_max': new_max,
            'old_status': 'passed' if old_passed else 'failed',
            'new_status': 'passed' if new_passed else 'failed',
            'threshold': threshold
        })
    
    if abs(old_score - new_total) >= 2:
        stats['score_changes'].append({
            'name': name,
            'old': old_score,
            'new': new_total,
            'diff': new_total - old_score
        })

# === Вывод статистики ===
print()
print('=' * 60)
print('📊 ПЕРЕСЧЁТ СКОРИНГА v1.6')
print('=' * 60)
print()
print(f'Всего компаний: {stats["total"]}')
print(f'Было passed:    {stats["was_passed"]}')
print(f'Стало passed:   {stats["will_pass"]}')
print(f'Было failed:    {stats["was_failed"]}')
print(f'Стало failed:   {stats["will_fail"]}')
print()

# Компании, изменившие статус
if stats['changed_status']:
    print('—' * 60)
    print('🔴 ИЗМЕНИЛИ СТАТУС:')
    print('—' * 60)
    for item in stats['changed_status']:
        icon = '✅' if item['new_status'] == 'passed' else '❌'
        print(f'  {icon} {item["name"]:40s}')
        print(f'     {item["old_score"]:3d}/{item["old_max"]:3d} → {item["new_score"]:3d}/{item["new_max"]:3d}')
        print(f'     {item["old_status"]} → {item["new_status"]} (порог {item["threshold"]:.0f})')
        print()

# Топ-10 по скору
print('—' * 60)
print('🏆 ТОП-10 ПО НОВОМУ СКОРУ:')
print('—' * 60)
passed_sorted = sorted([c for c in data if c.get('passed')], key=lambda x: -x.get('total_score', 0))
for i, c in enumerate(passed_sorted[:10]):
    name = c.get('name', '?')
    score = c.get('total_score', 0)
    mx = c.get('max_possible', 100)
    pct = score/mx*100 if mx else 0
    print(f'  {i+1:2d}. {name:40s} {score:3d}/{mx:3d} ({pct:.0f}%)')

print()
# Bottom 10 passed
print('—' * 60)
print('⚠️ НИЖНИЕ 10 PRO FORMA:')
print('—' * 60)
bottom = passed_sorted[-10:] if len(passed_sorted) >= 10 else passed_sorted
for c in bottom:
    name = c.get('name', '?')
    score = c.get('total_score', 0)
    mx = c.get('max_possible', 100)
    pct = score/mx*100 if mx else 0
    print(f'  {name:40s} {score:3d}/{mx:3d} ({pct:.0f}%)')

print()
print('—' * 60)
print(f'Сохраняется в {DATA_PATH}')
print('—' * 60)

# Сохраняем
with open(DATA_PATH, 'w') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print('Сохранено ✅')
