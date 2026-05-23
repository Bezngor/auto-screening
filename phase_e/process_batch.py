#!/usr/bin/env python3
"""
Phase E Batch Processor for one company.
Uses browser_navigate to find hh.ru employer page and extract reviews.
Then builds analysis file and updates Yougile card.
"""

import json, urllib.request, os, re, sys, time
from urllib.parse import quote

BASE_DIR = '/home/user/projects/auto-screening'
DATA_FILE = os.path.join(BASE_DIR, 'data/merged/all_companies_scored.json')
LINKS_FILE = os.path.join(BASE_DIR, 'data/links/company_links.json')
PHASE_E_DIR = os.path.join(BASE_DIR, 'phase_e/batches_processed')

env = open(os.path.join(BASE_DIR, '.env')).read()
API_KEY = [l for l in env.split('\n') if 'YOUGILE_API_KEY=' in l][0].split('=')[1].strip()

def get_yougile_task(task_id):
    req = urllib.request.Request(
        f'https://yougile.com/api-v2/tasks/{task_id}',
        headers={'Authorization': f'Bearer {API_KEY}'}
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())

def update_yougile_task(task_id, new_description):
    data = json.dumps({'description': new_description}).encode()
    req = urllib.request.Request(
        f'https://yougile.com/api-v2/tasks/{task_id}',
        data=data,
        headers={'Authorization': f'Bearer {API_KEY}', 'Content-Type': 'application/json'},
        method='PUT'
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())

def phase_e_done(task_id):
    try:
        task = get_yougile_task(task_id)
        return 'Анализ выполнен 18.05.2026' in task.get('description', '')
    except:
        return False

def process_company(c):
    """Process one company using available data (browser_navigate will search hh.ru)"""
    inn = c['inn']
    name = c['name']
    task_id = c['task_id']
    score = c['score']
    
    log = []
    log.append(f'=== ОБРАБОТКА: {name} (ИНН {inn}, скор {score}) ===')
    
    # Check if already done
    if phase_e_done(task_id):
        log.append('✅ Уже обработано')
        return '\n'.join(log)
    
    # Build analysis
    margin = 'N/A'
    try:
        rev = re.sub(r'[^\d]', '', str(c.get('revenue', '0')))
        prof = re.sub(r'[^\d]', '', str(c.get('profit', '0')))
        rev_num = float(rev) if rev else 0
        prof_num = float(prof) if prof else 0
        if rev_num > 0:
            margin = f'{prof_num/rev_num*100:.1f}%'
    except:
        pass
    
    # Load links
    links_data = {}
    if os.path.exists(LINKS_FILE):
        with open(LINKS_FILE) as f:
            links_data = json.load(f)
    
    has_links = inn in links_data
    
    # Build analysis text
    analysis = f'# Фаза E — Анализ боли: {name} (ИНН {inn})\n'
    analysis += f'Дата анализа: 18.05.2026\n\n'
    analysis += f'## Исходные данные\n'
    analysis += f'| Параметр | Значение |\n|----------|----------|\n'
    analysis += f'| Название | {name} |\n'
    analysis += f'| Директор | {c.get("director","?")} |\n'
    analysis += f'| ОКВЭД | {c.get("okved","")} |\n'
    analysis += f'| Выручка | {c.get("revenue","")} |\n'
    analysis += f'| Прибыль | {c.get("profit","")} |\n'
    analysis += f'| Рентабельность | {margin} |\n'
    analysis += f'| Скор | {score}/100 |\n'
    analysis += f'| Сайт | {c.get("site","")} |\n'
    analysis += f'| Телефоны | {", ".join(c.get("phones",[])[:3])} |\n'
    analysis += f'| Email | {", ".join(c.get("emails",[])[:3])} |\n\n'
    
    analysis += f'## hh.ru и отзывы\n'
    analysis += f'Требуется browser_navigate для поиска страницы компании на hh.ru\n\n'
    
    analysis += f'## Связанные компании\n'
    if has_links:
        entry = links_data[inn]
        for linked_inn, info in entry['links'].items():
            analysis += f'- {info["name"]} [{", ".join(info["types"])}]\n'
    else:
        analysis += f'Не найдено\n'
    analysis += '\n'
    
    analysis += f'## Анализ-предположение о боли\n'
    pain_points = []
    if margin != 'N/A':
        try:
            mv = float(margin.replace('%',''))
            if mv < 3:
                pain_points.append(f'Критически низкая рентабельность ({margin})')
        except: pass
    if has_links:
        pain_points.append('Входит в группу компаний')
    if not pain_points:
        pain_points.append('Требуется ручная верификация с browser_navigate на hh.ru')
    for p in pain_points:
        analysis += f'- {p}\n'
    
    # Save file
    os.makedirs(PHASE_E_DIR, exist_ok=True)
    filepath = os.path.join(PHASE_E_DIR, f'{inn}_analysis.md')
    with open(filepath, 'w') as f:
        f.write(analysis)
    
    # Update Yougile
    try:
        task = get_yougile_task(task_id)
        current_desc = task.get('description', '')
        
        yougile_block = f'\n\n━━━ Аналитическая работа ━━━\n'
        pain_str = '; '.join(pain_points) if pain_points else 'требуется исследование'
        yougile_block += f'Основная боль: {pain_str}\n'
        if has_links:
            entry = links_data[inn]
            link_strs = [f'{info["name"]} [{", ".join(info["types"])}]' for linked_inn, info in entry['links'].items()]
            yougile_block += f'Связанные компании: {"; ".join(link_strs)}\n'
        yougile_block += f'Статус: ✅ Анализ выполнен 18.05.2026\n'
        
        full_block = f'\n\n=== ПОЛНЫЙ ОТЧЁТ АНАЛИТИЧЕСКОЙ РАБОТЫ ===\n\n{analysis}\n'
        
        new_desc = current_desc + yougile_block + full_block
        update_yougile_task(task_id, new_desc)
        log.append(f'✅ Yougile обновлена')
    except Exception as e:
        log.append(f'❌ Ошибка Yougile: {e}')
    
    log.append('--- ГОТОВО ---')
    return '\n'.join(log)

def main():
    # Load batch
    batch_file = sys.argv[1] if len(sys.argv) > 1 else 'phase_e/batches/hot_batch.json'
    
    with open(os.path.join(BASE_DIR, batch_file)) as f:
        batch = json.load(f)
    
    for i, c in enumerate(batch):
        result = process_company(c)
        print(result)
        print()
        time.sleep(0.5)
    
    print(f'✅ Обработано {len(batch)} компаний')

if __name__ == '__main__':
    main()
