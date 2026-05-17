#!/usr/bin/env python3
"""Save site analysis for Френчи Продактс"""
import json, sys
sys.path.insert(0, '/home/user/projects/auto-screening')
from scripts.website_analysis import save_site_analysis

analysis = {
    'company_type': 'производство',
    'production_type': 'смешанное',
    'product_type': 'лаки для ногтей, средства для ухода за ногтями, косметика для маникюра',
    'has_expansion_news': False,
    'expansion_news_text': '',
    'mentions_erp_mes': False,
    'mentions_1c': False,
    'tools_mentioned': 'ничего',
    'has_production_page': False,
    'equipment_description': '',
    'quality_standards': '',
    'has_team_page': False,
    'director_on_site': '',
    'has_news_section': True,
    'latest_news': 'Как укрепить ногти: пошаговый план ухода (04.05.2026)',
    'investment_signs': '',
    'contacts_on_site': {
        'phone': '+7 (495) 215-10-67',
        'email': 'frenchi@frenchi.ru',
        'address': 'юр. адрес: 115230, г. Москва, Варшавское ш., д. 46, этаж 7, помещ. 769; производство: 142290, Московская обл., г. Пущино, ул. Строителей, д. 10'
    },
    'site_type': 'корпоративный',
    'notes': 'Бренд FRENCHI Умная Эмаль. Производство в г. Пущино. Есть страница "Контрактное производство" (404 ошибка). Есть новости/статьи. Нет команды. Нет упоминаний ERP/MES/1С. ООО "Френчи Продактс" — ИНН 7706234123, юрлицо бренда. Также упоминается ООО "БОМИС-ТРЕЙД" (ИНН 7701218985).'
}
save_site_analysis('7706234123', 'http://frenchi.ru/', analysis)
print('OK')
