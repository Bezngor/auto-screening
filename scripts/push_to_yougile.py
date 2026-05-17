"""Push companies from scored dataset to Yougile kanban board."""
import json
import sys
import time
from pathlib import Path
from typing import Dict, Optional
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from yougile_config import API_KEY, COLUMNS, CARD_COLORS

DATASET = Path(__file__).parent.parent / 'data' / 'merged' / 'all_companies_scored.json'
API_BASE = 'https://yougile.com/api-v2'


# ─── API helpers ────────────────────────────────────

def api(method: str, path: str, body: Optional[Dict] = None) -> Dict:
    url = f'{API_BASE}{path}'
    data = json.dumps(body).encode() if body else None
    req = Request(url, data=data, method=method)
    req.add_header('Content-Type', 'application/json')
    req.add_header('Authorization', f'Bearer {API_KEY}')
    try:
        with urlopen(req) as resp:
            return json.loads(resp.read())
    except HTTPError as e:
        err = e.read().decode()[:500]
        print(f'  ❌ {method} {path}: {e.code} — {err}', file=sys.stderr)
        return {}


# ─── Build card description ─────────────────────────

def build_description(c: Dict) -> str:
    score = c.get('total_score', 0)
    passed = '✅ Passed' if score >= 50 else '❌ Failed'
    priority = '🔴 Горячий (75+)' if score >= 75 else '🟡 Тёплый (50-74)' if score >= 50 else '⚪ Низкий (<50)'
    
    name = c.get('name', '')
    inn = c.get('inn', '')
    ogrn = c.get('ogrn', '')
    address = c.get('address', '')
    okved = c.get('okved_main', '')
    revenue = c.get('revenue', '')
    profit = c.get('profit', '')
    
    director = c.get('director', '')
    phones = '; '.join(c.get('phones', [])) if c.get('phones') else ''
    emails = '; '.join(c.get('emails', [])) if c.get('emails') else ''
    site = c.get('site', '')
    
    # Website analysis
    wa = c.get('blocks', {}).get('website_analysis', {})
    prod_type = wa.get('production_type', 'не определён')
    product = wa.get('product_type', '')
    erp = 'не найдены' if not wa.get('mentions_erp_mes') else '⚠️ найдены (не наш клиент)'
    tools = wa.get('tools_mentioned', '')
    
    # Gov contracts
    gz = c.get('government_contracts', {})
    total_contracts = gz.get('total_contracts', 0) or gz.get('note', 'нет')
    
    # hh.ru signals
    blocks = c.get('blocks', {})
    hc = blocks.get('headcount', {})
    hc_score = hc.get('score', 0)
    hc_source = hc.get('source', 'нет данных')
    
    lines = [
        f'━━━ Профиль компании ━━━',
        f'Скор: {score}/100 | {passed}',
        f'Приоритет: {priority}',
        f'ИНН: {inn} | ОГРН: {ogrn}',
        f'Адрес: {address}',
        f'Сайт: {site}',
        f'ОКВЭД: {okved}',
        f'Выручка: {revenue} | Прибыль: {profit}',
        '',
        f'━━━ ЛПР и контакты ━━━',
        f'Директор: {director}',
        f'Телефон: {phones}',
        f'Email: {emails}',
        '',
        f'━━━ Сайт (анализ) ━━━',
        f'Тип производства: {prod_type}',
        f'Продукт: {product}',
        f'ERP/MES: {erp}',
        f'Инструменты: {tools}',
        '',
        f'━━━ Госзакупки ━━━',
        f'Контракты: {total_contracts}',
        f'Headcount (hh.ru): {hc_score}/30 (источник: {hc_source})',
        '',
        f'━━━ Аналитическая работа (Фаза E) ━━━',
        f'Основная боль: [заполнить]',
        f'Сигналы боли: [из hh.ru, отзывов, сайта]',
        f'Гипотеза ценности: [заполнить]',
        f'Статус: □ Не начата',
    ]
    return '\n'.join(lines)


def card_color(score: int) -> str:
    if score >= 75:
        return CARD_COLORS['hot']
    elif score >= 50:
        return CARD_COLORS['warm']
    return CARD_COLORS['paused']


# ─── Create cards ───────────────────────────────────

def create_card(company: Dict, column_id: str, dry_run: bool = False) -> Optional[str]:
    name = company.get('name', 'Неизвестно')
    score = company.get('total_score', 0)
    director = company.get('director', '')
    
    title = f'{name} [{score} баллов]'
    if director:
        title += f' — {director}'
    
    body = {
        'title': title,
        'columnId': column_id,
        'description': build_description(company),
        'color': card_color(score),
    }
    
    if dry_run:
        print(f'  [DRY-RUN] would create: {title}')
        return None
    
    result = api('POST', '/tasks', body)
    task_id = result.get('id')
    if task_id:
        print(f'  ✅ Карточка создана: id={task_id}')
    else:
        print(f'  ❌ Ошибка при создании «{title}»')
    return task_id


# ─── CLI ────────────────────────────────────────────

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Push leads to Yougile')
    parser.add_argument('--company', '-c', type=str, default=None,
                        help='Company name substring (for single test)')
    parser.add_argument('--dry-run', '-n', action='store_true',
                        help='Preview without creating')
    parser.add_argument('--batch', '-b', type=int, default=0,
                        help='Number of top companies to push (0 = all passed)')
    parser.add_argument('--min-score', type=int, default=50,
                        help='Minimum total_score threshold (default: 50)')
    args = parser.parse_args()
    
    with open(DATASET) as f:
        companies = json.load(f)
    
    # Filter
    if args.company:
        companies = [c for c in companies if args.company.lower() in c.get('name', '').lower()]
        if not companies:
            print(f'❌ Компания с «{args.company}» не найдена')
            return
    else:
        companies = [c for c in companies if c.get('total_score', 0) >= args.min_score]
        companies.sort(key=lambda x: x.get('total_score', 0), reverse=True)
    
    if args.batch and args.batch < len(companies):
        companies = companies[:args.batch]
    
    column_id = COLUMNS['new_lead']
    
    print(f'📦 Загружается {len(companies)} компаний в колонку 🆕 Новый лид')
    print(f'{"─" * 60}')
    
    for i, c in enumerate(companies, 1):
        name = c.get('name', '?')
        score = c.get('total_score', 0)
        print(f'\n[{i}/{len(companies)}] {name} [{score}]')
        
        if not args.dry_run:
            task_id = create_card(c, column_id, dry_run=False)
            if task_id:
                c['yougile_task_id'] = task_id
        
        if i < len(companies):
            time.sleep(1.2)  # rate limit ~50/min → 1.2s = 50/min safe
    
    if not args.dry_run and not args.company:
        # Save yougile IDs back to dataset
        with open(DATASET, 'w') as f:
            json.dump(companies, f, ensure_ascii=False, indent=2)
        print(f'\n💾 yougile_task_id сохранены в датасет')
    
    print(f'\n✅ Готово! {len(companies)} карточек обработано')


if __name__ == '__main__':
    main()
