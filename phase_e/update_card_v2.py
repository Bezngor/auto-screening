import json, urllib.request

api_key = open('/home/user/projects/auto-screening/.env').read().split('YOUGILE_API_KEY=')[1].split('\n')[0].strip()
task_id = '1750b0cb-119a-4263-8633-81409cec9e03'

req = urllib.request.Request(
    f'https://yougile.com/api-v2/tasks/{task_id}',
    headers={'Authorization': f'Bearer {api_key}'}
)
with urllib.request.urlopen(req) as resp:
    task = json.loads(resp.read())

desc = task['description']

# Append the reviews/synthesis to the existing description
synthesis = """

=== ДОПОЛНИТЕЛЬНЫЙ АНАЛИЗ (18.05.2026) ===

--- Отзывы сотрудников (через hh.ru) ---
Рейтинг: 2,9 / 5 (удовлетворительно)
Рекомендуют: 30%
Отзывов: 10
Пример: «Столовая, график работы, всё по КЗОТ» (Март 2026, 5.0)
Вывод: рейтинг ниже среднего, что подтверждает кадровую текучку

--- Дополнительные контакты (hh.ru) ---
HR: Огородова Мария Николаевна
Тел: +7 (8332) 76-15-22 доб 11-86
Email: maria.ogorodova@kccc.ru

--- Ключевой сигнал компании ---
«В связи с кратным увеличением присутствия на рынке и увеличением штата
коммерческого департамента, мы приглашаем на работу.» — hh.ru

--- Связанные компании (перелинковка) ---
Компания входит в группу KCCC (Кирово-Чепецкая Химическая Компания),
крупнейший в РФ производитель ХСЗР. Бренд JOY — B2C-линейка.
Связь установлена через: joy@kccc.ru (email), общий адрес
"""

new_desc = desc + synthesis

data = json.dumps({'description': new_desc}).encode()
req = urllib.request.Request(
    f'https://yougile.com/api-v2/tasks/{task_id}',
    data=data,
    headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'},
    method='PUT'
)
with urllib.request.urlopen(req) as resp:
    result = json.loads(resp.read())
    print(f'✅ Updated: {result}')
    print(f'New length: {len(new_desc)} chars')
