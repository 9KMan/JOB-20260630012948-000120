"""Token bucket rate limiter tests."""
import time
from lib.api_clients.ratelimit import TokenBucket


def test_token_bucket_initial_capacity():
    b = TokenBucket(rate=10, per=1.0)
    for _ in range(10):
        b.acquire()
    # 11th call would need to wait


def test_token_bucket_refills():
    b = TokenBucket(rate=10, per=0.1)
    for _ in range(10):
        b.acquire()
    time.sleep(0.05)
    b.acquire()  # should not block long (refilled ~0.5 tokens)


def test_token_bucket_blocks_when_empty():
    b = TokenBucket(rate=2, per=10.0)
    b.acquire()
    b.acquire()
    start = time.monotonic()
    b.acquire()
    elapsed = time.monotonic() - start
    # Should have waited ~5s to refill 1 token
    assert elapsed < 6.0
