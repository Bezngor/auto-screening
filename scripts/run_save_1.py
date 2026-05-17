#!/usr/bin/env python3
"""Save site analysis for ПК Стратегия"""
import json, sys
sys.path.insert(0, '/home/user/projects/auto-screening')
from scripts.website_analysis import save_site_analysis

analysis = {
    'company_type': 'производство',
    'production_type': 'процессное',
    'product_type': 'мыльная стружка, сырьё для косметики и мыловарения',
    'has_expansion_news': False,
    'expansion_news_text': '',
    'mentions_erp_mes': False,
    'mentions_1c': False,
    'tools_mentioned': 'ничего',
    'has_production_page': True,
    'equipment_description': 'собственное производство мыльной стружки, складские мощности',
    'quality_standards': 'строгий контроль качества (собственные формулировки)',
    'has_team_page': False,
    'director_on_site': '',
    'has_news_section': False,
    'latest_news': '',
    'investment_signs': '',
    'contacts_on_site': {
        'phone': '+7 (495) 287-12-09, +7 (499) 616-44-15, +7 (903) 008-85-66',
        'email': 'info@soap.am, zakaz@soap.am',
        'address': '115407, г. Москва, ул. Речников, д. 19, офис 10 (офис); Тульская область, Узловский район, с. Ивановка (производство/склад)'
    },
    'site_type': 'корпоративный',
    'notes': 'Торгово-производственная компания. Основной бизнес — оптовая поставка сырья для мыловарения и косметики. Есть собственное производство мыльной стружки. Нет разделов Команда, Новости. Нет упоминаний ERP/MES/1С.'
}
result = save_site_analysis('7725394041', 'http://soap.am/', analysis)
print('Result:', result)
