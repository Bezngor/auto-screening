# -*- coding: utf-8 -*-
"""
Rollback formal Phase E additions for all companies except Strada.
Removes the automated blocks and restores original "Не начата" state.
"""

import json, urllib.request, time, sys, re

STARTER = '\n━━━ Аналитическая работа ━━━\n'
STARTER2 = '\n=== ПОЛНЫЙ ОТЧЁТ'
ORIGINAL_BLOCK = '━━━ Аналитическая работа (Фаза E) ━━━\nОсновная боль: [заполнить]\nСигналы боли: [из hh.ru, отзывов, сайта]\nГипотеза ценности: [заполнить]\nСтатус: □ Не начата'

api_key = open('/home/user/projects/auto-screening/.env').read().split('YOUGILE_API_KEY=')[1].split('\n')[0].strip()

with open('/home/user/projects/auto-screening/data/merged/all_companies_scored.json') as f:
    data = json.load(f)

passed = [c for c in data if c.get('passed') and c.get('yougile_task_id')]
strada_inn = '4312136043'

print('Старт отката 95 карточек...')
print()

total = 0
errors = 0
skipped = 0

for i, c in enumerate(passed):
    if c['inn'] == strada_inn:
        skipped += 1
        continue
    
    name = c['name']
    task_id = c['yougile_task_id']
    
    # Get current description
    req = urllib.request.Request(
        f'https://yougile.com/api-v2/tasks/{task_id}',
        headers={'Authorization': f'Bearer {api_key}'}
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            task = json.loads(resp.read())
    except Exception as e:
        print(f'❌ {i+1}/{len(passed)} {name}: ошибка GET: {e}')
        errors += 1
        time.sleep(2)
        continue
    
    desc = task.get('description', '')
    
    # Check if it has the automated additions
    if STARTER2 not in desc:
        skipped += 1
        continue
    
    # Find the start of our automated additions
    idx1 = desc.find(STARTER)
    idx2 = desc.find(STARTER2)
    
    if idx1 == -1 and idx2 == -1:
        skipped += 1
        continue
    
    # Remove everything from the first automated block
    cut_idx = idx1 if idx1 != -1 else idx2
    new_desc = desc[:cut_idx].rstrip()
    
    # Verify the original block is intact
    if 'Аналитическая работа (Фаза E)' not in new_desc:
        # The original was somehow lost - try to find and keep it
        rest_idx = desc.find('━━━ ЛПР и контакты')
        if rest_idx == -1:
            rest_idx = desc.find('━━━ Сайт')
        if rest_idx == -1:
            rest_idx = desc.find('━━━ Госзакупки')
            
        if 'Аналитическая работа' not in new_desc:
            # Original might have been overwritten, add it back after Госзакупки or at the end
            gz_idx = desc.find('━━━ Госзакупки ━━━')
            if gz_idx != -1:
                gz_end = desc.find('\n', gz_idx + 100)
                if gz_end == -1:
                    gz_end = len(desc)
                new_desc = desc[:gz_end]  # Keep everything up to end of gz
                new_desc = new_desc.rstrip()
                new_desc += '\n\n' + ORIGINAL_BLOCK
            else:
                print(f'⚠️ {name}: формат не распознан, пропускаю')
                skipped += 1
                continue
        else:
            new_desc = new_desc.rstrip()
    else:
        new_desc = new_desc.rstrip()
    
    # Update
    data_json = json.dumps({'description': new_desc}).encode()
    req = urllib.request.Request(
        f'https://yougile.com/api-v2/tasks/{task_id}',
        data=data_json,
        headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'},
        method='PUT'
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            result = json.loads(resp.read())
        total += 1
        if total % 10 == 0:
            print(f'✅ {i+1}/{len(passed)}: {total} откачено...')
    except Exception as e:
        print(f'❌ {name}: ошибка UPDATE: {e}')
        errors += 1
        time.sleep(2)
    
    # ⏱️ Пауза — без спешки
    time.sleep(0.5)

print()
print(f'✅ Откачено: {total}')
print(f'⚠️ Пропущено (не затронуто/Страда): {skipped}')
print(f'❌ Ошибок: {errors}')
print('Готово.')
