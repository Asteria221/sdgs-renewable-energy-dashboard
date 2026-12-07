"""台灣政府資料：人口（內政部戶政司開放 API）與再生能源容量（經濟部能源署開放資料 set_id=246）。"""
import csv, io, re
import requests
from config import CACHE_TTL_SECONDS
from services import cache

BROWSER = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36',
    'Accept': 'text/csv,application/json,text/plain,*/*;q=0.8',
    'Accept-Language': 'zh-TW,zh;q=0.9,en;q=0.5',
}
CAP_URL = 'https://www.moeaea.gov.tw/ECW/populace/opendata/wHandOpenData_File.ashx?set_id=246'
CAP_META = 'https://data.gov.tw/api/v2/rest/dataset/163718'
POP_ENDPOINTS = ['ODRP003', 'ODRP013']
POP_URL = 'https://www.ris.gov.tw/rs-opendata/api/v1/datastore/{ds}/{yyymm}'

# ---------- 人口 ----------
def _total_key(row):
    for k in ('people_total', 'total'):
        if k in row:
            return k
    for k in row:
        kl = k.lower()
        if ('total' in kl or '總' in k) and not re.search(r'(_m|_f|_male|_female|男|女)$', kl):
            return k
    return None

def _num(x):
    try:
        return int(float(str(x).replace(',', '').strip()))
    except ValueError:
        return None

def _pop_from(ds, yyymm):
    total, page, pages, key = 0, 1, 1, None
    while page <= pages:
        r = requests.get(POP_URL.format(ds=ds, yyymm=yyymm), params={'page': page}, headers=BROWSER, timeout=60)
        r.raise_for_status()
        js = r.json()
        rows = js.get('responseData') or []
        if page == 1:
            pages = int(js.get('totalPage') or 1)
            if not rows:
                raise RuntimeError(f'{ds} {yyymm} 無資料列（回傳欄位：{list(js)[:6]}）')
            key = _total_key(rows[0])
            if key is None:
                raise RuntimeError(f'{ds} 找不到人口總計欄位（欄位：{list(rows[0])[:8]}）')
        total += sum(v for v in (_num(x.get(key)) for x in rows) if v)
        page += 1
    return total

def fetch_population(year):
    """當年 12 月底全國人口（各村里加總）。yyymm 為民國年＋月。"""
    k = f'twpop:{year}'
    got = cache.get(k)
    if got is not None:
        return got
    yyymm, errs = f'{year - 1911}12', []
    for ds in POP_ENDPOINTS:
        try:
            total = _pop_from(ds, yyymm)
            if total > 0:
                cache.put(k, float(total), CACHE_TTL_SECONDS)
                return float(total)
        except Exception as e:
            errs.append(str(e))
    raise RuntimeError('；'.join(errs))

# ---------- 容量 ----------
def _unit(text):
    t = str(text).replace(' ', '').lower()
    if 'gw' in t: return 1000.0
    if 'mw' in t or '千瓩' in t or '百萬瓦' in t: return 1.0
    if 'kw' in t or '瓩' in t or '千瓦' in t: return 0.001
    return None

def _year(text):
    m = re.search(r'\d{2,4}', str(text))
    if not m: return None
    y = int(m.group())
    return y + 1911 if y < 200 else y

def _rows(text):
    """能源署 CSV 的表頭會被換行切斷；把第一筆資料列之前的行接成一行表頭。"""
    lines = [l.strip() for l in text.replace('\r', '').split('\n')]
    first = next((i for i, l in enumerate(lines) if re.match(r'^\d{2,4},', l)), None)
    if first is None:
        return []
    head = ''.join(l for l in lines[:first] if l)
    body = [l for l in lines[first:] if l]
    return list(csv.reader(io.StringIO('\n'.join([head] + body))))

def parse_capacity_csv(text):
    """回傳 {西元年: MW}。單位以「單位」欄為準（千瓩 = MW）；認不出單位就不採用。"""
    rows = _rows(text)
    if len(rows) < 2:
        return {}
    head = [h.strip() for h in rows[0]]
    yi = next((i for i, h in enumerate(head) if '年' in h or h.lower() == 'year'), None)
    ti = next((i for i, h in enumerate(head) if '合計' in h or '總計' in h), None)
    ui = next((i for i, h in enumerate(head) if '單位' in h), None)
    if yi is None or ti is None:
        return {}
    out = {}
    for r in rows[1:]:
        if len(r) <= max(yi, ti):
            continue
        f = _unit(r[ui]) if ui is not None and len(r) > ui else None
        f = f or _unit(head[ti])
        y = _year(r[yi])
        try:
            v = float(r[ti].replace(',', ''))
        except ValueError:
            continue
        if f and y:
            out[y] = v * f
    return out

def _download_cap():
    errs = []
    urls = [CAP_URL]
    try:
        m = requests.get(CAP_META, headers=BROWSER, timeout=30)
        m.raise_for_status()
        for d in m.json().get('result', {}).get('distribution', []):
            u = d.get('resourceDownloadUrl')
            if u and 'CSV' in str(d.get('resourceFormat', '')).upper() and u not in urls:
                urls.append(u)
    except Exception as e:
        errs.append(f'data.gov.tw：{e}')
    for u in urls:
        for ref in (None, 'https://www.moeaea.gov.tw/ECW/populace/opendata/Opendata.aspx'):
            h = dict(BROWSER)
            if ref:
                h['Referer'] = ref
            try:
                r = requests.get(u, headers=h, timeout=60)
                r.raise_for_status()
                out = parse_capacity_csv(r.content.decode('utf-8-sig', errors='replace'))
                if out:
                    return out
                errs.append(f'{u} 內容無法解析')
            except Exception as e:
                errs.append(str(e))
    raise RuntimeError('；'.join(errs))

def fetch_capacity():
    got = cache.get('twcap')
    if got is not None:
        return got
    out = _download_cap()
    cache.put('twcap', out, CACHE_TTL_SECONDS)
    return out
