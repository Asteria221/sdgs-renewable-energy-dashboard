from datetime import datetime, timezone
from config import COUNTRIES, REN_ITEMS, NON_ITEMS, FIRST_YEAR
from services import irena, worldbank, taiwan, store

TW_REN = [('hydro', '慣常水力', 'Conventional hydro'), ('solar', '太陽光電', 'Solar PV'), ('wind', '風力', 'Wind'),
          ('bio', '生質能', 'Bioenergy'), ('waste', '廢棄物', 'Waste'), ('geothermal', '地熱', 'Geothermal')]
TW_NON = [('coal', '燃煤', 'Coal'), ('gas', '燃氣', 'Natural gas'), ('oil', '燃油', 'Oil'),
          ('nuclear', '核能', 'Nuclear'), ('pumped', '抽蓄水力', 'Pumped storage')]
NAMES = {c['code']: c['name_zh'] for c in COUNTRIES}
_LAST = {'y': FIRST_YEAR}

def _years():
    from datetime import date
    return list(range(FIRST_YEAR, date.today().year))

def _load_irena():
    data, warns = irena.fetch(_years())
    return data, {'warns': warns}

def _load_wb():
    return worldbank.fetch([c['code'] for c in COUNTRIES if c['code'] != 'TWN'], _years()), {}

def _pop_ttl(y):
    from datetime import date
    return 30 * 86400 if y >= date.today().year - 1 else 10**9

def sources(year, force=False):
    return {
        'irena': store.ensure('irena', _load_irena, force=force),
        'wb': store.ensure('wb', _load_wb, ttl=86400, force=force),
        'twmix': store.ensure('twmix', taiwan.load_mix, force=force),
        'twlive': store.ensure('twlive', taiwan.load_live, ttl=86400, retry_after=3600, force=force),
        'p1': store.ensure(f'twpop_{year}', lambda: taiwan.load_population(year), ttl=_pop_ttl(year), force=force),
        'p0': store.ensure(f'twpop_{year - 1}', lambda: taiwan.load_population(year - 1), ttl=_pop_ttl(year - 1), force=force),
    }

def _items(pairs, group_total, grand_total):
    out = [{'name_zh': zh, 'name_en': en, 'mw': mw, 'residual': False} for zh, en, mw in pairs if mw is not None]
    if group_total is not None:
        diff = group_total - sum(i['mw'] for i in out)
        if abs(diff) > 0.5:
            out.append({'name_zh': '其他／彙總差額', 'name_en': 'Other / aggregation difference', 'mw': diff, 'residual': True})
    for i in out:
        i['pct_group'] = round(i['mw'] / group_total * 100, 1) if group_total else None
        i['pct_total'] = round(i['mw'] / grand_total * 100, 1) if grand_total else None
    return out

def _mix_irena(ir, iso, y):
    g = lambda t: ir.get(f'{iso}|{y}|{t}')
    R, N = g('Total Renewable'), g('Total Non-Renewable')
    if R is None:
        return None
    grand = R + N if N is not None else None
    return {'renewable_mw': R, 'non_mw': N, 'ren_items': _items([(zh, en, g(en)) for en, zh in REN_ITEMS], R, grand),
            'non_items': _items([(zh, en, g(en)) for en, zh in NON_ITEMS], N, grand) if N is not None else []}

def _mix_taiwan(tw, y):
    d = tw.get(str(y))
    if not d or 'renewable' not in d:
        return None
    R = d['renewable']; N = sum(d.get(k, 0) for k, _, _ in TW_NON); grand = R + N
    return {'renewable_mw': R, 'non_mw': N, 'ren_items': _items([(zh, en, d.get(k)) for k, zh, en in TW_REN], R, grand),
            'non_items': _items([(zh, en, d.get(k)) for k, zh, en in TW_NON], N, grand)}

def _lvl(e, ok_text):
    if e['data'] is not None:
        return 'ok', ok_text
    if e['state'] == 'loading':
        return 'loading', '載入中…'
    return 'missing', f"暫時無法取得（{e['msg']}）"

