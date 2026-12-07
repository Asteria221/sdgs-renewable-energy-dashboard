"""台灣政府資料：人口（內政部戶政司 ODRP003）與再生能源容量（能源署 data.gov.tw 163718）。"""
import csv, io, re
import requests
from config import CACHE_TTL_SECONDS
from services import cache

POP_URL = 'https://www.ris.gov.tw/rs-opendata/api/v1/datastore/ODRP003/{yyymm}'
CAP_META = 'https://data.gov.tw/api/v2/rest/dataset/163718'

def fetch_population(year):
    """當年 12 月底全國設籍人口（各村里 people_total 加總）。yyymm 為民國年＋月。"""
    key = f'twpop:{year}'
    got = cache.get(key)
    if got is not None:
        return got
    yyymm = f'{year - 1911}12'
    total, page = 0, 1
    while True:
        r = requests.get(POP_URL.format(yyymm=yyymm), params={'page': page}, timeout=60)
        r.raise_for_status()
        js = r.json()
        rows = js.get('responseData') or []
        total += sum(int(str(x['people_total']).replace(',', '')) for x in rows if x.get('people_total') not in (None, ''))
        pages = int(js.get('totalPage') or 1)
        if page >= pages:
            break
        page += 1
    if total <= 0:
        raise RuntimeError(f'戶政司 {yyymm} 無資料')
    cache.put(key, float(total), CACHE_TTL_SECONDS)
    return float(total)

def _unit(text):
    t = str(text).replace(' ', '').lower()
    if 'gw' in t: return 1000.0
    if 'mw' in t or '千瓩' in t: return 1.0
    if 'kw' in t or '瓩' in t or '千瓦' in t: return 0.001
    return None

def _year(text):
    m = re.search(r'\d{2,4}', str(text))
    if not m: return None
    y = int(m.group())
    return y + 1911 if y < 200 else y

def parse_capacity_csv(text, meta_text=''):
    """回傳 {西元年: MW}。單位無法辨識則回傳空（不猜測）。支援「每列一年」與「每欄一年」兩種版面。"""
    rows = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    if len(rows) < 2:
        return {}
    head = [h.strip() for h in rows[0]]
    out = {}
    yi = next((i for i, h in enumerate(head) if h.lower() == 'year' or '年' in h), None)
    ti = next((i for i, h in enumerate(head) if re.search(r'合計|總計|total', h, re.I)), None)
    if yi is not None and ti is not None:
        f = _unit(head[ti]) or _unit(meta_text)
        if f is None:
            return {}
        for r in rows[1:]:
            if len(r) > max(yi, ti):
                y = _year(r[yi])
                try: out[y] = float(r[ti].replace(',', '')) * f
                except ValueError: pass
        out.pop(None, None)
        return out
    year_cols = {i: _year(h) for i, h in enumerate(head) if re.fullmatch(r'\D*\d{2,4}\D*', h) and _year(h)}
    for r in rows[1:]:
        if r and re.search(r'合計|總計|total', r[0], re.I):
            f = _unit(r[0]) or _unit(meta_text)
            if f is None:
                return {}
            for i, y in year_cols.items():
                try: out[y] = float(r[i].replace(',', '')) * f
                except (ValueError, IndexError): pass
            break
    return out

def fetch_capacity():
    got = cache.get('twcap')
    if got is not None:
        return got
    r = requests.get(CAP_META, timeout=30)
    r.raise_for_status()
    res = r.json().get('result', {})
    meta_text = ' '.join(str(res.get(k, '')) for k in ('description', 'title', 'notes'))
    out = {}
    for d in res.get('distribution', []):
        url = d.get('resourceDownloadUrl')
        if not url or 'CSV' not in str(d.get('resourceFormat', '')).upper():
            continue
        x = requests.get(url, timeout=60)
        x.raise_for_status()
        out = parse_capacity_csv(x.content.decode('utf-8-sig', errors='replace'),
                                 meta_text + ' ' + str(d.get('resourceDescription', '')))
        if out:
            break
    if out:
        cache.put('twcap', out, CACHE_TTL_SECONDS)
    return out
