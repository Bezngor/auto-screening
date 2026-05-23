import json

with open('data/merged/all_companies_scored.json') as f:
    data = json.load(f)

phones_index = {}
emails_index = {}
addresses_index = {}
directors_index = {}
sites_index = {}

for c in data:
    name = c.get('name', '?')
    inn = c.get('inn', '?')
    
    for phone in c.get('phones', []):
        norm = phone.strip().replace(' ', '').replace('-', '').replace('(', '').replace(')', '')
        if norm:
            phones_index.setdefault(norm, []).append((inn, name))
    
    for email in c.get('emails', []):
        norm = email.strip().lower()
        if norm:
            emails_index.setdefault(norm, []).append((inn, name))
    
    addr = c.get('address', '')
    if addr and len(addr) > 10:
        norm = addr.strip().rstrip('.')
        addresses_index.setdefault(norm, []).append((inn, name))
    
    director = c.get('director', '')
    if director and director != '?':
        directors_index.setdefault(director, []).append((inn, name))
    
    site = c.get('site', '')
    if site:
        sites_index.setdefault(site.strip().rstrip('/'), []).append((inn, name))

links = {}
for c in data:
    inn = c.get('inn', '')
    name = c.get('name', '?')
    if not inn:
        continue
    
    linked = {}
    
    for phone in c.get('phones', []):
        norm = phone.strip().replace(' ', '').replace('-', '').replace('(', '').replace(')', '')
        matches = phones_index.get(norm, [])
        for matched_inn, matched_name in matches:
            if matched_inn != inn:
                linked.setdefault(matched_inn, {'types': [], 'name': matched_name})
                if 'phone' not in linked[matched_inn]['types']:
                    linked[matched_inn]['types'].append('phone')
    
    for email in c.get('emails', []):
        norm = email.strip().lower()
        matches = emails_index.get(norm, [])
        for matched_inn, matched_name in matches:
            if matched_inn != inn:
                linked.setdefault(matched_inn, {'types': [], 'name': matched_name})
                if 'email' not in linked[matched_inn]['types']:
                    linked[matched_inn]['types'].append('email')
    
    addr = c.get('address', '')
    if addr and len(addr) > 10:
        norm = addr.strip().rstrip('.')
        matches = addresses_index.get(norm, [])
        for matched_inn, matched_name in matches:
            if matched_inn != inn:
                linked.setdefault(matched_inn, {'types': [], 'name': matched_name})
                if 'address' not in linked[matched_inn]['types']:
                    linked[matched_inn]['types'].append('address')
    
    director = c.get('director', '')
    if director and director != '?':
        matches = directors_index.get(director, [])
        for matched_inn, matched_name in matches:
            if matched_inn != inn:
                linked.setdefault(matched_inn, {'types': [], 'name': matched_name})
                if 'director' not in linked[matched_inn]['types']:
                    linked[matched_inn]['types'].append('director')
    
    site = c.get('site', '')
    if site:
        norm = site.strip().rstrip('/')
        matches = sites_index.get(norm, [])
        for matched_inn, matched_name in matches:
            if matched_inn != inn:
                linked.setdefault(matched_inn, {'types': [], 'name': matched_name})
                if 'site' not in linked[matched_inn]['types']:
                    linked[matched_inn]['types'].append('site')
    
    if linked:
        links[inn] = {
            'company_name': name,
            'links': linked
        }

print(f'Total companies: {len(data)}')
print(f'Companies with links: {len(links)}')
print()

# Show links for Strada
strada_inn = '4312136043'
if strada_inn in links:
    print('=== Связи ООО "Страда" (ИНН ' + strada_inn + ') ===')
    entry = links[strada_inn]
    for linked_inn, link_info in entry['links'].items():
        print('  ' + link_info['name'] + ' (ИНН ' + linked_inn + ')')
        print('    Типы связей: ' + ', '.join(link_info['types']))
    print()

# Summary
for inn, entry in sorted(links.items(), key=lambda x: len(x[1]['links']), reverse=True):
    name = entry['company_name']
    count = len(entry['links'])
    print(name + ' (ИНН ' + inn + '): ' + str(count) + ' связей')
    for linked_inn, info in entry['links'].items():
        types_str = ', '.join(info['types'])
        print('  -> ' + info['name'] + ' [' + types_str + ']')
    print()

# Save to file
with open('data/links/company_links.json', 'w') as f:
    json.dump(links, f, ensure_ascii=False, indent=2)
print('Сохранено в data/links/company_links.json')
