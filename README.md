# MarketEye

Self-hosted market watcher: track stocks, ETFs, crypto, mutual funds, and
indexes; evaluate price and percent alerts; deliver email, SMS, and voice
notifications. This is not a broker and does not execute trades.

## Features that ship

- Public landing quotes and history (`/api/v1/public`)
- JWT register / login / forgot-password / reset-password
- Dashboard: trending assets, tracked list, watchlists, alerts, settings, notification history
- Asset search across the local catalog and market-data providers
- Alert rules for price above/below and 24h percent change
- Quiet hours stored on the user record and honored by the alert worker
- Notification channels: SendGrid email, Twilio SMS, Twilio voice, in-app SSE stream
- Virtual portfolio API (`/api/v1/portfolio`) with holdings and a P&L worker
- Superuser admin console at `/admin`
- Docker Compose stacks for local and production-style deploys

The dashboard **Tracked assets** tab lists symbols from `/api/v1/tracked`.
Portfolio holdings live on the portfolio API; they are a separate book.

## Tech stack

| Layer | What ships |
|---|---|
| Backend | FastAPI, SQLAlchemy async, PostgreSQL, Redis, Celery |
| Frontend | React, TypeScript, Vite, Tailwind, Recharts |
| Quotes | Finnhub, yfinance, Alpha Vantage, CoinGecko, CoinCap |
| Email | SendGrid HTTP API |
| SMS / voice | Twilio |
| Live alerts | Server-Sent Events (`/api/v1/notifications/stream`) |

UI theme on `main` is warm paper with a dark navigation bar.

## Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- Docker Compose (optional)

## Quick start

### Docker

```bash
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye
docker compose up -d
```

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- API docs: http://localhost:8000/docs

### Production-style Compose

```bash
# Required: SECRET_KEY
docker compose -f docker-compose.prod.yml up -d --build
# Optional static UI:
# docker compose -f docker-compose.prod.yml --profile prod-ui up -d --build frontend
```

LAN checks: use the server IP, open TCP 80 (and 8000 if hitting the API
directly), and confirm `/health`.

### Manual backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
celery -A app.celery_app worker --loglevel=info
celery -A app.celery_app beat --loglevel=info
```

Schema on `main` is created with SQLAlchemy `create_all`. Alembic is present,
but `backend/.gitignore` ignores `alembic/versions/*.py`, so `alembic upgrade
head` does not apply checked-in revisions.

### Manual frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

## Screens and routes

| Path | Who | Purpose |
|---|---|---|
| `/` | public | Landing quotes |
| `/login` `/register` | public | Auth |
| `/forgot-password` `/reset-password` | public | Password reset via SendGrid |
| `/dashboard` | signed-in | Trending, tracked assets, alerts, watchlists, settings |
| `/admin` | superuser | Usage, users, health, symbol demand |

## HTTP API (`/api/v1`)

| Prefix | Purpose |
|---|---|
| `/public` | Landing quotes, search, history |
| `/auth` | Register, login, password reset |
| `/users/me` | Profile, quiet hours, contact prefs |
| `/assets` | Search, quote, history; `POST /assets/` is superuser-only |
| `/tracked` | Track / untrack / sync (sync capped at 100 rows) |
| `/watchlists` | Named lists of asset ids |
| `/alerts` | Create, list, update, delete alert rules |
| `/portfolio` | Holdings book and P&L fields |
| `/notifications` | History, summary counts, SSE stream, test send |
| `/admin` | Superuser overview, users, health, symbol usage |

OpenAPI: http://localhost:8000/docs

## Environment

Copy `backend/.env.example`. Important groups:

- `DATABASE_URL` / `DATABASE_URL_SYNC`
- `REDIS_URL`
- `SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `FRONTEND_BASE_URL`
- `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, `SENDGRID_FROM_NAME`, `SENDGRID_SANDBOX_MODE`
- `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER`
- `FINNHUB_API_KEY`, `ALPHA_VANTAGE_API_KEY`, `COINGECKO_API_KEY`
- `MAX_ALERTS_PER_USER` (default 100), `MAX_NOTIFICATIONS_PER_DAY`
- `CORS_ORIGINS`

Frontend: `VITE_API_URL`, `VITE_WS_URL` (SSE uses the API origin).

Without SendGrid, forgot-password still returns success and the reset link is
logged only in development. Configure SendGrid before relying on email alerts.

### Admin access

```sql
UPDATE users SET is_superuser = true WHERE email = 'you@example.com';
```

Then open `/admin`. HTTP routes live under `/api/v1/admin` and need a Bearer JWT.

## Alerts

Evaluated today:

- Price above / below a threshold
- 24h percent change up / down

Stored on the rule but not independently evaluated as separate engines:
volume, market cap, portfolio-level, and custom indicator alerts.

Repeat modes: one-time, once per day, once per hour, unlimited.
Quiet hours use the saved start/end clock times. Settings loads those times
from `/users/me` so a save cannot overwrite them with the 22:00–08:00 defaults.

## Tests

```bash
cd backend
pytest tests/test_market_data.py tests/test_alert_delivery_rules.py tests/test_alert_email_notifications.py tests/test_public_api.py tests/test_sendgrid_integration.py tests/test_portfolio_and_search.py -q

cd frontend
npx tsc --noEmit
```

`frontend/package.json` has no `npm test` script. Full-app admin/password tests
need PostgreSQL UUID types; SQLite cannot create that schema on `main`.

## Docs

- [FEATURES.md](FEATURES.md) — shipped vs documented-only capabilities
- [docs/architecture.md](docs/architecture.md) — topology and provider chain
- [docs/feature-public-market-data.md](docs/feature-public-market-data.md)
- [RUNBOOK.md](RUNBOOK.md), [QUICKSTART.md](QUICKSTART.md), [TROUBLESHOOTING.md](TROUBLESHOOTING.md)

## Disclaimer

MarketEye is informational only. Data may be delayed. This is not financial
advice. Verify quotes with your broker before making decisions.
