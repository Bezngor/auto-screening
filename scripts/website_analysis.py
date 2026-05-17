#!/usr/bin/env python3
"""
website_analysis.py — Анализ сайта компании (Фаза 2 по алгоритму v1.4).
Структура данных + сохранение в датасет.

Использование:
  python3 -c "
    from scripts.website_analysis import save_site_analysis
    save_site_analysis('inn', 'url', analysis_dict)
  "
"""

import json, datetime

BASE_DIR = '/home/user/projects/auto-screening'
DATA_FILE = BASE_DIR + '/data/merged/all_companies_scored.json'

# ── Структура анализа сайта (согласно Алгоритму v1.4) ──
SITE_ANALYSIS_SCHEMA = {
    # === Блок A (подтверждение) ===
    "company_type": "",          # "производство" / "торговля" / "услуги"
    "production_type": "",       # "контрактное" / "дискретное" / "процессное" / "смешанное"
    "product_type": "",          # что производят (косметика, БАД, химия...)
    
    # === Блок B3/B4 — Сигналы ===
    "has_expansion_news": False,     # B3: расширение мощностей
    "expansion_news_text": "",       # что конкретно
    "mentions_erp_mes": False,       # B4: упоминания ERP/MES (false = +2 балла)
    "mentions_1c": False,            # C1: 1С на сайте
    
    # === Блок C — Зрелость процессов ===
    "tools_mentioned": "",           # C1: Excel, 1С, ERP, ничего
    "has_production_page": False,    # C4: раздел "Производство"/"Оборудование"
    "equipment_description": "",     # C4: современное/старое
    "quality_standards": "",         # ISO, GMP
    
    # === Блок D — ЛПР ===
    "has_team_page": False,          # D1/D3: раздел "Команда"/"Руководство"
    "director_on_site": "",          # D1: ФИО директора на сайте
    
    # === Блок E — Стратегия ===
    "has_news_section": False,       # E2: раздел новостей
    "latest_news": "",               # E2: последняя новость
    "investment_signs": "",          # E2: инвестиции, покупка оборудования
    
    # === Контакты (D3) ===
    "contacts_on_site": {
        "phone": "",
        "email": "",
        "address": "",
    },
    
    # === Meta ===
    "site_type": "",                 # корпоративный / магазин / лендинг
    "notes": "",                     # примечания
    "analysis_date": datetime.datetime.now().isoformat(),
}


# ── Функция для ручного сохранения ──
def save_site_analysis(inn, url, analysis_dict, data_file=DATA_FILE):
    with open(data_file) as f:
        data = json.load(f)
    
    found = None
    for c in data:
        if c.get('inn', '').replace(' ', '') == inn.replace(' ', ''):
            found = c
            break
    
    if not found:
        print(f'❌ Компания с ИНН {inn} не найдена')
        return False
    
    # Сохраняем в blocks.website_analysis
    analysis_dict['url'] = url
    analysis_dict['analysis_date'] = datetime.datetime.now().isoformat()
    found.setdefault('blocks', {})['website_analysis'] = analysis_dict
    
    with open(data_file, 'w') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f'✅ {found["name"][:40]:40s} | сайт проанализирован | {url}')
    return True


# ── Функция для подсчёта баллов из анализа ──
def calculate_website_scores(analysis):
    """Возвращает дополнительные баллы на основе анализа сайта."""
    scores = {}
    
    # C1: инструменты — макс 8 баллов
    tools = analysis.get('tools_mentioned', '').lower()
    if 'erp' in tools or 'mes' in tools:
        scores['c1'] = 2
    elif '1с' in tools or '1C' in tools:
        scores['c1'] = 5
    elif tools == 'excel' or analysis.get('mentions_erp_mes') == False:
        scores['c1'] = 8  # только Excel или ничего → незрелые
    else:
        scores['c1'] = 8  # по умолчанию для производственных без упоминаний
    
    # C2: наличие MES/ERP — макс 5 баллов
    if analysis.get('mentions_erp_mes'):
        scores['c2'] = 3  # есть, но неясно используется ли
    elif analysis.get('mentions_1c'):
        scores['c2'] = 3  # 1С есть
    else:
        scores['c2'] = 5  # нет вообще → зелёный сигнал
    
    # C4: технологическая зрелость — макс 3 балла
    eq = analysis.get('equipment_description', '').lower()
    if 'современ' in eq and ('автоматизир' in eq or 'нов' in eq):
        scores['c4'] = 3  # современное оборудование + устаревшее ПО
    elif 'автоматизир' in eq:
        scores['c4'] = 2
    else:
        scores['c4'] = 1
    
    # B4: нет упоминаний ERP/MES → +2 балла
    scores['b4_no_erp'] = 2 if not analysis.get('mentions_erp_mes') else 0
    
    # E2: инвестиции/расширение — макс 2 балла
    scores['e2_investment'] = 2 if analysis.get('has_expansion_news') else 0
    
    # B3: расширение мощностей — макс 3 балла
    scores['b3_expansion'] = 3 if analysis.get('has_expansion_news') else 0
    
    # D1: подтверждение ЛПР на сайте — макс 8 баллов
    scores['d1_confirmed'] = 8 if analysis.get('director_on_site') else 4 if analysis.get('has_team_page') else 1
    
    return scores


if __name__ == '__main__':
    print('Структура анализа сайта (SITE_ANALYSIS_SCHEMA):')
    for k, v in SITE_ANALYSIS_SCHEMA.items():
        if isinstance(v, dict):
            print(f'  {k}: {{...}}')
            for kk, vv in v.items():
                print(f'    {kk}: {repr(vv)}')
        else:
            print(f'  {k}: {repr(v)}')
