import time, threading
_lock = threading.Lock()
_c = {}
def get(k):
    with _lock:
        v = _c.get(k)
        if not v or v[0] < time.time():
            _c.pop(k, None)
            return None
        return v[1]
def put(k, val, ttl):
    with _lock:
        _c[k] = (time.time() + ttl, val)
def clear():
    with _lock:
        _c.clear()
