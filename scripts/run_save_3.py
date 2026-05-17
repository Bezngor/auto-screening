#!/usr/bin/env python3
import json, sys
sys.path.insert(0, '/home/user/projects/auto-screening')
from scripts.website_analysis import save_site_analysis

analysis = {
    'company_type': 'производство',
    'production_type': 'контрактное',
    'product_type': 'косметика (пеномойная продукция, уход за волосами, детская косметика, гостиничная косметика)',
    'has_expansion_news': True,
    'expansion_news_text': '2022: переезд на новую площадку, расширение с 1000 до 6000 кв.м. 2023: закуплены новые производственные линии, объем вырос на 25%. 2024: нарастили производство, расширили штат. 2025: расширение складских площадей, расширение штата лаборатории.',
    'mentions_erp_mes': False,
    'mentions_1c': False,
    'tools_mentioned': 'ничего',
    'has_production_page': True,
    'equipment_description': 'новые производственные линии, современное оборудование',
    'quality_standards': '',
    'has_team_page': False,
    'director_on_site': 'Дмитрий Карпов (сооснователь)',
    'has_news_section': False,
    'latest_news': 'страница новостей не найдена (404)',
    'investment_signs': 'Расширение площадей с 1000 до 6000 кв.м, закуп новых линий, наращивание штата',
    'contacts_on_site': {
        'phone': '+7 (495) 642 22 11',
        'email': 'info@kuafer.ru, stm@kuafer.ru',
        'address': 'офис: 129343, г. Москва, проезд Серебрякова, д. 14 БЦ "Сильвер Стоун" стр. 15 подъезд 3, этаж 2, офис 209; производство: 141865, Московская обл., Дмитровский г.о., рп Некрасовский, ул. Северная, д. 10'
    },
    'site_type': 'корпоративный',
    'notes': 'Контрактное производство косметики (OEM/ODM). Подробная история развития с 2017. Активное расширение мощностей каждый год. Сооснователь Дмитрий Карпов. Нет команды/руководства. Нет ERP/1С/автоматизации. Раздел новостей в меню есть, но страница отдаёт 404.'
}
save_site_analysis('7707369275', 'http://kuafer.ru/', analysis)
print('OK')