def snapshot(year, force=False):
    s = sources(year, force)
    ir = s['irena']['data'] or {}
    wb = s['wb']['data'] or {}
    tw_live = s['twlive']['data'] is not None
    tw = s['twlive']['data'] or s['twmix']['data'] or {}
    p1, p0 = s['p1']['data'], s['p0']['data']
    prev = year - 1

    status = []
    lv, tx = _lvl(s['irena'], '已取得')
    warns = s['irena']['meta'].get('warns') or []
    if lv == 'ok' and warns:
        lv, tx = 'partial', '部分國家未在 IRENA 表格中找到：' + '、'.join(NAMES.get(w, w) for w in warns)
    status.append({'name': 'IRENA 容量與結構', 'level': lv, 'text': tx})
    lv, tx = _lvl(s['wb'], '已取得')
    if lv == 'ok':
        miss = [c['name_zh'] for c in COUNTRIES if c['code'] != 'TWN' and f"{c['code']}|{year}" not in wb]
        if miss:
            lv, tx = 'partial', f'{year} 年尚無：' + '、'.join(miss)
    status.append({'name': 'World Bank 人口', 'level': lv, 'text': tx})
    status.append({'name': '台灣 能源署 發電裝置容量', 'level': 'ok' if tw_live else ('fallback' if tw else 'loading'),
                   'text': '即時取得' if tw_live else (f'使用 {taiwan.SNAP_DATE} 擷取的官方開放資料快照（能源署未接受雲端連線）' if tw else '載入中…')})
    lv, tx = _lvl(s['p1'], '已取得')
    if lv == 'missing':
        tx = f'{year} 年尚無資料（{s["p1"]["msg"]}）'
    status.append({'name': '台灣 戶政司 人口', 'level': lv, 'text': tx})

    rows = []
    for c in COUNTRIES:
        k = c['code']
        use_tw = k == 'TWN' and tw.get(str(year), {}).get('renewable') is not None
        mix = _mix_taiwan(tw, year) if use_tw else _mix_irena(ir, k, year)
        mix0 = _mix_taiwan(tw, prev) if use_tw else _mix_irena(ir, k, prev)
        cap_src = ('經濟部能源署' + ('' if tw_live else f'（快照 {taiwan.SNAP_DATE}）')) if use_tw else ('IRENA' if mix else '—')
        pop = p1 if k == 'TWN' else wb.get(f'{k}|{year}')
        pop0 = p0 if k == 'TWN' else wb.get(f'{k}|{prev}')
        R = mix['renewable_mw'] if mix else None
        N = mix['non_mw'] if mix else None
        w = R * 1e6 / pop if R and pop else None
        w0 = mix0['renewable_mw'] * 1e6 / pop0 if mix0 and pop0 else None
        tot = R + N if R is not None and N is not None else None
        rows.append({
            'code': k, 'name_zh': c['name_zh'], 'name_en': c['name_en'], 'capacity_mw': R, 'population': pop,
            'w_per_capita': round(w, 1) if w else None, 'yoy_pct': round((w - w0) / w0 * 100, 1) if w and w0 else None,
            'non_mw': N, 'total_mw': tot, 'ren_share': round(R / tot * 100, 1) if tot else None,
            'non_share': round(N / tot * 100, 1) if tot else None,
            'ren_items': mix['ren_items'] if mix else [], 'non_items': mix['non_items'] if mix else [],
            'capacity_source': cap_src, 'population_source': ('內政部戶政司' if k == 'TWN' else 'World Bank') if pop else '—',
        })
    ts = max([e['ts'] for e in s.values()] + [0])
    return {'year': year, 'loading': any(s[x]['state'] == 'loading' and s[x]['data'] is None for x in ('irena', 'wb', 'twmix', 'p1')),
            'generated_at': datetime.fromtimestamp(ts, timezone.utc).isoformat() if ts else None, 'countries': rows, 'status': status}

def select(data, codes):
    rows = [dict(r) for r in data['countries'] if not codes or r['code'] in codes]
    ranked = sorted([r for r in rows if r['w_per_capita']], key=lambda r: -r['w_per_capita'])
    for i, r in enumerate(ranked, 1):
        r['rank'] = i
    for r in rows:
        r.setdefault('rank', None)
    return dict(data, countries=rows, ranked=ranked)
