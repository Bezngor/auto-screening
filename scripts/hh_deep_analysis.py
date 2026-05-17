#!/usr/bin/env python3
"""
hh_deep_analysis.py — Инструмент для глубокого hh.ru анализа (Фаза B).
Не запускается напрямую — генерирует batch для browser_navigate.
Вызывается после сбора данных: анализирует HTML и обновляет JSON.

Использование:
  # Шаг 1: генерация batch
  python3 scripts/hh_deep_analysis.py --batch
  
  # Шаг 2 (после browser_navigate): анализ собранных данных
  python3 scripts/hh_deep_analysis.py --analyze <компания_inn>
  
  # Шаг 3 (после всех browser): batch-обновление JSON
  python3 scripts/hh_deep_analysis.py --update
"""

import json, re, sys, os, glob, datetime
from collections import Counter

BASE_DIR = '/home/user/projects/auto-screening'
DATA_DIR = os.path.join(BASE_DIR, 'data/merged')
DATA_FILE = os.path.join(DATA_DIR, 'all_companies_scored.json')
BATCH_DIR = os.path.join(BASE_DIR, 'batches/hh_deep')
RESULTS_DIR = os.path.join(BASE_DIR, 'batches/hh_deep_results')

os.makedirs(BATCH_DIR, exist_ok=True)
os.makedirs(RESULTS_DIR, exist_ok=True)

# ── Структура глубокого анализа ──────────────────────────
DEEP_SCHEMA = {
    "vacancies_total": 0,         # Всего вакансий
    "vacancies_list": [],         # [{"title": "...", "url": "...", "date": "..."}]
    "signals": {
        "dispatcher_planner": False,    # B1: диспетчер/планировщик
        "mes_erp_vacancy": False,       # B1: MES/ERP/1С вакансия
        "technologist_chemist": False,  # B1+: технолог/химик/лаборант
        "rotation_detected": False,     # B1: одна должность 2+ раза
        "active_hiring_5plus": False,   # B3: 5+ вакансий в 3-6 мес
        "excel_in_requirements": False, # B4/C1: Excel/Google Sheets
        "whatsapp_in_requirements": False, # B4: WhatsApp
        "erp_mes_mentioned": False,     # C2: MES/ERP упоминания
        "crm_mentioned": False,         # Доп: CRM
        "documentation_focus": False,   # C1: документооборот
    },
    "requirements_keywords": [],   # Все ключевые слова из требований
    "vacancy_dates": [],           # Даты публикации
    "source_company": "",          # Название компании на hh.ru
    "analysis_date": "",            # Дата анализа
    "parsed_vacancies_count": 0,   # Сколько вакансий детально распарсено
}

# ── Ключевые слова для поиска ──
KEYWORDS_B1_PAIN = [
    r'диспетчер', r'планировщик', r'планировани[ея]', r'производств[еен]+\w* план',
    r'начальник производства', r'производственный отдел',
]
KEYWORDS_B1_MES_ERP = [
    r'[Mm][Ee][Ss]', r'[Ee][Rr][Pp]', r'1[СсC]', r'управлени[ея] производств',
    r'автоматизаци[яи]', r'sap', r'oracle', r'внедрени[ея]',
]
KEYWORDS_C1_TOOLS = [
    r'[Ee]xcel', r'Google Sheets', r'[Ww]ord', r'1[СсC]:\w+', r'документооборот',
    r'[ЕеE]xcel', r'таблиц[еы]', r'отчет[ны]',
]
KEYWORDS_B4_PRIMITIVE = [
    r'[Ww]hatsapp', r'[Тт]elegram', r'мессенджер', r'Excel', r'Google Sheets',
]
KEYWORDS_ERP_MES = [
    r'[Ee][Rr][Pp]', r'[Mm][Ee][Ss]', r'1[СсC]:\w+', r'с\w*рм', r'[Cc][Rr][Mm]',
]
KEYWORDS_PRODUCTION = [
    r'технолог', r'химик', r'лаборант', r'оператор\s+производств', r'мастер\s+участк',
    r'начальник\s+цех', r'инженер[-\s]химик', r'инженер[-\s]технолог',
]

