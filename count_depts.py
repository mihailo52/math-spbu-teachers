import json
with open('publications.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
depts = {}
for t in data:
    d = t.get('department','')
    depts[d] = depts.get(d, 0) + 1
print(f'Total: {len(data)}, Depts: {len(depts)}')
for d in sorted(depts):
    print(f'{depts[d]:3d} | {d}')
