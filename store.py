"""背景載入 + 快取：請求不等待來源；每個資料來源獨立載入，成功結果存磁碟，失敗時保留舊資料。"""
import json, os, re, threading, time
from concurrent.futures import ThreadPoolExecutor
from config import FRESH_SECONDS, CACHE_DIR

_pool = ThreadPoolExecutor(max_workers=8)
_lock = threading.Lock()
_S = {}

SEED_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'seed')

def _file(key, base=CACHE_DIR):
    return os.path.join(base, 'sdg7b1_' + re.sub(r'[^A-Za-z0-9_-]', '_', key) + '.json')

def _new():
    return {'data': None, 'ts': 0.0, 'state': 'loading', 'msg': '', 'busy': False, 'fail_ts': 0.0, 'meta': {}}

def _from_disk(key):
    for base in (CACHE_DIR, SEED_DIR):
        try:
            with open(_file(key, base), encoding='utf-8') as f:
                d = json.load(f)
            e = _new(); e.update(data=d['data'], ts=d['ts'], state='ok', meta=d.get('meta', {}))
            return e
        except Exception:
            continue
    return None

def _run(key, loader):
    try:
        data, meta = loader()
        with _lock:
            e = _S[key]; e.update(data=data, ts=time.time(), state='ok', msg='', busy=False, meta=meta or {})
        try:
            with open(_file(key), 'w', encoding='utf-8') as f:
                json.dump({'data': data, 'ts': time.time(), 'meta': meta or {}}, f, ensure_ascii=False)
        except Exception:
            pass
    except Exception as ex:
        with _lock:
            e = _S[key]; e.update(busy=False, fail_ts=time.time(), msg=str(ex)[:160])
            if e['data'] is None:
                e['state'] = 'error'

def ensure(key, loader, ttl=FRESH_SECONDS, force=False, retry_after=60):
    """立即回傳目前狀態；必要時在背景啟動載入。"""
    with _lock:
        e = _S.get(key)
        if e is None:
            e = _from_disk(key) or _new()
            _S[key] = e
        age = time.time() - e['ts']
        stale = force or e['data'] is None or age > ttl
        cooling = e['state'] == 'error' and time.time() - e['fail_ts'] < retry_after and not force
        if stale and not e['busy'] and not cooling:
            e['busy'] = True
            if e['data'] is None:
                e['state'] = 'loading'
            _pool.submit(_run, key, loader)
        return {k: (dict(v) if isinstance(v, dict) else v) for k, v in e.items()} | {'data': e['data']}
