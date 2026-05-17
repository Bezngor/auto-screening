#!/usr/bin/env python3
import json, sys
sys.path.insert(0, '/home/user/projects/auto-screening')
from scripts.website_analysis import save_site_analysis

analysis = {
    'company_type': '',
    'production_type': '',
    'product_type': '',
    'has_expansion_news': False,
    'expansion_news_text': '',
    'mentions_erp_mes': False,
    'mentions_1c': False,
    'tools_mentioned': '',
    'has_production_page': False,
    'equipment_description': '',
    'quality_standards': '',
    'has_team_page': False,
    'director_on_site': '',
    'has_news_section': False,
    'latest_news': '',
    'investment_signs': '',
    'contacts_on_site': {'phone': '', 'email': '', 'address': ''},
    'site_type': '',
    'notes': 'Сайт не загружается (таймаут)',
    'error': 'ERR_TIMEOUT'
}
save_site_analysis('7710391827', 'http://cosmetika.ru/', analysis)
print('OK')
