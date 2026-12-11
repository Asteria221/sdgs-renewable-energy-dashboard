import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FTimeout
from datetime import datetime, timezone
from config import COUNTRIES, REN_ITEMS, NON_ITEMS, TYPES, BUILD_BUDGET
from services import irena, worldbank, taiwan

TW_REN = [('hydro', '慣常水力', 'Conventional hydro'), ('solar', '太陽光電', 'Solar PV'), ('wind', '風力', 'Wind'),
          ('bio', '生質能', 'Bioenergy'), ('waste', '廢棄物', 'Waste'), ('geothermal', '地熱', 'Geothermal')]
TW_NON = [('coal', '燃煤', 'Coal'), ('gas', '燃氣', 'Natural gas'), ('oil', '燃油', 'Oil'),
          ('nuclear', '核能', 'Nuclear'), ('pumped', '抽蓄水力', 'Pumped storage')]

def _safe(fn, *a):
    try:
        return fn(*a), None
    except Exception as e:
        return None, str(e)[:160]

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

def _types(getter, pop):
    out = []
    for key, zh, en, irena_names, tw_key in TYPES:
        vals = [getter(n) for n in irena_names]
        vals = [v for v in vals if v is not None]
        if vals:
            mw = sum(vals)
            out.append({'key': key, 'name_zh': zh, 'name_en': en, 'mw': mw, 'w': round(mw * 1e6 / pop, 1) if pop else None})
    return out

def _mix_irena(ir, iso, y, pop):
    g = lambda t: ir.get((iso, y, t))
    R, N = g('Total Renewable'), g('Total Non-Renewable')
    if R is None:
        return None
    grand = R + N if N is not None else None
    return {'renewable_mw': R, 'non_mw': N,
            'ren_items': _items([(zh, en, g(en)) for en, zh in REN_ITEMS], R, grand),
            'non_items': _items([(zh, en, g(en)) for en, zh in NON_ITEMS], N, grand) if N is not None else [],
            'types': _types(g, pop)}

def _mix_taiwan(tw, y, pop):
    d = tw.get(y)
    if not d or 'renewable' not in d:
        return None
    R = d['renewable']
    N = sum(d.get(k, 0) for k, _, _ in TW_NON)
    grand = R + N
    tw_key = {t[4]: t[0] for t in TYPES if t[4]}
    types = []
    for key, zh, en, _, k2 in TYPES:
        if k2 and d.get(k2) is not None:
            types.append({'key': key, 'name_zh': zh, 'name_en': en, 'mw': d[k2], 'w': round(d[k2] * 1e6 / pop, 1) if pop else None})
    return {'renewable_mw': R, 'non_mw': N,
            'ren_items': _items([(zh, en, d.get(k)) for k, zh, en in TW_REN], R, grand),
            'non_items': _items([(zh, en, d.get(k)) for k, zh, en in TW_NON], N, grand), 'types': types}

