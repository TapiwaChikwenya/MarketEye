# MarketEye

Self-hosted market watcher: track stocks, ETFs, crypto, mutual funds, and indexes; create price and 24-hour percent alerts; receive email, SMS, voice, or in-app notifications.

MarketEye is informational only. It is not a broker and does not execute trades.

## Features that ship

- Public landing quotes, search, market stats, and history (`/api/v1/public/*`)
- JWT register / login / forgot-password / reset-password
- Watchlists and a tracked-asset list on the dashboard
- Alert rules: `price_above`, `price_below`, `percent_change_up`, `percent_change_down`
- Notification channels: SendGrid email, Twilio SMS, Twilio voice, in-app SSE push, and MULTI (email + push)
- Quiet hours and notification preferences on the user record
- Portfolio holdings API (`/api/v1/portfolio`) with a Celery recompute worker. The dashboard “My Portfolio” tab is the tracked list, not the holdings book.
- Admin console at `/admin` for `is_superuser` accounts
- Warm paper UI with a dark nav. Charts use Recharts.

Volume, market-cap, and portfolio-value conditions are rejected at create time because the worker does not evaluate them.

## Tech stack

| Layer | What runs |
|---|---|
| API | FastAPI, SQLAlchemy async, JWT |
| Data | PostgreSQL, Redis cache + Celery broker |
| Workers | Celery worker + beat: quotes, alerts, portfolio |
| UI | React, TypeScript, Vite, Tailwind, Recharts |
| Quotes | Finnhub (optional), yfinance 0.2.36, Alpha Vantage, CoinGecko, CoinCap |
| Email | SendGrid HTTP API |
| SMS / voice | Twilio |

Live updates use Server-Sent Events (`GET /api/v1/notifications/stream`), not WebSockets.

## Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- Docker Compose (optional)

Dev Compose publishes Postgres on **5433** and Redis on **6380**. `backend/.env.example` still shows 5432/6379 for a local install that is not using Compose.

## Quick start

### Docker (dev)

```bash
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye
docker compose up -d
```

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

### Production-style Compose

```bash
# Root .env needs SECRET_KEY. Optional: POSTGRES_*, FINNHUB_API_KEY, CORS_ORIGINS.
docker compose -f docker-compose.prod.yml up -d --build
# Optional static UI on port 80:
# docker compose -f docker-compose.prod.yml --profile prod-ui up -d --build frontend
```

Prod API start currently runs `alembic upgrade head`. This repo’s `backend/.gitignore` ignores `alembic/versions/*.py`, and startup also runs SQLAlchemy `create_all`. Treat schema changes as a deploy concern until migrations are committed.

### Manual backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# If you use dev Compose, point DATABASE_URL at localhost:5433 and REDIS_URL at localhost:6380.
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
celery -A app.celery_app worker --loglevel=info
celery -A app.celery_app beat --loglevel=info
```

### Manual frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

There is no `npm test` script. Use `npm run build` (`tsc && vite build`) and `npm run lint`.

## Frontend routes

| Path | Page |
|---|---|
| `/` | Landing |
| `/login` | Login |
| `/register` | Register |
| `/forgot-password` | Forgot password |
| `/reset-password` | Reset password |
| `/dashboard` | Tracked assets, charts, alerts, settings |
| `/admin` | Superuser console |

## API routes (`/api/v1`)

| Prefix | Routes |
|---|---|
| `/public` | `GET /trending`, `/history`, `/search`, `/market-stats`, `/asset/{symbol}/history`, `/asset/{symbol}/price` |
| `/auth` | `POST /register`, `/login`, `/forgot-password`, `/reset-password` |
| `/users` | `GET/PUT /me` |
| `/assets` | `GET /search`, `/{id}`, `/{id}/price`, `/{id}/history`, `POST /` |
| `/watchlists` | CRUD plus add/remove by id or symbol |
| `/alerts` | CRUD. Create enforces `MAX_ALERTS_PER_USER` (default 100) |
| `/portfolio` | `GET /`, `POST /holdings`, `DELETE /holdings/{id}` |
| `/tracked` | `GET/POST /`, `DELETE /{symbol}`, `POST /sync` |
| `/notifications` | `GET /`, `/summary`, `/stream` (SSE), `POST /test` |
| `/admin` | `GET /overview`, `/users`, `/system/health`, `/stocks/usage`, `PATCH /users/{user_id}` |

Unauthenticated app routes: `GET /`, `GET /health`. Interactive docs: `/docs`.

## Environment

Copy `backend/.env.example` to `backend/.env`. Important groups:

- `DATABASE_URL`, `DATABASE_URL_SYNC`, `REDIS_URL`
- `SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `PASSWORD_RESET_TOKEN_EXPIRE_MINUTES`, `FRONTEND_BASE_URL`
- `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, `SENDGRID_FROM_NAME`, `SENDGRID_SANDBOX_MODE`
- `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER`
- `FINNHUB_API_KEY`, `ALPHA_VANTAGE_API_KEY`, `COINGECKO_API_KEY`, `COINCAP_ENABLED`
- `CORS_ORIGINS`, `CORS_ALLOW_LAN_ORIGINS`
- `ALERT_CHECK_INTERVAL_SECONDS`, `MAX_ALERTS_PER_USER`, `MAX_NOTIFICATIONS_PER_DAY`
- Cache / circuit-breaker: `CACHE_FRESH_TTL_SECONDS`, `CACHE_STALE_TTL_SECONDS`, `PROVIDER_CIRCUIT_BREAKER_*`

Without a SendGrid or Twilio key the notifier logs a demo send. Password-reset mail is skipped when SendGrid is not configured.

Frontend `.env`:

```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

`VITE_WS_URL` is unused by the current SSE client; the dashboard talks to `VITE_API_URL`.

## Admin

```sql
UPDATE users SET is_superuser = true WHERE email = 'you@example.com';
```

Then open `/admin`. Admin HTTP routes require the same Bearer JWT as the rest of the app.

## Tests

```bash
cd backend
pytest
```

`tests/test_admin_and_password_reset.py` still needs a database that can compile PostgreSQL UUID/JSONB types. SQLite in-memory remains a known gap.

Helper scripts: `init-demo.sh`, `test-system.sh`, `restart-frontend.sh`.

## Docs

- [Architecture](docs/architecture.md)
- [Public market data](docs/feature-public-market-data.md)
- [FEATURES.md](FEATURES.md)
- [RUNBOOK.md](RUNBOOK.md)
- [QUICKSTART.md](QUICKSTART.md)
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md)

## Market notes (2026-12-29)

yfinance upstream is 1.9.0 (2026-12-17). This repo stays on 0.2.36 until a planned upgrade. TradingView and Yahoo Finance remain the consumer alert benchmarks; MarketEye’s differentiator is self-hosted rules plus email/SMS/voice.

## Disclaimer

MarketEye is for informational purposes only. Data may be delayed. This is not financial advice.
