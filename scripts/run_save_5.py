#!/usr/bin/env python3
import json, sys
sys.path.insert(0, '/home/user/projects/auto-screening')
from scripts.website_analysis import save_site_analysis

analysis = {
    'company_type': 'производство',
    'production_type': 'процессное',
    'product_type': 'автокосметика, бытовая химия, промышленная химия, очистители, полироли, автошампуни',
    'has_expansion_news': True,
    'expansion_news_text': 'Завод открыт во Владивостоке, публикации в СМИ (FishNews, Комсомольская правда, Минвостокразвития). Статья об открытии завода.',
    'mentions_erp_mes': False,
    'mentions_1c': False,
    'tools_mentioned': 'ничего',
    'has_production_page': True,
    'equipment_description': 'современное автоматизированное: 8 реакторов, 2 автоматические линии розлива, 6 полуавтоматов, 2 автомата сборки коробов, установка водоподготовки, этикетировочные машины, датировщики, термоусадка',
    'quality_standards': 'контроль качества на всех этапах, совместный контроль с корейским партнером Kangaroo; проверка каждой партии (плотность, сухой остаток, рН)',
    'has_team_page': False,
    'director_on_site': '',
    'has_news_section': False,
    'latest_news': '',
    'investment_signs': 'Открытие нового завода во Владивостоке; публикации в СМИ о запуске производства',
    'contacts_on_site': {
        'phone': '8 800 100 17 79',
        'email': 'info@kngchem.com',
        'address': 'г. Владивосток, ул. Шкотовская, 28. Координаты: 43.2475, 132.023861'
    },
    'site_type': 'корпоративный',
    'notes': 'Современный завод во Владивостоке. Площадь 1600 м². 8 производственных линий (2 автомат, 6 полуавтомат). Производят автокосметику (бренд Kangaroo), бытовую химию (Kangaroo Home), промхимию. 35 работников. 25 000 ед. продукции за смену. Есть страницы: О компании, О заводе, Продукция, Контроль качества. Нет команды/руководства, нет новостей (но есть публикации в СМИ о заводе). Нет ERP/MES/1С.'
}
save_site_analysis('2543136576', 'http://kngchem.com/', analysis)
print('OK')
