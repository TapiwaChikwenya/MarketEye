# MarketEye

Investment watcher for stocks, ETFs, crypto, and mutual funds. Signed-in users
track symbols, keep a virtual portfolio, and receive **price** and **percent
change** alerts. Volume, market-cap, and portfolio-level alerts are stored in
the UI model but are not evaluated by the worker on this branch.

## Features

- Public landing page with trending stocks, crypto, and funds
- Register / login with JWT; forgot-password and reset-password
- Email matching is case-insensitive
- Dashboard watchlists and tracked assets
- Virtual portfolio holdings with cost basis
- Price charts (Recharts) for stocks, ETFs, mutual funds, crypto, and indexes
- Alerts: price above, price below, percent up, percent down
- Repeat modes: one-time, once per day, once per hour, unlimited
- Notification channels: email (SendGrid), SMS and voice (Twilio), in-app SSE
- Quiet hours and notification preferences
- Admin console for users, usage, and system health
- Demo mode when SendGrid is not configured: alerts are logged, not emailed

## Tech stack

### Backend
- FastAPI, SQLAlchemy, Alembic
- PostgreSQL in Docker; SQLite is used by some unit tests
- Redis cache and Celery broker
- Celery worker + beat for quotes, history, alerts, and portfolio marks

### Frontend
- React + TypeScript + Vite
- TailwindCSS, shadcn/ui, Framer Motion
- Recharts for price history
- Warm paper UI with a dark navigation shell

### Market data
- yfinance 0.2.36 for stocks, ETFs, indexes, and mutual-fund NAVs
- CoinGecko for crypto
- Alpha Vantage / Finnhub as optional backups

## Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- Docker & Docker Compose (optional)

## Quick start

### Using Docker (recommended)

```bash
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye
docker-compose up -d
# Frontend: http://localhost:5173
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Production-style Docker deployment

```bash
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye
# Set SECRET_KEY and optional provider keys in the repo-root .env
docker compose -f docker-compose.prod.yml up -d --build
# Optional static UI: docker compose -f docker-compose.prod.yml --profile prod-ui up -d --build frontend
```

### Manual setup

Backend:

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
celery -A app.celery_app worker --loglevel=info
celery -A app.celery_app beat --loglevel=info
```

Frontend:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

## Environment variables

Copy `backend/.env.example` to `backend/.env`.

Required groups:

- `DATABASE_URL` / `DATABASE_URL_SYNC`
- `REDIS_URL`
- `SECRET_KEY`
- `FRONTEND_BASE_URL` for password-reset links
- `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, `SENDGRID_FROM_NAME` for real email
- `TWILIO_*` for SMS and voice
- Optional: `ALPHA_VANTAGE_API_KEY`, `FINNHUB_API_KEY`, `COINGECKO_API_KEY`

Without a real SendGrid key the API stays in demo mode and logs the message
instead of sending it.

## Admin console

Set `is_superuser = true` on the user row, sign in, and open `/admin`.
Admin HTTP routes live under `/api/v1/admin` and need the same Bearer JWT.

## Documentation

- [FEATURES.md](./FEATURES.md) — shipped screens and alert types
- [docs/architecture.md](./docs/architecture.md) — topology and flows
- [docs/feature-public-market-data.md](./docs/feature-public-market-data.md)
- [RUNBOOK.md](./RUNBOOK.md) — SendGrid and operations
- Interactive API docs at `/docs`

## Testing

```bash
cd backend
pytest

cd frontend
npx tsc --noEmit
npm run lint
```

## Disclaimer

MarketEye is for informational purposes only. It is not a broker and does not
execute trades. Data may be delayed. This is not financial advice.
