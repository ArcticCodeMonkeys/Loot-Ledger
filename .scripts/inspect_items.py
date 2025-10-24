import json
import sys
from collections import defaultdict

p = 'items.json'
try:
    with open(p, 'r', encoding='utf-8') as f:
        data = json.load(f)
except Exception as e:
    print(json.dumps({'error': str(e)}))
    sys.exit(1)

items = data.get('item', []) if isinstance(data, dict) else []

def jsontype(v):
    if v is None:
        return 'null'
    if isinstance(v, bool):
        return 'boolean'
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return 'number'
    if isinstance(v, str):
        return 'string'
    if isinstance(v, list):
        return 'array'
    if isinstance(v, dict):
        return 'object'
    return 'unknown'

key_types = defaultdict(set)
nested_samples = {}

for it in items:
    if not isinstance(it, dict):
        continue
    for k, v in it.items():
        t = jsontype(v)
        key_types[k].add(t)
        # capture a small sample for objects/arrays
        if t == 'object':
            if k not in nested_samples:
                nested_samples[k] = v
        if t == 'array':
            if k not in nested_samples:
                nested_samples[k] = v[:3]

# convert sets to sorted lists
out = {'keys': {}, 'nested_samples': nested_samples}
for k, s in key_types.items():
    out['keys'][k] = sorted(list(s))

print(json.dumps(out, indent=2, ensure_ascii=False))
