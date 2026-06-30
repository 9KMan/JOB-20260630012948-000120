"""Token bucket rate limiter."""
import time


class TokenBucket:
    def __init__(self, rate, per):
        self.capacity = rate
        self.refill_rate = rate / per
        self.tokens = float(rate)
        self.last_refill = time.monotonic()

    def acquire(self, n=1):
        while True:
            now = time.monotonic()
            self.tokens = min(
                self.capacity,
                self.tokens + (now - self.last_refill) * self.refill_rate,
            )
            self.last_refill = now
            if self.tokens >= n:
                self.tokens -= n
                return
            wait = (n - self.tokens) / self.refill_rate
            time.sleep(wait)