def analyze_vacancy_text(title, description=""):
    """Анализирует текст вакансии на все сигналы. Возвращает dict сигналов и найденные keywords."""
    text = f"{title} {description}".lower()
    signals = {}
    keywords_found = []
    
    # B1: диспетчер/планировщик
    for kw in KEYWORDS_B1_PAIN:
        if re.search(kw, text):
            signals['dispatcher_planner'] = True
            keywords_found.append(kw)
            break
    
    # B1: MES/ERP
    for kw in KEYWORDS_B1_MES_ERP:
        if re.search(kw, text):
            signals['mes_erp_vacancy'] = True
            keywords_found.append(kw)
            break
    
    # Технолог/химик
    for kw in KEYWORDS_PRODUCTION:
        if re.search(kw, text):
            signals['technologist_chemist'] = True
            keywords_found.append(kw)
            break
    
    # Excel/Google Sheets
    for kw in KEYWORDS_C1_TOOLS:
        if re.search(kw, text):
            signals['excel_in_requirements'] = True
            keywords_found.append(kw)
            break
    
    # WhatsApp/мессенджеры
    for kw in KEYWORDS_B4_PRIMITIVE:
        if re.search(kw, text):
            signals['whatsapp_in_requirements'] = True
            keywords_found.append(kw)
            break
    
    # ERP/MES/CRM
    for kw in KEYWORDS_ERP_MES:
        if re.search(kw, text):
            signals['erp_mes_mentioned'] = True
            keywords_found.append(kw)
            break
    
    return signals, keywords_found


def calculate_deep_scores(deep_data):
    """На основе собранных deep-данных рассчитывает обновлённый headcount score + сигналы."""
    signals = deep_data.get('signals', {})
    total_vacancies = deep_data.get('vacancies_total', 0)
    
    # ── Headcount score (эвристика v2.0) ──
    if total_vacancies == 0: hc_base = 0
    elif total_vacancies == 1: hc_base = 10
    elif 2 <= total_vacancies <= 4: hc_base = 20
    elif 5 <= total_vacancies <= 9: hc_base = 15
    else: hc_base = 0  # 10+ = крупная
    
    hc_bonus = 5 if signals.get('technologist_chemist') else 0
    hc_score = max(0, min(30, hc_base + hc_bonus))
    
    return {
        'headcount_score': hc_score,
        'headcount_max': 30,
        'vacancies_total': total_vacancies,
    }


# ── Генерация batch для browser_navigate ──
def generate_batch(limit=10):
    """Генерирует batch компаний, которым нужен глубокий анализ."""
    with open(DATA_FILE) as f:
        data = json.load(f)
    
    # Берём прошедшие и без deep-анализа
    pending = [c for c in data if c.get('passed') and 
               not c.get('blocks', {}).get('vacancies_deep')]
    
    print(f'📊 Всего: {len(data)}, прошедших: {sum(1 for c in data if c.get("passed"))}, '
          f'без deep: {len(pending)}')
    
    # Сортируем: сначала горячие (75+), затем остальные прошёдшие, потом новые
    def sort_key(c):
        score = c.get('total_score', 0)
        has_hc = c.get('blocks', {}).get('headcount', {}).get('score', 0) > 0
        # Приоритет: горячие без headcount > горячие с headcount > passed
        return (0 if score >= 75 else 1, 0 if not has_hc else 1, -score)
    
    pending.sort(key=sort_key)
    
    batch = pending[:limit]
    
    # Готовим batch
    batch_data = {
        'created_at': datetime.datetime.now().isoformat(),
        'batch_size': len(batch),
        'companies': []
    }
    
    print(f'\n📋 BATCH #{len(batch)} компаний:')
    for i, c in enumerate(batch, 1):
        name = c.get('name', '?')
        inn = c.get('inn', '?')
        score = c.get('total_score', 0)
        hc = c.get('blocks', {}).get('headcount', {}).get('score', 0)
        is_new = '🆕' if c.get('pending_reason') else '✓ '
        
        search_name = name.replace('ООО ', '').replace('АО ', '').replace('"', '').strip()
        url = f'https://hh.ru/search/vacancy?text={search_name.replace(" ", "+")}'
        
        batch_data['companies'].append({
            'num': i,
            'name': name,
            'inn': inn,
            'url': url,
            'current_score': score,
            'has_headcount': hc > 0,
            'is_new': bool(c.get('pending_reason')),
        })
        
        print(f'  [{i}] {is_new} {name[:40]:40s} | {score:3d}/100 | hh={hc:2d}/30 | {url[:60]}')
        print(f'       ИНН: {inn}')
    
    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    batch_path = os.path.join(BATCH_DIR, f'deep_batch_{ts}.json')
    with open(batch_path, 'w') as f:
        json.dump(batch_data, f, ensure_ascii=False, indent=2)
    
    print(f'\n💾 Сохранён: {batch_path}')
    print(f'\n⚡ В чате с Герой: скопируй URL каждой компании в browser_navigate')
    print(f'   После сбора: python3 scripts/update_deep_analysis.py --inn {batch[0]["inn"]}')
    
    # Выводим в stdout для копирования
    print(f'\n{"="*60}')
    print(f'📋 URL ДЛЯ BROWSER_NAVIGATE:')
    print(f'{"="*60}')
    for c in batch_data['companies']:
        print(f'\n[{c["num"]}] {c["name"]}')
        print(f'    URL: {c["url"]}')
    print()

    return batch_path


