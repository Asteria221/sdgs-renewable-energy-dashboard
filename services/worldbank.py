import time, threading
import requests
from config import FRESH_SECONDS

_MEMO, _lock = {}, threading.Lock()

def fetch(codes, years):
    key = (tuple(sorted(codes)), min(years), max(years))
    with _lock:
        hit = _MEMO.get(key)
        if hit and hit[0] > time.time():
            return hit[1]
    url = f"https://api.worldbank.org/v2/country/{';'.join(sorted(codes))}/indicator/SP.POP.TOTL"
    r = requests.get(url, params={'format': 'json', 'per_page': 2000, 'date': f'{min(years)}:{max(years)}'}, timeout=25)
    r.raise_for_status()
    js = r.json()
    if not (isinstance(js, list) and len(js) > 1 and js[1]):
        raise RuntimeError(f'World Bank 回傳異常：{str(js)[:100]}')
    out = {(row['countryiso3code'], int(row['date'])): float(row['value']) for row in js[1] if row.get('value') is not None}
    with _lock:
        _MEMO[key] = (time.time() + FRESH_SECONDS, out)
    return out
