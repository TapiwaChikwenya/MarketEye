# MarketEye Architecture

## Purpose & Scope
- Purpose: Provide real-time market monitoring, alerting, and portfolio tracking with a demo-friendly experience.
- Scope: Frontend (React) + Backend (FastAPI) + PostgreSQL + Redis + Celery workers + external market/notification providers.

## Components
- **Frontend (Vite + React/TS)**: Routes (`Landing`, `Login`, `Register`, `Dashboard`), consumes public and authenticated APIs.
- **API Gateway (FastAPI)**: Routes under `/api/v1`, includes public endpoints for landing data and authenticated endpoints for alerts, portfolio, watchlists, notifications.
- **Database (PostgreSQL)**: Persists users, assets, alerts, portfolios, watchlists; migrations via Alembic.
- **Cache/Broker (Redis)**: Shared market-data cache (stale-while-revalidate) and Celery broker.
- **Workers (Celery)**: Market data refresh, alert evaluation, portfolio recompute, cleanup.
- **External Providers**: Multi-provider market data (Finnhub, yfinance, Alpha Vantage, CoinGecko, CoinCap); Twilio/SMTP for notifications (simulated when credentials missing).

## High-Level Flow
```mermaid
flowchart LR
    Browser -->|REST| FastAPI
    FastAPI -->|ORM| Postgres
    FastAPI -->|Cache/Queue| Redis
    FastAPI -->|get_quote| ProviderRegistry
    ProviderRegistry -->|primary| Finnhub
    ProviderRegistry -->|secondary| yfinance
    ProviderRegistry -->|tertiary| AlphaVantage
    ProviderRegistry -->|primary| CoinGecko
    ProviderRegistry -->|fallback| CoinCap
    ProviderRegistry -->|cache| Redis
    FastAPI -->|Notify| NotificationService
    NotificationService -->|SMS/Call| Twilio
    NotificationService -->|Email| SMTP
    CeleryWorkers -->|tasks| Redis
    CeleryWorkers --> Postgres
    CeleryWorkers --> ProviderRegistry
```

## Provider Fallback Chain

### Stocks / ETFs
1. **Finnhub** (primary) -- 60 calls/min free tier, real-time US quotes. Requires `FINNHUB_API_KEY`.
2. **yfinance** (secondary) -- serialized with 1s gap between calls to avoid 429s.
3. **Alpha Vantage** (tertiary) -- 25-500 calls/day. Requires `ALPHA_VANTAGE_API_KEY`.

### Crypto
1. **CoinGecko** (primary) -- ~30 calls/min, rich data.
2. **CoinCap** (fallback) -- no API key, 200 req/min.

### Mutual Funds
- **yfinance** only (no other free provider covers NAV data). Serialized.

## Resilience Patterns

- **Circuit Breaker**: Per-provider failure tracking (configurable threshold/timeout). After N consecutive failures, the provider is skipped for a cooldown period. Half-open state allows one probe request to recover.
- **Exponential Backoff with Jitter**: On HTTP 429/5xx, retries up to 2 times with `(2^attempt * 0.5) + random(0, 0.5)` second delays. All retries run inside `asyncio.to_thread`; the event loop is never blocked.
- **Stale-While-Revalidate Cache**: Two TTLs -- `CACHE_FRESH_TTL_SECONDS` (5 min default) and `CACHE_STALE_TTL_SECONDS` (30 min default). If all providers fail, stale data is returned rather than nothing.
- **Redis-Backed Shared Cache**: Cache is stored in Redis under `marketeye:price:{type}:{SYMBOL}` keys, shared across the backend and all Celery workers. Falls back to an in-memory dict if Redis is unavailable.

## Functional Flow (Typical Alert Creation & Trigger)
1. User authenticates and creates an alert via `/api/v1/alerts`. The UI sends a real asset UUID when it has one. Trending cards only have a ticker, so the API resolves or creates an `assets` row from `symbol` before insert. Volume, market-cap, and portfolio conditions are rejected with 400 until the worker evaluates them.
2. Alert stored in PostgreSQL; any cache warmed in Redis if enabled.
3. Celery alert worker runs on schedule, fetches latest prices via `ProviderRegistry` for rows in `assets`.
4. Worker evaluates price and percent-change conditions. For stocks, ETFs, and indexes the stored `assets.last_updated` must be the exchange print time and no older than 30 minutes. A fetch of yesterday's close does not refresh that stamp. Crypto is checked around the clock. Quiet hours use the user's clock and wrap overnight (the settings default is 22:00–08:00).