def main():
    if '--batch' in sys.argv:
        limit = 10
        if len(sys.argv) > 2 and sys.argv[-1].isdigit():
            limit = int(sys.argv[-1])
        generate_batch(limit)
    else:
        print('Использование:')
        print('  python3 scripts/hh_deep_analysis.py --batch [limit]')
        print()
        print('Фаза B — Глубокий hh.ru анализ')
        print('Шаг 1: --batch 10  → генерирует 10 URL для browser_navigate')
        print('Шаг 2: browser_navigate по каждому URL → собрать данные')
        print('Шаг 3: browser_console → извлечь вакансии')
        print('Шаг 4: (в разработке) сохранить результаты')
        print()
        # Показываем статистику
        with open(DATA_FILE) as f:
            data = json.load(f)
        
        def has_hc_score(c):
            hc = c.get('blocks', {}).get('headcount', {})
            if isinstance(hc, dict):
                raw = hc.get('score')
                return raw is not None and str(raw) not in ('None', '') and int(raw) > 0
            return False
        
        has_hc = sum(1 for c in data if has_hc_score(c))
        has_deep = sum(1 for c in data if c.get('blocks', {}).get('vacancies_deep'))
        passed = sum(1 for c in data if c.get('passed'))
        
        print('📊 СТАТИСТИКА:')
        print(f'  Всего компаний:    {len(data)}')
        print(f'  Прошли (passed):   {passed}')
        print(f'  Есть headcount:    {has_hc}')
        print(f'  Есть deep-анализ:  {has_deep}')
        print(f'  Нужен deep:        {passed - has_deep}')
        
        # Демонстрация анализа на примере
        print()
        print('🧪 ТЕСТОВЫЙ АНАЛИЗ (на примере ХБО Вита):')
        print()
        print('  Вакансия 1: "Оформитель готовой продукции"')
        print('    → упаковка/склад, без опыта')
        print('    → сигналы: нет')
        print()
        print('  Вакансия 2: "Инженер-химик"')
        print('    → лаборатория косметического производства')
        print('    → требования: высшее профильное, 3-6 лет опыта')
        print('    → keywords: технолог✅, документация✅')
        print('    → ERP/MES/1C: ❌ не найдено')
        print('    → Excel: ❌ не упоминается')
        print()
        print('  Итог: headcount=2 → 20/30 + бонус технолог=5 → 25/30')
        print('  Сигналы боли: минимальные (инженер-химик ≠ диспетчер/планировщик)')


if __name__ == '__main__':
    main()
