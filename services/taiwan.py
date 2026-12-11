"""台灣政府資料：人口（內政部戶政司）與發電裝置容量（經濟部能源署「發電裝置容量年資料」set_id=69）。"""
import os, re, csv, io, threading
import requests

BROWSER = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36',
    'Accept': 'text/csv,application/json,text/plain,*/*;q=0.8', 'Accept-Language': 'zh-TW,zh;q=0.9,en;q=0.5',
}
MIX_URL = 'https://www.moeaea.gov.tw/ECW/populace/opendata/wHandOpenData_File.ashx?set_id=69'
SNAP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'moeaea_set69_national.csv')
SNAP_DATE = '2026-12-10'
COLS = {  # 鍵 → 表頭開頭（全國）
    'total': '總發電裝置容量_全國', 'pumped': '抽蓄水力_全國', 'coal': '火力_燃煤_全國', 'oil': '火力_燃油_全國',
    'gas': '火力_燃氣_全國', 'nuclear': '核能_全國', 'renewable': '再生能源_全國', 'hydro': '再生能源_慣常水力_全國',
    'geothermal': '再生能源_地熱_全國', 'solar': '再生能源_太陽光電_全國', 'wind': '再生能源_風力_全國',
    'bio': '再生能源_生質能_全國', 'waste': '再生能源_廢棄物_全國',
}

def _unit(t):
    t = str(t).replace(' ', '').lower()
    if 'gw' in t: return 1000.0
    if 'mw' in t or '千瓩' in t: return 1.0
    if 'kw' in t or '瓩' in t or '千瓦' in t: return 0.001
    return None

def _records(text):
    """以「行首為年份」判斷新資料列；其餘斷行視為上一筆的延續（修復被換行切斷的欄位）。"""
    recs, head, cur = [], '', None
    for line in text.replace('\r', '').split('\n'):
        line = line.strip()
        if not line:
            continue
        if re.match(r'^(19|20)\d\d,', line):
            if cur is not None: recs.append(cur)
            cur = line
        elif cur is None:
            head += line
        else:
            cur += line
    if cur is not None: recs.append(cur)
    return head, recs

def parse_mix(text):
    """回傳 {西元年: {鍵: MW}}。單位以「單位」欄為準；認不出就略過該列。"""
    head, recs = _records(text)
    header = [h.strip() for h in next(csv.reader(io.StringIO(head)))] if head else []
    idx = {k: next((i for i, h in enumerate(header) if h.startswith(b)), None) for k, b in COLS.items()}
    ui = next((i for i, h in enumerate(header) if '單位' in h), None)
    out = {}
    for rec in recs:
        row = next(csv.reader(io.StringIO(rec)))
        f = _unit(row[ui]) if ui is not None and len(row) > ui else None
        if not f:
            continue
        d = {}
        for k, i in idx.items():
            if i is not None and i < len(row):
                try: d[k] = float(row[i]) * f
                except ValueError: pass
        if 'renewable' in d:
            out[int(row[0])] = d
    return out

def fetch_mix():
    """回傳 (資料, 是否即時)。能源署拒絕雲端連線時改讀官方開放資料快照。"""
    for ref in (None, 'https://www.moeaea.gov.tw/ECW/populace/opendata/Opendata.aspx'):
        h = dict(BROWSER)
        if ref: h['Referer'] = ref
        try:
            r = requests.get(MIX_URL, headers=h, timeout=30)
            r.raise_for_status()
            out = parse_mix(r.content.decode('utf-8-sig', errors='replace'))
            if out:
                return out, True
        except Exception:
            pass
    with open(SNAP, encoding='utf-8-sig') as f:
        return parse_mix(f.read()), False

# ---------- 人口（戶政司；歷史年份不會變動，成功後永久記憶） ----------
POP_URL = 'https://www.ris.gov.tw/rs-opendata/api/v1/datastore/{ds}/{yyymm}'
_POP = {}
_lock = threading.Lock()

def _total_key(row):
    for k in ('people_total', 'total'):
        if k in row: return k
    for k in row:
        kl = k.lower()
        if ('total' in kl or '總' in k) and not re.search(r'(_m|_f|_male|_female|男|女)$', kl):
            return k
    return None

def _num(x):
    try: return int(float(str(x).replace(',', '').strip()))
    except ValueError: return None

def _pop_from(ds, yyymm):
    total, page, pages, key = 0, 1, 1, None
    while page <= pages:
        r = requests.get(POP_URL.format(ds=ds, yyymm=yyymm), params={'page': page}, headers=BROWSER, timeout=45)
        r.raise_for_status()
        js = r.json()
        rows = js.get('responseData') or []
        if page == 1:
            pages = int(js.get('totalPage') or 1)
            if not rows:
                raise RuntimeError(f"{ds} {yyymm}：{js.get('responseMessage') or '無資料'}")
            key = _total_key(rows[0])
            if key is None:
                raise RuntimeError(f'{ds} 找不到人口總計欄位')
        total += sum(v for v in (_num(x.get(key)) for x in rows) if v)
        page += 1
    return total

def fetch_population(year):
    with _lock:
        if year in _POP:
            return _POP[year]
    yyymm, errs = f'{year - 1911}12', []
    for ds in ('ODRP003', 'ODRP013'):
        try:
            t = _pop_from(ds, yyymm)
            if t > 0:
                with _lock: _POP[year] = float(t)
                return float(t)
        except Exception as e:
            errs.append(str(e))
    raise RuntimeError('；'.join(errs))