def build(year):
    prev = year - 1
    ex = ThreadPoolExecutor(max_workers=8)
    fs = {
        'ir': ex.submit(_safe, irena.fetch, [prev, year]),
        'wb': ex.submit(_safe, worldbank.fetch, [c['code'] for c in COUNTRIES if c['code'] != 'TWN'], [prev, year]),
        'tm': ex.submit(_safe, taiwan.fetch_mix),
        'p1': ex.submit(_safe, taiwan.fetch_population, year),
        'p0': ex.submit(_safe, taiwan.fetch_population, prev),
    }
    deadline = time.time() + BUILD_BUDGET
    def res(k):
        try:
            return fs[k].result(timeout=max(0.2, deadline - time.time()))
        except FTimeout:
            return None, '來源回應較慢，稍後重新整理即可'
    (ir_res, ir_err), (wb, wb_err), (tm_res, tm_err), (p1, p1_err), (p0, _) = res('ir'), res('wb'), res('tm'), res('p1'), res('p0')
    ex.shutdown(wait=False)
    ir = ir_res[0] if ir_res else {}
    tw, tw_live = tm_res if tm_res else ({}, False)
    wb = wb or {}

    status = [{'name': 'IRENA 容量與結構', 'level': 'ok' if ir else 'missing', 'text': '已取得' if ir else f'暫時無法取得（{ir_err}）'}]
    if ir_res and ir_res[1]:
        status[-1].update(level='partial', text='部分國家未在 IRENA 表格中找到：' + '、'.join(next(c['name_zh'] for c in COUNTRIES if c['code'] == x) for x in ir_res[1]))
    miss = sorted({c['name_zh'] for c in COUNTRIES if c['code'] != 'TWN' and (c['code'], year) not in wb})
    status.append({'name': 'World Bank 人口', 'level': 'ok' if wb and not miss else ('partial' if wb else 'missing'),
                   'text': '已取得' if wb and not miss else (f'{year} 年尚無：' + '、'.join(miss) if wb else f'暫時無法取得（{wb_err}）')})
    status.append({'name': '台灣 能源署 發電裝置容量', 'level': 'ok' if tw_live else 'fallback',
                   'text': '即時取得' if tw_live else f'使用 {taiwan.SNAP_DATE} 擷取的官方開放資料快照（到 {max(tw) if tw else "—"} 年）'})
    status.append({'name': '台灣 戶政司 人口', 'level': 'ok' if p1 else 'missing',
                   'text': '已取得' if p1 else f'{year} 年暫無（{p1_err}）'})

    rows = []
    for c in COUNTRIES:
        k = c['code']
        use_tw = k == 'TWN' and tw.get(year, {}).get('renewable') is not None
        pop = p1 if k == 'TWN' else wb.get((k, year))
        pop0 = p0 if k == 'TWN' else wb.get((k, prev))
        mix = _mix_taiwan(tw, year, pop) if use_tw else _mix_irena(ir, k, year, pop)
        mix0 = _mix_taiwan(tw, prev, pop0) if use_tw else _mix_irena(ir, k, prev, pop0)
        cap_src = ('經濟部能源署' + ('' if tw_live else f'（快照 {taiwan.SNAP_DATE}）')) if use_tw else ('IRENA' if mix else '—')
        pop_src = '內政部戶政司' if k == 'TWN' and pop else ('World Bank' if pop else '—')
        R = mix['renewable_mw'] if mix else None
        N = mix['non_mw'] if mix else None
        w = R * 1e6 / pop if R and pop else None
        w0 = mix0['renewable_mw'] * 1e6 / pop0 if mix0 and pop0 else None
        tot = R + N if R is not None and N is not None else None
        rows.append({
            'code': k, 'name_zh': c['name_zh'], 'name_en': c['name_en'],
            'capacity_mw': R, 'population': pop, 'w_per_capita': round(w, 1) if w else None,
            'yoy_pct': round((w - w0) / w0 * 100, 1) if w and w0 else None,
            'non_mw': N, 'total_mw': tot,
            'ren_share': round(R / tot * 100, 1) if tot else None,
            'non_share': round(N / tot * 100, 1) if tot else None,
            'ren_items': mix['ren_items'] if mix else [], 'non_items': mix['non_items'] if mix else [],
            'types': mix['types'] if mix else [],
            'capacity_source': cap_src, 'population_source': pop_src,
        })
    return {'year': year, 'generated_at': datetime.now(timezone.utc).isoformat(), 'countries': rows, 'status': status}

def completeness(d):
    return sum(1 for r in d['countries'] if r['w_per_capita']) * 2 + sum(1 for r in d['countries'] if r['ren_share'] is not None)

def select(data, codes):
    rows = [dict(r) for r in data['countries'] if not codes or r['code'] in codes]
    ranked = sorted([r for r in rows if r['w_per_capita']], key=lambda r: -r['w_per_capita'])
    for i, r in enumerate(ranked, 1):
        r['rank'] = i
    for r in rows:
        r.setdefault('rank', None)
    return dict(data, countries=rows, ranked=ranked)
