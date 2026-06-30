"""Geotab fleet telematics client — production pattern."""
import logging
from datetime import datetime
from typing import Optional

import httpx
from pydantic import BaseModel, Field
from tenacity import (
    retry, stop_after_attempt, wait_exponential_jitter,
    retry_if_exception_type,
)

log = logging.getLogger("fieldops.geotab")


class Device(BaseModel):
    id: str
    name: str
    serial_number: str = Field(alias="serialNumber")
    asset_type: str = Field(default="unknown", alias="assetType")
    last_seen_at: Optional[datetime] = Field(default=None, alias="lastSeenAt")


class GeotabError(Exception):
    pass


class RateLimitError(GeotabError):
    pass


class GeotabClient:
    BASE_URL = "https://my.geotab.com"

    def __init__(self, username, password, database,
                 rate=5, per=1.0, cache_ttl=300):
        self._session = httpx.Client(
            base_url=self.BASE_URL, timeout=10.0,
            headers={"Accept": "application/json"})
        self._database = database
        from .ratelimit import TokenBucket
        from .cache import TTLCache
        self._limiter = TokenBucket(rate=rate, per=per)
        self._cache = TTLCache(maxsize=2048, ttl=cache_ttl)

    @retry(stop=stop_after_attempt(3),
           wait=wait_exponential_jitter(initial=1, max=10),
           retry=retry_if_exception_type((httpx.HTTPError, RateLimitError)),
           reraise=True)
    def get_devices(self):
        self._limiter.acquire()
        cache_key = "devices:" + self._database
        cached = self._cache.get(cache_key)
        if cached is not None:
            return [Device(**d) for d in cached]
        try:
            resp = self._session.get("/apiv1/Devices",
                params={"database": self._database})
        except httpx.HTTPError as e:
            raise GeotabError(f"Geotab request failed: {e}") from e
        if resp.status_code == 429:
            raise RateLimitError("Geotab rate-limited")
        resp.raise_for_status()
        devices = [Device(**d) for d in resp.json().get("data", [])]
        self._cache.set(cache_key, [d.model_dump(by_alias=True) for d in devices])
        return devices

    def close(self):
        self._session.close()
