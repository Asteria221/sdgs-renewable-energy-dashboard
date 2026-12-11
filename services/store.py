"""快取：回傳最近一次成功結果（即使稍舊）並於背景更新；結果同時寫入磁碟，重啟後可立即使用。"""
import json, os, threading, time
from config import FRESH_SECONDS, STALE_SECONDS, CACHE_DIR
from services import metrics

_mem, _busy = {}, set()
_lock = threading.Lock()

def _path(y):
    return os.path.join(CACHE_DIR, f'sdg7b1_{y}.json')

def _load_disk(y):
    try:
        p = _path(y)
        with open(p, encoding='utf-8') as f:
            return json.load(f), os.path.getmtime(p)
    except Exception:
        return None

def _refresh(y):
    try:
        new = metrics.build(y)
        with _lock:
            old = _mem.get(y)
            if old and metrics.completeness(new) < metrics.completeness(old[0]):
                _mem[y] = (old[0], time.time())
                return old[0]
            _mem[y] = (new, time.time())
        try:
            with open(_path(y), 'w', encoding='utf-8') as f:
                json.dump(new, f, ensure_ascii=False)
        except Exception:
            pass
        return new
    finally:
        with _lock:
            _busy.discard(y)

def get(year, force=False):
    now = time.time()
    with _lock:
        hit = _mem.get(year)
    if hit is None:
        disk = _load_disk(year)
        if disk:
            with _lock:
                _mem[year] = hit = disk
    if hit and not force:
        age = now - hit[1]
        if age > FRESH_SECONDS:
            with _lock:
                start = year not in _busy
                _busy.add(year)
            if start:
                threading.Thread(target=_refresh, args=(year,), daemon=True).start()
        if age < STALE_SECONDS:
            return hit[0]
    with _lock:
        _busy.add(year)
    return _refresh(year)

def warm(years):
    for y in years:
        try: get(y)
        except Exception: pass
