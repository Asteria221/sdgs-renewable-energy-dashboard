"""快取：有舊結果就立刻回傳並在背景更新；同一年份同時只建置一次；結果寫入磁碟。"""
import json, os, threading, time
from config import FRESH_SECONDS, STALE_SECONDS, CACHE_DIR
from services import metrics

_mem, _busy, _locks = {}, set(), {}
_g = threading.Lock()

def _ylock(y):
    with _g:
        return _locks.setdefault(y, threading.Lock())

def _path(y):
    return os.path.join(CACHE_DIR, f'sdg7b1_v3_{y}.json')

def _hit(y):
    with _g:
        h = _mem.get(y)
    if h:
        return h
    try:
        p = _path(y)
        with open(p, encoding='utf-8') as f:
            h = (json.load(f), os.path.getmtime(p), FRESH_SECONDS)
        with _g:
            _mem[y] = h
        return h
    except Exception:
        return None

def _refresh(y):
    new = metrics.build(y)
    full = sum(1 for r in new['countries'] if r['w_per_capita']) >= 8
    with _g:
        old = _mem.get(y)
        if old and metrics.completeness(new) < metrics.completeness(old[0]):
            _mem[y] = (old[0], time.time(), 120)
            return old[0]
        _mem[y] = (new, time.time(), FRESH_SECONDS if full else 120)
    try:
        with open(_path(y), 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False)
    except Exception:
        pass
    return new

def _bg(y):
    with _g:
        if y in _busy:
            return
        _busy.add(y)
    def run():
        try:
            with _ylock(y):
                _refresh(y)
        except Exception:
            pass
        finally:
            with _g:
                _busy.discard(y)
    threading.Thread(target=run, daemon=True).start()

def get(year, force=False):
    h = _hit(year)
    if h and not force:
        data, ts, ttl = h
        age = time.time() - ts
        if age <= ttl:
            return data
        if age < STALE_SECONDS:
            _bg(year)
            return data
    with _ylock(year):
        h = _hit(year)
        if h and not force and time.time() - h[1] <= h[2]:
            return h[0]
        return _refresh(year)

def warm(years):
    for y in years:
        try: get(y)
        except Exception: pass
