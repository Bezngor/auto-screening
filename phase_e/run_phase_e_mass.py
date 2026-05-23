#!/usr/bin/env python3
"""
Mass Phase E analysis for all hot (75+) and warm (50-74) companies.
Processes companies, finds hh.ru employer pages, extracts reviews,
builds links, and updates Yougile cards.

Usage: python3 run_phase_e_mass.py
"""

import json, urllib.request, os, re, sys, time
from urllib.parse import quote

BASE_DIR = '/home/user/projects/auto-screening'
DATA_FILE = os.path.join(BASE_DIR, 'data/merged/all_companies_scored.json')
LINKS_FILE = os.path.join(BASE_DIR, 'data/links/company_links.json')
PHASE_E_DIR = os.path.join(BASE_DIR, 'phase_e')

# Read API key
env = open(os.path.join(BASE_DIR, '.env')).read()
API_KEY = [l for l in env.split('\n') if 'YOUGILE_API_KEY=' in l][0].split('=')[1].strip()

def get_yougile_task(task_id):
    """Get current task description from Yougile"""
    req = urllib.request.Request(
        f'https://yougile.com/api-v2/tasks/{task_id}',
        headers={'Authorization': f'Bearer {API_KEY}'}
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())

def update_yougile_task(task_id, new_description):
    """Update task description in Yougile"""
    data = json.dumps({'description': new_description}).encode()
    req = urllib.request.Request(
        f'https://yougile.com/api-v2/tasks/{task_id}',
        data=data,
        headers={'Authorization': f'Bearer {API_KEY}', 'Content-Type': 'application/json'},
        method='PUT'
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())

def phase_e_already_done(task_id):
    """Check if Phase E is already completed for this task"""
    try:
        task = get_yougile_task(task_id)
        desc = task.get('description', '')
        return '✅ Анализ выполнен' in desc
    except:
        return False

def save_analysis_file(inn, analysis_text):
    """Save full analysis to .md file"""
    os.makedirs(PHASE_E_DIR, exist_ok=True)
    path = os.path.join(PHASE_E_DIR, f'{inn}_analysis.md')
    with open(path, 'w') as f:
        f.write(analysis_text)
    return path

def load_data():
    """Load the dataset"""
    with open(DATA_FILE) as f:
        return json.load(f)

def load_links():
    """Load existing links graph"""
    if os.path.exists(LINKS_FILE):
        with open(LINKS_FILE) as f:
            return json.load(f)
    return {}

def get_company_info(c):
    """Extract key info from company dict"""
    name = c.get('name', '?')
    inn = c.get('inn', '')
    director = c.get('director', '?')
    score = c.get('total_score', 0)
    task_id = c.get('yougile_task_id', '')
    
    phones = c.get('phones', [])
    emails = c.get('emails', [])
    site = c.get('site', '')
    address = c.get('address', '')
    okved = c.get('okved_main', '')
    revenue = c.get('revenue', '')
    profit = c.get('profit', '')
    
    blocks = c.get('blocks', {})
    hc = blocks.get('headcount', {})
    gz = c.get('government_contracts', {})
    
    # Build financials
    rev_str = str(revenue)
    prof_str = str(profit)
    
    # Parse revenue and profit for margin
    margin = 'N/A'
    try:
        rev_num = float(re.sub(r'[^\d]', '', rev_str)) if rev_str and rev_str != '?' else 0
        prof_num = float(re.sub(r'[^\d]', '', prof_str)) if prof_str and prof_str != '?' else 0
        if rev_num > 0:
            margin = f'{prof_num/rev_num*100:.1f}%'
    except:
        pass
    
    return {
        'name': name, 'inn': inn, 'director': director, 'score': score,
        'task_id': task_id, 'phones': phones, 'emails': emails, 'site': site,
        'address': address, 'okved': okved, 'revenue': rev_str, 'profit': prof_str,
        'margin': margin, 'headcount': hc.get('details', ''), 'gz': gz
    }

