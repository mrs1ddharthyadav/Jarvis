import socket
import time

_cache = {"t": 0.0, "ok": False}


def is_online(max_age: float = 20.0) -> bool:
    """Fast internet check (cached for a few seconds)."""
    now = time.monotonic()
    if now - _cache["t"] < max_age:
        return _cache["ok"]
    ok = False
    for host in (("1.1.1.1", 443), ("8.8.8.8", 53)):
        try:
            with socket.create_connection(host, timeout=1.5):
                ok = True
                break
        except OSError:
            continue
    _cache.update(t=now, ok=ok)
    return ok


def mark_offline() -> None:
    """Call when an online request fails so we stop trying for a bit."""
    _cache.update(t=time.monotonic(), ok=False)
