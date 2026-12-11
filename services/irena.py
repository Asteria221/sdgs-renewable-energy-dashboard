"""IRENA PxWeb API：各技術裝置容量 (MW)。代碼由表格 metadata 動態解析。"""
import re, time, threading
import requests
from config import COUNTRIES, FRESH_SECONDS

BASE = 'https://pxweb.irena.org/api/v1/en/IRENASTAT/Power%20Capacity%20and%20Generation/'
HDR = {'User-Agent': 'SDG7b1-Dashboard/1.0'}
_META, _MEMO = {}, {}
_lock = threading.Lock()

def _norm(s):
    t = re.sub(r'\bthe\b', '', str(s).lower())
    return re.sub(r'\s+', ' ', t).replace('( ', '(').replace(' )', ')').replace('()', '').strip()

def _table():
    with _lock:
        hit = _META.get('t')
        if hit and hit[0] > time.time():
            return hit[1], hit[2]
    r = requests.get(BASE, headers=HDR, timeout=20)
    r.raise_for_status()
    ids = sorted(i['id'] for i in r.json() if str(i.get('id', '')).startswith('Country_ELECSTAT'))
    if not ids:
        raise RuntimeError('找不到 Country_ELECSTAT 資料表')
    url = BASE + ids[-1]
    m = requests.get(url, headers=HDR, timeout=20)
    m.raise_for_status()
    variables = m.json()['variables']
    with _lock:
        _META['t'] = (time.time() + 86400, url, variables)
    return url, variables

def _pick_one(var, test):
    return [v for v, t in zip(var['values'], var['valueTexts']) if test(t.lower())][:1]

def fetch(years):
    key = tuple(sorted(years))
    with _lock:
        hit = _MEMO.get(key)
        if hit and hit[0] > time.time():
            return hit[1]
    url, variables = _table()
    query, cmap, ymap, tmap, warns = [], {}, {}, {}, []
    for var in variables:
        text = (var['text'] + ' ' + var['code']).lower()
        if 'country' in text:
            sel = []
            for c in COUNTRIES:
                names = [_norm(a) for a in c['aliases']]
                m = [v for v, t in zip(var['values'], var['valueTexts']) if v.upper() == c['code'] or _norm(t) in names]
                if m:
                    sel.append(m[0]); cmap[m[0]] = c['code']
                else:
                    warns.append(c['code'])
        elif 'year' in text:
            sel = []
            for v, t in zip(var['values'], var['valueTexts']):
                if t.strip().isdigit() and int(t) in years:
                    sel.append(v); ymap[v] = int(t)
        elif 'technolog' in text:
            sel = list(var['values'])
            tmap.update(dict(zip(var['values'], var['valueTexts'])))
        elif 'data type' in text:
            sel = _pick_one(var, lambda t: 'installed' in t and 'capacity' in t)
        else:
            sel = _pick_one(var, lambda t: t.startswith(('all', 'total'))) or list(var['values'])
        if not sel:
            raise RuntimeError(f"欄位 {var['text']} 無法對應所需選項")
        query.append({'code': var['code'], 'selection': {'filter': 'item', 'values': sel}})
    r = requests.post(url, json={'query': query, 'response': {'format': 'json-stat2'}}, headers=HDR, timeout=40)
    r.raise_for_status()
    res = (parse(r.json(), cmap, ymap, tmap), warns)
    with _lock:
        _MEMO[key] = (time.time() + FRESH_SECONDS, res)
    return res

def _codes(cat):
    idx = cat.get('index', [])
    if isinstance(idx, dict):
        return [k for k, _ in sorted(idx.items(), key=lambda kv: kv[1])]
    return list(idx)

def parse(js, cmap, ymap, tmap):
    if 'dataset' in js:
        js = js['dataset']
    ids, sizes, vals = js['id'], js['size'], js.get('value', js.get('values', []))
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
        keys = [cats[n][c] for n, c in enumerate(coords)]
        iso = next((cmap[k] for k in keys if k in cmap), None)
        yr = next((ymap[k] for k in keys if k in ymap), None)
        tech = next((tmap[k] for k in keys if k in tmap), None)
        if iso and yr and tech:
            out[(iso, yr, tech)] = out.get((iso, yr, tech), 0) + float(v)
    return out
