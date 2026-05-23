import json, urllib.request, os

api_key = os.environ.get('YOUGILE_API_KEY', '')
if not api_key:
    env = open(os.path.join(os.path.dirname(__file__), '..', '.env')).read()
    api_key = [l for l in env.split('\n') if 'YOUGILE_API_KEY=' in l][0].split('=')[1].strip()

# Upload file
filepath = os.path.join(os.path.dirname(__file__), 'strada_analysis.md')
with open(filepath, 'rb') as f:
    file_content = f.read()

boundary = '----WebKitFormBoundary' + 'abc123def456xyz789'
data = b''
data += b'--' + boundary.encode() + b'\r\n'
data += b'Content-Disposition: form-data; name="file"; filename="strada_analysis.md"\r\n'
data += b'Content-Type: text/markdown\r\n\r\n'
data += file_content + b'\r\n'
data += b'--' + boundary.encode() + b'--\r\n'

req = urllib.request.Request(
    'https://yougile.com/api-v2/upload-file',
    data=data,
    headers={
        'Authorization': f'Bearer {api_key}',
        'Content-Type': f'multipart/form-data; boundary={boundary}'
    },
    method='POST'
)
with urllib.request.urlopen(req) as resp:
    upload_result = json.loads(resp.read())
    print(json.dumps(upload_result, indent=2, ensure_ascii=False))
