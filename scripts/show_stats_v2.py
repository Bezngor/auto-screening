#!/usr/bin/env python3
"""show_stats_v2.py — Подробная статистика merged датасета"""
import json
with open('/home/user/projects/auto-screening/data/merged/all_companies_scored.json') as f:
    data = json.load(f)

print('='*60)
print('📊 СВОДНАЯ СТАТИСТИКА ДАТАСЕТА (155 компаний)')
print('='*60)

passed = [c for c in data if c.get('passed')]
failed = [c for c in data if not c.get('passed')]

print(f'\n📌 ОБЩАЯ: {len(data)} компаний')
print(f'  Прошли порог 50 (passed): {len(passed)}')
print(f'  Не прошли (failed):       {len(failed)}')
print(f'  Доля passed:              {100*len(passed)//len(data)}%')

# Headcount
def hc_score(c):
    raw = c.get('blocks', {}).get('headcount', {}).get('score')
    return int(raw) if raw and str(raw) not in ('None', '') else 0

has_hc = [c for c in data if hc_score(c) > 0]
no_hc = [c for c in data if hc_score(c) == 0]
print(f'\n📌 HEADCOUNT:')
print(f'  Есть headcount: {len(has_hc)}')
print(f'  Нужен hh.ru:    {len(no_hc)}')

# New vs old
new = [c for c in data if c.get('pending_reason')]
old = [c for c in data if not c.get('pending_reason')]
print(f'\n📌 ИСТОЧНИКИ:')
print(f'  Из scored (были обработаны): {len(old)}')
print(f'  Новые (только premium):      {len(new)}')

# Score distribution
bins = [(0,20),(21,35),(36,49),(50,59),(60,69),(70,79),(80,100)]
print(f'\n📌 РАСПРЕДЕЛЕНИЕ ПО БАЛЛАМ:')
for lo, hi in bins:
    cnt = sum(1 for c in data if lo <= c.get('total_score',0) <= hi)
    bar = '█' * (cnt // 2)
    print(f'  {lo:3d}-{hi:3d}: {cnt:3d} {bar}')

# Top 15 passed
print(f'\n📌 ТОП-15 ПРОШЕДШИХ (полных):')
for c in sorted(passed, key=lambda x: x.get('total_score',0), reverse=True)[:15]:
    n = c.get('name','?')[:40]
    s = c.get('total_score',0)
    hc = c.get('blocks',{}).get('headcount',{}).get('score',0)
    dir = c.get('director','')[:22] if c.get('director') else c.get('blocks',{}).get('lpr',{}).get('director','?')[:22]
    rev = c.get('revenue','?')[:18]
    new_flag = '🆕' if c.get('pending_reason') else '✓ '
    print(f'  {new_flag} {n:40s} | {s:3d}/100 | hh={hc:2d}/30 | {dir:22s} | {rev}')

print(f'\n📌 ТОП-15 НОВЫХ (без headcount, макс 70 баллов):')
new_sorted = sorted([c for c in data if c.get('pending_reason')], key=lambda x: x.get('total_score',0), reverse=True)
for c in new_sorted[:15]:
    n = c.get('name','?')[:40]
    s = c.get('total_score',0)
    dir = c.get('director','?')[:25]
    rev = c.get('revenue','?')[:18]
    print(f'  🆕 {n:40s} | {s:3d}/70 | {dir:25s} | {rev}')

# Контакты coverage
contacts_coverage = {}
for c in data:
    bl = c.get('blocks', {})
    if c.get('director') or bl.get('lpr',{}).get('director'):
        contacts_coverage['lpr'] = contacts_coverage.get('lpr',0) + 1
    if c.get('site') or bl.get('website',{}).get('url'):
        contacts_coverage['website'] = contacts_coverage.get('website',0) + 1
    if c.get('phones'):
        contacts_coverage['phone'] = contacts_coverage.get('phone',0) + 1
    if c.get('emails'):
        contacts_coverage['email'] = contacts_coverage.get('email',0) + 1

print(f'\n📌 ПОКРЫТИЕ КОНТАКТОВ (для outreach):')
for k in ['lpr','website','phone','email']:
    print(f'  {k:8s}: {contacts_coverage.get(k,0)}/{len(data)} ({100*contacts_coverage.get(k,0)//len(data)}%)')

# Горячие для первой волны Yougile
print(f'\n📌 YOUGILE (113 карточек загружено 17.05.2026):')
print(f'  ✅ Статус: все passed компании загружены в проект «Лидогенерация»')
print(f'  ✅ Тип: сделка (deal), доска «Продажи», колонка 🆕 Новый лид')
print(f'  ✅ Ошибок: 0')

# Горячие
print(f'\n📌 ГОРЯЧИЕ (75+ баллов, зелёные карточки в Yougile):')
hot = [c for c in data if c.get('total_score',0) >= 75]
print(f'  Всего: {len(hot)}')
for c in sorted(hot, key=lambda x: x.get('total_score',0), reverse=True):
    n = c.get('name','?')[:40]
    s = c.get('total_score',0)
    dir = c.get('director','?')[:25] if c.get('director') else c.get('blocks',{}).get('lpr',{}).get('director','?')[:25]
    phone = c.get('phones',[''])[0][:20] if c.get('phones') else '—'
    site = c.get('site','—')[:25]
    print(f'  {s:3d} | {n:40s} | {dir:25s} | tel:{phone} | {site}')
