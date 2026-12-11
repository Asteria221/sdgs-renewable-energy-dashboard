import requests

def fetch(codes, years):
    url = f"https://api.worldbank.org/v2/country/{';'.join(sorted(codes))}/indicator/SP.POP.TOTL"
    r = requests.get(url, params={'format': 'json', 'per_page': 2000, 'date': f'{min(years)}:{max(years)}'}, timeout=(5, 25))
    r.raise_for_status()
    js = r.json()
    if not (isinstance(js, list) and len(js) > 1 and js[1]):
        raise RuntimeError(f'World Bank 回傳異常：{str(js)[:100]}')
    return {f"{row['countryiso3code']}|{row['date']}": float(row['value']) for row in js[1] if row.get('value') is not None}
