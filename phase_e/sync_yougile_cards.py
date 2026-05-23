# -*- coding: utf-8 -*-
"""
Обновление карточек Yougile после пересчёта скоринга v1.6:

1. Обновить заголовки (скор) для всех 97 passed карточек
2. Переместить 16 вылетевших в колонку «❌ Закрыт (отказ)»
3. Сделать это без спешки, с паузами
"""

import json, urllib.request, time, re

api_key = open('/home/user/projects/auto-screening/.env').read().split('YOUGILE_API_KEY=')[1].split('\n')[0].strip()

FAILED_COLUMN = '45114fb5-c508-4acf-9496-9263340b8103'  # «❌ Закрыт (отказ)»

with open('/home/user/projects/auto-screening/data/merged/all_companies_scored.json') as f:
    data = json.load(f)

# === 1. Компании, которые вылетели ===
failed = [c for c in data if not c.get('passed') and c.get('yougile_task_id')]
print(f'Перемещаю {len(failed)} вылетевших в «Закрыт (отказ)»...')
for i, c in enumerate(failed):
    task_id = c['yougile_task_id']
    name = c['name']
    score = c['total_score']
    mx = c['max_possible']
    
    new_title = f'{name} [{score}/{mx} баллов] — ❌ Отказ (не прошёл порог 50%)'
    
    data_json = json.dumps({
        'columnId': FAILED_COLUMN,
        'title': new_title,
        'description': f'❌ Компания не прошла порог скоринга после пересчёта v1.6.\n\nСкор: {score}/{mx} ({score/mx*100:.0f}%)\nПорог прохода: {mx*0.5:.0f} баллов (50% от {mx})'
    }).encode()
    
    req = urllib.request.Request(
        f'https://yougile.com/api-v2/tasks/{task_id}',
        data=data_json,
        headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'},
        method='PUT'
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            pass
        print(f'  {i+1}/{len(failed)} ❌ {name[:35]:35s} {score:3d}/{mx:3d}')
    except Exception as e:
        print(f'  ❌ Ошибка {name}: {e}')
    
    time.sleep(0.7)

print()

# === 2. Обновление скоров для passed ===
passed = [c for c in data if c.get('passed') and c.get('yougile_task_id')]
print(f'Обновляю скоры для {len(passed)} passed карточек...')

for i, c in enumerate(passed):
    task_id = c['yougile_task_id']
    name = c['name']
    score = c['total_score']
    mx = c['max_possible']
    director = c.get('director', '?')
    pct = score / mx * 100
    
    # Определяем приоритет
    if pct >= 75:
        priority = '🔴 Горячий'
    elif pct >= 50:
        priority = '🟡 Тёплый'
    else:
        priority = '⬜ Проформе'
    
    new_title = f'{name} [{score}/{mx} баллов] — {director[:30]}'
    
    # Проверим, изменился ли скор
    req = urllib.request.Request(
        f'https://yougile.com/api-v2/tasks/{task_id}',
        headers={'Authorization': f'Bearer {api_key}'}
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            task = json.loads(resp.read())
    except:
        continue
    
    old_desc = task.get('description', '')
    old_title = task.get('title', '')
    
    # Обновляем заголовок
    data_json = json.dumps({'title': new_title}).encode()
    req = urllib.request.Request(
        f'https://yougile.com/api-v2/tasks/{task_id}',
        data=data_json,
        headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'},
        method='PUT'
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            pass
    except Exception as e:
        print(f'  ❌ Title error {name}: {e}')
        time.sleep(1)
        continue
    
    if (i+1) % 10 == 0:
        print(f'  ✅ {i+1}/{len(passed)} обновлено...')
    
    time.sleep(0.6)

print()
print('✅ Готово!')