```mermaid
flowchart LR
  poll[Price poll] --> provider[Finnhub or yfinance]
  provider --> trade{Trade timestamp?}
  trade -->|equity print time| row[assets.last_updated]
  trade -->|missing on a stock| stale[Leave the row stale]
  row --> gate{Younger than 30 min?}
  gate -->|yes| alert[Price or percent rule]
  gate -->|no| skip[Skip]
  stale --> skip
```
5. When the condition matches, `NotificationService` sends SMS/call/email (or demo-mode logs). A one-time alert is deactivated only after `status=sent`. A failed send is logged and the rule stays active for the next pass.
6. Frontend polls or refreshes data to reflect alert status.

Password-reset JWTs are signed with the same key as access tokens and carry `typ=password_reset`. `decode_access_token` rejects any `typ` other than `access`, so a reset link cannot call authenticated routes.

## Failure Paths & Mitigations
- **Market data provider slow/unavailable**: Circuit breaker skips failing providers; fallback chain tries alternatives; stale cache serves last-known-good data.
- **All providers down**: Stale-while-revalidate returns cached data up to 30 minutes old.
- **Notification provider missing/invalid credentials**: NotificationService simulates sends in demo mode and logs instead of raising.
- **Database connectivity issues**: SQLAlchemy engine uses `pool_pre_ping`; workers retry via Celery policies.
- **Redis unavailable**: Cache falls back to in-memory dict; tasks queue will fail but app still serves stateless public endpoints.

## Security Considerations
- JWT-based auth for private routes; public routes restricted to read-only market data.
- Secrets provided via environment variables; never committed.
- CORS restricted to configured origins.
- Input validation via Pydantic schemas on API routes.
- Logging avoids sensitive values; prefer structured logs with request IDs.

## Performance Considerations
- Redis-backed cache (5 min fresh, 30 min stale) shared across all processes.
- All blocking provider calls run in threads via `asyncio.to_thread`.
- yfinance serialized to semaphore(1) with 1s token-bucket gap to avoid Yahoo 429s.
- Finnhub's free tier is 60 calls per minute for the key. Calls in one process are spaced (`FINNHUB_MIN_INTERVAL_SECONDS`, default 1.1s). The API and the Celery worker do not share that spacer.
- Public trending endpoint fetches all 38 assets concurrently via `asyncio.gather`.
- Celery worker batch price updates also use `asyncio.gather`.
- Public endpoints avoid DB lookups and rely on cached provider responses.

## Observability
- Health endpoint: `/health`.
- API docs: `/docs`.
- Celery Flower recommended for task monitoring (if enabled).
- Log key events: provider failures, circuit breaker state changes, notification outcomes, worker task errors.

## Configuration (env)
- `DATABASE_URL`, `DATABASE_URL_SYNC` (required)
- `REDIS_URL`, `SECRET_KEY`, `CORS_ORIGINS`
- Market data: `FINNHUB_API_KEY`, `ALPHA_VANTAGE_API_KEY`, `COINGECKO_API_KEY` (all optional; app degrades gracefully)
- `COINCAP_ENABLED` (default true), `PROVIDER_CIRCUIT_BREAKER_THRESHOLD`, `PROVIDER_CIRCUIT_BREAKER_TIMEOUT`
- `CACHE_FRESH_TTL_SECONDS`, `CACHE_STALE_TTL_SECONDS`
- Notification: `TWILIO_*`, `SMTP_*`
- Alert/worker tuning: `ALERT_CHECK_INTERVAL_SECONDS`, `MARKET_DATA_CACHE_TTL_SECONDS`

## Deployment
- Recommended: `docker-compose up -d` then `docker-compose exec backend alembic upgrade head`.
- Backend exposed on `:8000`; frontend on `:5173`; ensure Redis/Postgres reachable.
- Set `FINNHUB_API_KEY` for reliable stock data; without it, yfinance is the only stock provider.

## Troubleshooting First Checks
- Backend not starting: confirm required env vars and DB reachable.
- Market data empty: check circuit breaker logs; verify `FINNHUB_API_KEY` is set; review provider rate limits.
- Only crypto showing: yfinance rate-limited and no Finnhub key set; add `FINNHUB_API_KEY`.
- Notifications missing: check credentials; demo mode logs expected without secrets. A failed send leaves a one-time alert active; look for `stays active after a failed send` in the worker log.
- Alert saved but never fires: confirm `asset_id` points at `assets` (not a trending synthetic id) and that the price worker has written `current_price`. For a stock or ETF, `assets.last_updated` must be an exchange timestamp from the last 30 minutes. A closed market keeps the prior print and does not page. Quiet hours that cross midnight are inclusive on both sides.
- Celery tasks stuck: check Redis connectivity and worker logs; verify broker URL.
