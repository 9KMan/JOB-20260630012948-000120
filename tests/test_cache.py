"""TTL cache tests."""
import time
from lib.api_clients.cache import TTLCache


def test_set_and_get():
    c = TTLCache(maxsize=10, ttl=60)
    c.set("k", "v")
    assert c.get("k") == "v"


def test_expiry():
    c = TTLCache(maxsize=10, ttl=1)
    c.set("k", "v")
    time.sleep(1.1)
    assert c.get("k") is None


def test_eviction():
    c = TTLCache(maxsize=2, ttl=60)
    c.set("k1", "v1")
    time.sleep(0.05)
    c.set("k2", "v2")
    time.sleep(0.05)
    c.set("k3", "v3")  # evicts k1
    assert c.get("k1") is None
    assert c.get("k3") == "v3"
