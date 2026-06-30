# Field-Services Dashboard — Engagement Reference (JOB-20260630012948-000120)

**Upwork:** https://www.upwork.com/jobs/~022071728074631470951
**Rate:** $25/hr (top of $15-25 band)
**Engagement:** Full-time, >6 months, contract-to-hire

## What's here

Public-reference scaffold for the engagement. A real production dashboard for a field-services client lives in this shape:

```
app/
  dashboard.py            # the single-file Flask app (5 routes + auth)
lib/api_clients/
  geotab.py               # Geotab fleet telematics client
  ratelimit.py            # token-bucket limiter
  cache.py                # TTL cache
tests/
  conftest.py             # pytest fixtures (admin/manager/employee sessions)
  test_rbac.py            # RBAC matrix (no DB needed)
  test_ratelimit.py       # token-bucket limiter
  test_cache.py           # TTL cache
requirements.txt
```

The single-file pattern: every client dashboard goes in `app/dashboard.py`. Reusable utilities in `lib/` are shared.

## Run locally

```bash
pip install -r requirements.txt
cd app && python dashboard.py
# → http://localhost:5000
```

For tests:

```bash
pytest tests/
pytest --cov=app --cov=lib tests/
```

## Stack

- Python 3.12 + Flask 3.x
- PostgreSQL 15 via psycopg2 (no ORM)
- Plotly 2.x + Leaflet 1.9.x + HTMX 1.9.x
- vanilla JS (no framework)
- Deploy: Render (handled by client) + GitHub auto-deploy

## Five-tab pattern

Every field-services dashboard has 5 tabs (in some combination):

| Tab | What it shows | RBAC |
|---|---|---|
| Productivity | Tasks done per worker | admin, manager |
| Revenue | Daily revenue | admin, manager |
| Equipment | Asset status, last-seen | admin, manager |
| Mapping (Leaflet) | Live GPS, historical playback | admin, manager |
| Live telemetry | Numeric tiles + sparklines | admin, manager, employee |

`/dash/<client>/<tab>` per route. Per-tab RBAC via decorator. Per-row filtering happens in SQL.

## Third-party API integration pattern

Each vendor gets a typed client in `lib/api_clients/`:

- Pydantic-validated response shapes
- Token-bucket rate-limiter per-vendor
- TTL cache (default 5 min)
- Retry-with-jitter (3 attempts)
- Mockable via `httpx.MockTransport` for tests

See `lib/api_clients/geotab.py` for the reference.

## Note on this being a public scaffold

This is the **pattern library**. Actual production code for clients lives in private repos under NDA. What stays public is the shape, the patterns, and the utility code.
