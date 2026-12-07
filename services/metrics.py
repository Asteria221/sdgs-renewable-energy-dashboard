from datetime import datetime, timezone
from config import COUNTRIES
from services import irena, worldbank, taiwan

def build(year):
    prev = year - 1
    errors = []
    cap, pop, cap_src, pop_src = {}, {}, {}, {}
    try:
        data, warns = irena.fetch_capacity([prev, year])
        errors += warns
        for k, v in data.items():
            cap[k] = v; cap_src[k] = 'IRENA'
    except Exception as e:
        errors.append(f'IRENA 容量暫時無法取得：{e}')
    try:
        for k, v in worldbank.fetch_population([c['code'] for c in COUNTRIES if c['code'] != 'TWN'], [prev, year]).items():
            pop[k] = v; pop_src[k] = 'World Bank'
    except Exception as e:
        errors.append(f'World Bank 人口暫時無法取得：{e}')
    try:
        for y, v in taiwan.fetch_capacity().items():
            if y in (prev, year):
                cap[('TWN', y)] = v; cap_src[('TWN', y)] = '經濟部能源署'
    except Exception as e:
        errors.append(f'能源署台灣容量暫時無法取得：{e}')
    for y in (prev, year):
        try:
            pop[('TWN', y)] = taiwan.fetch_population(y); pop_src[('TWN', y)] = '內政部戶政司'
        except Exception as e:
            errors.append(f'戶政司台灣人口（{y}）暫時無法取得：{e}')

    def wpc(code, y):
        c, p = cap.get((code, y)), pop.get((code, y))
        return c * 1_000_000 / p if c and p else None

    rows = []
    for c in COUNTRIES:
        k = c['code']; w, wp = wpc(k, year), wpc(k, prev)
        rows.append({
            'code': k, 'name_zh': c['name_zh'], 'name_en': c['name_en'],
            'capacity_mw': cap.get((k, year)), 'population': pop.get((k, year)),
            'w_per_capita': round(w, 1) if w else None,
            'yoy_pct': round((w - wp) / wp * 100, 1) if w and wp else None,
            'capacity_source': cap_src.get((k, year), '—'), 'population_source': pop_src.get((k, year), '—'),
            'status': '完整' if w else '資料待補',
        })
    ranked = sorted([r for r in rows if r['w_per_capita']], key=lambda r: -r['w_per_capita'])
    for i, r in enumerate(ranked, 1):
        r['rank'] = i
    for r in rows:
        r.setdefault('rank', None)
    return {
        'year': year, 'generated_at': datetime.now(timezone.utc).isoformat(),
        'countries': rows, 'ranked': ranked, 'errors': errors,
        'summary': {
            'available': len(ranked),
            'avg': round(sum(r['w_per_capita'] for r in ranked) / len(ranked), 1) if ranked else None,
            'total_capacity_mw': sum(r['capacity_mw'] for r in rows if r['capacity_mw']),
            'total_population': sum(r['population'] for r in rows if r['population']),
            'leader': ranked[0] if ranked else None,
        },
    }
