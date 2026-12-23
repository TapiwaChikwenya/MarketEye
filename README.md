# MarketEye

Investment watcher: track stocks, ETFs, crypto, mutual funds, and indexes, then
fire price and 24-hour percent alerts over the channels that are actually wired.

MarketEye is informational only. It is not a broker and does not execute trades.

## Features that ship

| Area | What main actually does |
|---|---|
| Market data | yfinance for equities/ETFs/funds/indexes, CoinGecko for crypto, optional Alpha Vantage / Finnhub keys |
| Public landing | Unauthenticated trending quotes and search |
| Accounts | JWT login, register, forgot/reset password |
| Watchlists and tracked assets | Per-user lists and dashboard tiles |
| Alerts | **Price above/below** and **24h percent up/down**. Volume, market-cap, and portfolio-value conditions exist on the enum and are rejected at create time until those evaluators land |
| Notifications | Email via **SendGrid**, SMS/voice via Twilio when configured, in-app **SSE** push (`/api/v1/notifications/stream`) |
| Quiet hours | Stored on the user record; overnight windows wrap midnight. Evaluation currently uses UTC |
| Portfolio API | Holdings, cost basis, P&L. The dashboard **My Portfolio** tab currently lists tracked symbols, not `/portfolio` holdings |
| Charts | **Recharts** (`PriceChart.tsx`) |
| Admin | `/admin` and `/api/v1/admin/*` for `is_superuser` |
| UI | Warm paper dashboard with a dark landing/nav treatment |

Passwords must be at least 8 characters on register and reset.

## Tech stack

**Backend:** FastAPI, PostgreSQL, Redis, SQLAlchemy, Celery, SSE  
**Frontend:** React, TypeScript, Vite, TailwindCSS, Recharts, shadcn/ui  
**Market data:** yfinance `0.2.36` (upstream is `1.9.0`; do not bump unattended), CoinGecko, optional Alpha Vantage

## Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- Docker & Docker Compose (optional)

## Quick start

### Docker

```bash
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye
docker-compose up -d
# Frontend: http://localhost:5173
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Production-style Docker

```bash
docker compose -f docker-compose.prod.yml up -d --build
# Optional static UI:
# docker compose -f docker-compose.prod.yml --profile prod-ui up -d --build frontend
```

Required: `SECRET_KEY`. Optional: Postgres credentials, `FINNHUB_API_KEY`,
`ALPHA_VANTAGE_API_KEY`, `CORS_ORIGINS`, SendGrid, Twilio.

If another device cannot reach the site, use the LAN IP, open port 80 (and
8000 when testing the API directly), and hard-refresh after a frontend rebuild.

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

## Documentation

- [FEATURES.md](./FEATURES.md) — shipped vs not-yet-evaluated features
- [docs/architecture.md](./docs/architecture.md)
- [docs/feature-public-market-data.md](./docs/feature-public-market-data.md)
- [RUNBOOK.md](./RUNBOOK.md) · [QUICKSTART.md](./QUICKSTART.md) · [TROUBLESHOOTING.md](./TROUBLESHOOTING.md)
- API docs: http://localhost:8000/docs

## Environment variables

Copy `backend/.env.example` to `backend/.env`.

```env
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/marketeye
DATABASE_URL_SYNC=postgresql://user:password@localhost:5432/marketeye
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
PASSWORD_RESET_TOKEN_EXPIRE_MINUTES=60
FRONTEND_BASE_URL=http://localhost:5173
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=
SENDGRID_API_KEY=
SENDGRID_FROM_EMAIL=noreply@marketeye.com
SENDGRID_FROM_NAME=MarketEye
ALPHA_VANTAGE_API_KEY=
COINGECKO_API_KEY=
ENVIRONMENT=development
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]
```

### Email (SendGrid)

Alert mail and password-reset mail go through the SendGrid HTTP API, not SMTP.

1. Set `SENDGRID_API_KEY` to a real key (`SG.` prefix).
2. Set `SENDGRID_FROM_EMAIL` / `SENDGRID_FROM_NAME` to a sender you are allowed to use.
3. Set `FRONTEND_BASE_URL` with no trailing slash. Reset links are `{FRONTEND_BASE_URL}/reset-password?token=...`.
4. Without a real SendGrid key, the API stays in demo mode and logs a placeholder instead of delivering mail.

### Admin console

```sql
UPDATE users SET is_superuser = true WHERE email = 'you@example.com';
```

Sign in, then open `/admin`. HTTP routes live under `/api/v1/admin` and need a
Bearer JWT from `POST /api/v1/auth/login`.

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/admin/overview` | Usage totals |
| `GET` | `/api/v1/admin/users` | Paginated users |
| `PATCH` | `/api/v1/admin/users/{user_id}` | `is_active` / `is_superuser` |
| `GET` | `/api/v1/admin/system/health` | DB/Redis health |
| `GET` | `/api/v1/admin/stocks/usage` | Top tracked symbols |

### Frontend

```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

Live alert delivery in the browser uses SSE, not a WebSocket price feed.

## Project structure

```
MarketEye/
├── backend/app/{api,core,models,schemas,services,workers}
├── backend/alembic
├── backend/tests
├── frontend/src/{components,pages,hooks,lib,services}
├── docker-compose.yml
├── docker-compose.prod.yml
└── README.md
```

## Testing

```bash
cd backend
pytest
cd ../frontend
npx tsc --noEmit
npm run lint
```

SQLite test schemas that compile Postgres UUID/JSONB columns are a known gap
on main; market-data and alert-rule tests still run without that table.

## Disclaimer

**MarketEye is for informational purposes only. It is not a broker and does not execute trades. Data may be delayed. This is not financial advice.**

## License

MIT. See the repository license file if present.