def try_find_employer_on_hh(company_name):
    """Try to find employer ID on hh.ru via search"""
    search_name = company_name.replace('"', '').replace('«', '').replace('»', '').replace('ООО ', '').strip()
    encoded = quote(search_name)
    url = f'https://hh.ru/search/vacancy?text={encoded}'
    
    req = urllib.request.Request(
        url,
        headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept-Language': 'ru-RU,ru;q=0.9'
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode('utf-8')
            # Look for employer link pattern
            matches = re.findall(r'/(?:employer|companies)/(\d+)', html)
            if matches:
                return matches[0]  # Return employer ID
            # Check if company is found
            if 'Найдена 1 компания' in html:
                return 'found_but_no_id'
            if 'ничего не найдено' in html or 'ничего ненайдено' in html:
                return None
            return None
    except Exception as e:
        return f'error: {str(e)[:50]}'

def get_employer_reviews(employer_id):
    """Get reviews from hh.ru employer page"""
    url = f'https://hh.ru/employer/{employer_id}?tab=DESCRIPTION'
    req = urllib.request.Request(
        url,
        headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept-Language': 'ru-RU,ru;q=0.9'
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode('utf-8')
            
            # Extract rating
            rating_match = re.search(r'(\d[.,]\d)\s*/\s*5', html)
            rating = rating_match.group(1) if rating_match else None
            
            # Extract recommend %
            rec_match = re.search(r'(\d+)%\s*рекомендует', html)
            recommend = rec_match.group(1) if rec_match else None
            
            # Extract review count
            count_match = re.search(r'(\d+)\s*отзыв', html)
            review_count = count_match.group(1) if count_match else None
            
            # Extract company description
            desc_match = re.search(r'ООО[^<]*', html)
            company_desc = desc_match.group(0) if desc_match else ''
            
            # Check for "кратное увеличение" or other signals
            signals = []
            if 'кратным увеличением' in html:
                signals.append('кратное увеличение присутствия на рынке')
            if 'увеличением штата' in html:
                signals.append('увеличение штата')
            
            return {
                'rating': rating,
                'recommend_pct': recommend,
                'review_count': review_count,
                'signals': signals,
                'company_desc_raw': company_desc[:200]
            }
    except Exception as e:
        return {'error': str(e)[:100]}

def build_analysis_text(info, employer_result, reviews_result, links_result):
    """Build full analysis text for a company"""
    name = info['name']
    score = info['score']
    inn = info['inn']
    director = info['director']
    
    parts = [f'# Фаза E — Анализ боли: {name} (ИНН {inn})']
    parts.append(f'Дата анализа: 18.05.2026\n')
    
    # Section 1: Basic info
    parts.append('## 1. Исходные данные')
    parts.append(f'| Параметр | Значение |')
    parts.append(f'|----------|----------|')
    parts.append(f'| Название | {name} |')
    parts.append(f'| Директор | {director} |')
    parts.append(f'| ОКВЭД | {info["okved"]} |')
    parts.append(f'| Выручка | {info["revenue"]} |')
    parts.append(f'| Прибыль | {info["profit"]} |')
    parts.append(f'| Рентабельность | {info["margin"]} |')
    parts.append(f'| Скор | {score}/100 |')
    parts.append(f'| Site | {info["site"]} |')
    parts.append(f'| Phones | {", ".join(info["phones"][:3])} |')
    parts.append(f'| Emails | {", ".join(info["emails"][:3])} |')
    parts.append('')
    
    # Section 2: hh.ru findings
    parts.append('## 2. hh.ru и отзывы')
    if employer_result:
        parts.append(f'employer_id: {employer_result}')
    if reviews_result and 'rating' in reviews_result:
        parts.append(f'Рейтинг: {reviews_result["rating"]}/5')
        parts.append(f'Рекомендуют: {reviews_result["recommend_pct"]}%')
        parts.append(f'Отзывов: {reviews_result["review_count"]}')
        if reviews_result.get('signals'):
            parts.append(f'Сигналы: {", ".join(reviews_result["signals"])}')
    else:
        parts.append('Компания не найдена на hh.ru (или страница недоступна)')
    parts.append('')
    
    # Section 3: Links
    parts.append('## 3. Связанные компании')
    if links_result and inn in links_result:
        entry = links_result[inn]
        for linked_inn, link_info in entry['links'].items():
            parts.append(f'- {link_info["name"]} (ИНН {linked_inn}) [{", ".join(link_info["types"])}]')
    else:
        parts.append('Связанных компаний в датасете не найдено')
    parts.append('')
    
    # Section 4: Pain analysis
    parts.append('## 4. Анализ-предположение о боли')
    
    pain_points = []
    
    # Low margin
    if info['margin'] != 'N/A':
        try:
            margin_val = float(info['margin'].replace('%', ''))
            if margin_val < 3:
                pain_points.append(f'Критически низкая рентабельность ({info["margin"]}) — операционная неэффективность или центр затрат внутри группы')
            elif margin_val < 10:
                pain_points.append(f'Ниже средней рентабельность ({info["margin"]})')
        except:
            pass
    
    # hh.ru signals
    if reviews_result:
        if reviews_result.get('rating') and float(reviews_result['rating'].replace(',', '.')) < 3:
            pain_points.append(f'Низкий рейтинг работодателя ({reviews_result["rating"]}/5, рекомендуют {reviews_result.get("recommend_pct","?")}%) — кадровая проблема')
        if reviews_result.get('signals'):
            pain_points.append(f'Компания в фазе активного роста: {", ".join(reviews_result["signals"])}')
    
    # Links
    if links_result and inn in links_result:
        linked_count = len(links_result[inn]['links'])
        if linked_count > 0:
            pain_points.append(f'Входит в группу компаний ({linked_count} связей) — возможны сложности координации между юрлицами')
    
    if not pain_points:
        pain_points.append('Недостаточно данных для формулировки — требуется дополнительное исследование')
    
    for pp in pain_points:
        parts.append(f'- {pp}')
    parts.append('')
    
    # Section 5: Hypotesis
    parts.append('## 5. Гипотеза ценности для MES')
    parts.append('Рекомендация для outreach\'а будет сформулирована при ручной верификации данных.')
    parts.append('')
    
    parts.append('---')
    parts.append('*Автоматический анализ Фазы E (18.05.2026)*')
    parts.append('*Источники: hh.ru, Rusprofile, Yougile*')
    
    return '\n'.join(parts)

def generate_yougile_block(info, reviews_result, links_result, has_links):
    """Generate the Yougile card description block"""
    blocks = []
    
    blocks.append(f'━ Профиль компании ━')
    blocks.append(f'Скор: {info["score"]}/100 | ✅ Passed')
    priority = '🔴 Горячий (75+)' if info['score'] >= 75 else '🟡 Тёплый (50-74)'
    blocks.append(f'Приоритет: {priority}')
    blocks.append(f'ИНН: {info["inn"]}')
    blocks.append(f'Адрес: {info["address"][:80]}')
    blocks.append(f'Сайт: {info["site"]}')
    blocks.append(f'ОКВЭД: {info["okved"]}')
    blocks.append(f'Выручка: {info["revenue"]} | Прибыль: {info["profit"]}')
    
    blocks.append(f'')
    blocks.append(f'━ ЛПР и контакты ━')
    blocks.append(f'Директор: {info["director"]}')
    blocks.append(f'Телефон: {"; ".join(info["phones"][:2])}')
    blocks.append(f'Email: {"; ".join(info["emails"][:2])}')
    
    blocks.append(f'')
    blocks.append(f'━ Сайт (анализ) ━')
    blocks.append(f'Тип производства: не определён')
    blocks.append(f'ERP/MES: не найдены')
    
    blocks.append(f'')
    blocks.append(f'━ Госзакупки ━')
    gz = info['gz']
    if gz:
        blocks.append(f'Контракты: {gz.get("total_contracts", "?")}')
    else:
        blocks.append(f'Контракты: нет данных')
    
    blocks.append(f'')
    blocks.append(f'━ Аналитическая работа ━')
    
    # Pain points for summary
    pain_points = []
    if info['margin'] != 'N/A':
        try:
            margin_val = float(info['margin'].replace('%', ''))
            if margin_val < 3:
                pain_points.append(f'Низкая рентабельность ({info["margin"]})')
        except:
            pass
    
    if reviews_result and reviews_result.get('rating'):
        pain_points.append(f'Рейтинг работодателя {reviews_result["rating"]}/5')
    
    if has_links:
        pain_points.append('Входит в группу компаний')
    
    if pain_points:
        blocks.append(f'Основная боль: {"; ".join(pain_points)}')
    else:
        blocks.append(f'Основная боль: требуется дополнительное исследование')
    
    if reviews_result and reviews_result.get('signals'):
        blocks.append(f'Сигналы: {"; ".join(reviews_result["signals"])}')
    
    # Links
    if has_links and links_result and info['inn'] in links_result:
        link_strs = []
        for linked_inn, link_info in links_result[info['inn']]['links'].items():
            link_strs.append(f'{link_info["name"]} [{", ".join(link_info["types"])}]')
        if link_strs:
            blocks.append(f'Связанные компании: {"; ".join(link_strs)}')
    
    blocks.append(f'Статус: ✅ Анализ выполнен 18.05.2026')
    
    return '\n'.join(blocks)

def process_company(c, links_data):
    """Process a single company for Phase E"""
    info = get_company_info(c)
    inn = info['inn']
    task_id = info['task_id']
    name = info['name']
    
    if not task_id:
        print(f'  ⬜ {name}: нет yougile_task_id, пропускаем')
        return False
    
    if phase_e_already_done(task_id):
        print(f'  ✅ {name}: Фаза E уже выполнена')
        return True
    
    print(f'  🔄 {name} (скор {info["score"]})...', end=' ', flush=True)
    
    # Step 1: Try to find on hh.ru via HTTP
    employer_id = try_find_employer_on_hh(name)
    employer_result = employer_id
    
    # Step 2: Get reviews
    reviews_result = None
    if employer_id and employer_id.isdigit():
        reviews_result = get_employer_reviews(employer_id)
    
    # Step 3: Check links
    has_links = inn in links_data
    
    # Step 4: Generate analysis text
    analysis_text = build_analysis_text(info, employer_result, reviews_result, links_data)
    
    # Step 5: Save analysis file
    filepath = save_analysis_file(inn, analysis_text)
    print(f'файл сохранён', end='', flush=True)
    
    # Step 6: Get current Yougile task
    try:
        task = get_yougile_task(task_id)
        current_desc = task.get('description', '')
        
        # Try to find and replace the analytical work block
        new_desc = current_desc
        
        # Append the full analysis
        full_block = f"""
=== ПОЛНЫЙ ОТЧЁТ АНАЛИТИЧЕСКОЙ РАБОТЫ ===

{analysis_text}
"""
        new_desc = current_desc + full_block
        
        # Update Yougile
        update_yougile_task(task_id, new_desc)
        print(' → ✅ Yougile обновлена')
        return True
        
    except Exception as e:
        print(f' → ❌ Ошибка Yougile: {str(e)[:80]}')
        return False

def main():
    print('=' * 60)
    print('🚀 МАССОВЫЙ ЗАПУСК ФАЗЫ E')
    print('=' * 60)
    print()
    
    data = load_data()
    links_data = load_links()
    
    # Separate hot and warm
    passed = [c for c in data if c.get('passed')]
    hot = sorted([c for c in passed if c.get('total_score', 0) >= 75], 
                 key=lambda x: x.get('total_score', 0), reverse=True)
    warm = sorted([c for c in passed if 50 <= c.get('total_score', 0) < 75],
                  key=lambda x: x.get('total_score', 0), reverse=True)
    
    print(f'Всего passed: {len(passed)}')
    print(f'Горячих (75+): {len(hot)}')
    print(f'Тёплых (50-74): {len(warm)}')
    print()
    
    # Process hot first
    print('🔴 ОБРАБОТКА ГОРЯЧИХ (75+)')
    print('-' * 40)
    hot_done = 0
    for c in hot:
        if process_company(c, links_data):
            hot_done += 1
        time.sleep(1.5)  # Rate limit: be gentle to hh.ru
    
    print()
    print(f'✅ Горячих обработано: {hot_done}/{len(hot)}')
    print()
    
    # Process warm
    print('🟡 ОБРАБОТКА ТЁПЛЫХ (50-74)')
    print('-' * 40)
    warm_done = 0
    for c in warm:
        if process_company(c, links_data):
            warm_done += 1
        time.sleep(1.5)
    
    print()
    print(f'✅ Тёплых обработано: {warm_done}/{len(warm)}')
    print()
    
    print('=' * 60)
    print(f'ИТОГ: {hot_done + warm_done}/{len(passed)} компаний')
    print('=' * 60)

if __name__ == '__main__':
    main()
