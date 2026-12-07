"""IRENA PxWeb API：容量 (MW)。代碼由表格 metadata 動態解析，不寫死。"""
import re
import requests
from config import COUNTRIES, CACHE_TTL_SECONDS
from services import cache

BASE = 'https://pxweb.irena.org/api/v1/en/IRENASTAT/Power%20Capacity%20and%20Generation/'
HDR = {'User-Agent': 'SDG7b1-Dashboard/1.0'}

def _norm(s):
    t = re.sub(r'\bthe\b', '', str(s).lower())
    return re.sub(r'\s+', ' ', t).replace('( ', '(').replace(' )', ')').replace('()', '').strip()

def _table_url():
    r = requests.get(BASE, headers=HDR, timeout=30)
    r.raise_for_status()
    ids = sorted(i['id'] for i in r.json() if str(i.get('id', '')).startswith('Country_ELECSTAT'))
    if not ids:
        raise RuntimeError('IRENA 找不到 Country_ELECSTAT 資料表')
    return BASE + ids[-1]

def _pick(var, test, fallback_total=True):
    pairs = list(zip(var['values'], var['valueTexts']))
    hit = [v for v, t in pairs if test(t.lower())]
    if hit:
        return hit
    if fallback_total:
        hit = [v for v, t in pairs if re.fullmatch(r'(total|all)[^a-z]*.*', t.lower())]
    return hit

def fetch_capacity(years):
    key = 'irena:' + ','.join(map(str, sorted(years)))
    got = cache.get(key)
    if got is not None:
        return got
    url = _table_url()
    meta = requests.get(url, headers=HDR, timeout=30)
    meta.raise_for_status()
    variables = meta.json()['variables']
    query, country_map, year_map, warnings = [], {}, {}, []
    for var in variables:
        code, text = var['code'], (var['text'] + ' ' + var['code']).lower()
        if 'country' in text:
            vals = []
            for c in COUNTRIES:
                names = [_norm(a) for a in c['aliases']]
                m = [v for v, t in zip(var['values'], var['valueTexts']) if _norm(t) in names or v.upper() == c['code']]
                if m:
                    vals.append(m[0]); country_map[m[0]] = c['code']
                else:
                    warnings.append(f"IRENA 找不到 {c['name_zh']}")
            sel = vals
        elif 'year' in text:
            sel = []
            for v, t in zip(var['values'], var['valueTexts']):
                if t.strip().isdigit() and int(t) in years:
                    sel.append(v); year_map[v] = int(t)
        elif 'technolog' in text:
            sel = _pick(var, lambda t: 'total renewable' in t, False)[:1]
        elif 'data type' in text:
            sel = _pick(var, lambda t: 'installed' in t and 'capacity' in t, False)[:1]
        else:
            sel = _pick(var, lambda t: False) or var['values']
        if not sel:
            raise RuntimeError(f"IRENA 欄位 {var['text']} 無法對應所需選項")
        query.append({'code': code, 'selection': {'filter': 'item', 'values': sel}})
    r = requests.post(url, json={'query': query, 'response': {'format': 'json-stat2'}}, headers=HDR, timeout=60)
    r.raise_for_status()
    result = (parse_jsonstat(r.json(), country_map, year_map), warnings)
    cache.put(key, result, CACHE_TTL_SECONDS)
    return result

def _codes(cat):
    idx = cat.get('index', [])
    if isinstance(idx, dict):
        return [k for k, _ in sorted(idx.items(), key=lambda kv: kv[1])]
    return list(idx)

def parse_jsonstat(js, country_map, year_map):
    if 'dataset' in js:
        js = js['dataset']
    ids, sizes, vals = js['id'], js['size'], js['value'] if 'value' in js else js.get('values', [])
    cats = [_codes(js['dimension'][i]['category']) for i in ids]
    if isinstance(vals, dict):
        vals = [vals.get(str(i)) for i in range(max(map(int, vals)) + 1)] if vals else []
    out = {}
    for flat, v in enumerate(vals):
        if v is None:
            continue
        rem, coords = flat, []
        for s in reversed(sizes):
            coords.append(rem % s); rem //= s
        coords.reverse()
        keys = {d: cats[n][c] for n, (d, c) in enumerate(zip(ids, coords))}
        iso = next((country_map[k] for k in keys.values() if k in country_map), None)
        yr = next((year_map[k] for k in keys.values() if k in year_map), None)
        if iso and yr:
            out[(iso, yr)] = out.get((iso, yr), 0) + float(v)
    return out
