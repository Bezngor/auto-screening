import json, urllib.request

api_key = open('/home/user/projects/auto-screening/.env').read().split('YOUGILE_API_KEY=')[1].split('\n')[0].strip()
task_id = '1750b0cb-119a-4263-8633-81409cec9e03'

# Get current description
req = urllib.request.Request(
    f'https://yougile.com/api-v2/tasks/{task_id}',
    headers={'Authorization': f'Bearer {api_key}'}
)
with urllib.request.urlopen(req) as resp:
    task = json.loads(resp.read())

desc = task['description']

# Add file download link at the end
link_text = '\n\n📄 Скачать полный отчёт: https://yougile.com/user-data/1c0089a2-6d3f-45e6-bbdd-c724a212642d/strada_analysis.md\n(если браузер блокирует — нажмите «Подробнее» → «Всё равно перейти»)\n'

new_desc = desc + link_text

# Update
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
