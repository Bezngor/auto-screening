#!/usr/bin/env python3
"""
update_deep_analysis.py — Сохраняет результаты глубокого hh.ru анализа
в единый датасет (all_companies_scored.json).

Использование:
  python3 scripts/update_deep_analysis.py --inn 7825119169 --data '<JSON>'
  python3 scripts/update_deep_analysis.py --batch <batch_file>
"""

import json, sys, os, datetime

BASE_DIR = '/home/user/projects/auto-screening'
DATA_FILE = os.path.join(BASE_DIR, 'data/merged/all_companies_scored.json')
RESULTS_DIR = os.path.join(BASE_DIR, 'batches/hh_deep_results')
os.makedirs(RESULTS_DIR, exist_ok=True)


def save_deep_analysis(inn, deep_data):
    """Сохраняет результаты глубокого анализа для одной компании."""
    with open(DATA_FILE) as f:
        data = json.load(f)
    
    found = None
    for c in data:
        if c.get('inn', '').replace(' ', '') == inn.replace(' ', ''):
            found = c
            break
    
    if not found:
        print(f'❌ Компания с ИНН {inn} не найдена')
        return False
    
    # Записываем deep-данные
    deep_data['analysis_date'] = datetime.datetime.now().isoformat()
    found.setdefault('blocks', {})['vacancies_deep'] = deep_data
    
    # Пересчитываем headcount score с учётом deep-данных
    hc_deep = deep_data.get('headcount_deep', {})
    if hc_deep:
        # Обновляем блок headcount
        found['blocks']['headcount'] = {
            'score': hc_deep.get('score', 0),
            'max': 30,
            'data_source': 'hh.ru_browser_deep',
            'total_vacancies': deep_data.get('vacancies_total', 0),
            'signals': deep_data.get('signals', {}),
            'parsed_at': datetime.datetime.now().isoformat(),
        }
        
        # Пересчитываем total_score
        old_hc = found.get('blocks', {}).get('headcount', {}).get('score', 0)
        new_hc = hc_deep.get('score', 0)
        current_total = found.get('total_score', 0)
        
        # Если раньше headcount не было — добавляем к текущему (который уже без hh.ru)
        if old_hc == 0 or str(old_hc) in ('None', ''):
            found['total_score'] = current_total + new_hc
        else:
            # Было 0-30, стало другое значение — корректируем
            found['total_score'] = current_total - int(old_hc) + new_hc
        
        found['max_possible'] = 100
        found['passed'] = found.get('total_score', 0) >= 50
        found['pending_reason'] = None if found.get('total_score', 0) >= 50 else 'low_score'
    
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f'✅ {found["name"][:45]:45s} | deep-анализ сохранён | '
          f'headcount: {hc_deep.get("score", "?")}/30 | '
          f'total: {found.get("total_score", "?")}/100')
    return True


def manual_save(inn, vacancies_count, signals, keywords_found, vacancy_titles, dates):
    """Упрощённый вызов для сохранения вручную (из чата)."""
    
    # Вычисляем headcount score
    if vacancies_count == 0: hc_base = 0
    elif vacancies_count == 1: hc_base = 10
    elif 2 <= vacancies_count <= 4: hc_base = 20
    elif 5 <= vacancies_count <= 9: hc_base = 15
    else: hc_base = 0
    
    hc_bonus = 5 if signals.get('technologist_chemist') else 0
    hc_score = max(0, min(30, hc_base + hc_bonus))
    
    # Собираем deep_data
    deep_data = {
        'vacancies_total': vacancies_count,
        'vacancies_list': [{'title': t, 'date': d or ''} for t, d in zip(vacancy_titles, dates[:vacancies_count])],
        'signals': signals,
        'requirements_keywords': keywords_found,
        'vacancy_dates': dates,
        'analysis_date': datetime.datetime.now().isoformat(),
        'headcount_deep': {
            'score': hc_score,
            'base': hc_base,
            'bonus': hc_bonus,
            'total_vacancies': vacancies_count,
        }
    }
    
    return save_deep_analysis(inn, deep_data)


if __name__ == '__main__':
    if '--inn' in sys.argv:
        idx = sys.argv.index('--inn')
        inn = sys.argv[idx + 1]
        
        print('📝 Введите данные вручную:')
        vacancies = int(input('  Всего вакансий: '))
        print('  Сигналы (через запятую или пусто): ')
        print('    dispatcher_planner, mes_erp_vacancy, technologist_chemist,')
        print('    rotation_detected, active_hiring_5plus, excel_in_requirements,')
        print('    whatsapp_in_requirements, erp_mes_mentioned')
        signal_input = input('  Сигналы: ').strip()
        
        signals = {
            'dispatcher_planner': False,
            'mes_erp_vacancy': False,
            'technologist_chemist': False,
            'rotation_detected': False,
            'active_hiring_5plus': False,
            'excel_in_requirements': False,
            'whatsapp_in_requirements': False,
            'erp_mes_mentioned': False,
            'crm_mentioned': False,
            'documentation_focus': False,
        }
        if signal_input:
            for s in signal_input.split(','):
                s = s.strip()
                if s in signals:
                    signals[s] = True
        
        print('  Названия вакансий (по одной на строку, пустая строка = конец):')
        titles = []
        while True:
            t = input('  > ')
            if not t:
                break
            titles.append(t)
        
        manual_save(inn, vacancies, signals, [], titles, [])
    else:
        print('Использование:')
        print('  python3 scripts/update_deep_analysis.py --inn <ИНН>')
        print('  Затем введи данные вручную')
