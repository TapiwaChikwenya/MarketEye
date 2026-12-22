# MarketEye

Investment watcher: track stocks, ETFs, mutual funds, indexes, and crypto, then
fire price and 24-hour percent-change alerts.

MarketEye is informational only. It is not a broker and does not execute trades.

## Features that ship today

- Public landing data: trending quotes, search, history, market stats
- Account register / login with JWT access tokens
- Password reset through SendGrid when `SENDGRID_API_KEY` is set
- Tracked assets, watchlists, and a virtual portfolio API
- Alerts for **price above/below** and **24h percent change up/down**
- Notification channels: email (SendGrid), SMS and voice (Twilio), in-app push
- Quiet hours and per-alert override
- Server-sent events at `GET /api/v1/notifications/stream` (Redis pub/sub)
- Admin console at `/admin` for `is_superuser` accounts
- Recharts price history on the dashboard
- Warm paper UI with a dark navigation shell

Not evaluated by the worker today: volume, market-cap, portfolio-dollar, and
hourly percent alerts. Preferred contact method is stored on the profile; each
alert still uses its own channel. Quiet hours currently compare UTC clock
times.

## Tech stack

### Backend
- FastAPI, SQLAlchemy (async), Alembic
- PostgreSQL in production; SQLite is used by some local tests
- Redis cache and alert pub/sub
- Celery worker + beat for quotes, alert evaluation, portfolio refresh, history backfill

### Frontend
- React + TypeScript, Vite, TailwindCSS
- Recharts for price history
- Framer Motion, Radix UI primitives

### Market data
- yfinance `0.2.36` (upstream latest is 1.9.0 as of 2026-12-17; this repo does not bump it unattended)
- CoinGecko for crypto
- Finnhub / Alpha Vantage when API keys are set

## Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- Docker & Docker Compose (optional)

## Quick start

### Using Docker

```bash
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye
docker-compose up -d
# Frontend: http://localhost:5173
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Production-style Docker (LAN)

```bash
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye
# Set SECRET_KEY and optional POSTGRES_*, FINNHUB_API_KEY, CORS_ORIGINS
docker compose -f docker-compose.prod.yml up -d --build
# Optional static UI: docker compose -f docker-compose.prod.yml --profile prod-ui up -d --build frontend
```

If another device cannot reach the site, use the server LAN IP, open TCP 80
(and 8000 when testing the API directly), and hard-refresh after a rebuild.

### Manual setup

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
celery -A app.celery_app worker --loglevel=info
celery -A app.celery_app beat --loglevel=info
```

#### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

## Documentation

- [API Documentation](http://localhost:8000/docs)
- [Architecture Guide](./docs/architecture.md)
- [Public Market Data Feature](./docs/feature-public-market-data.md)
- [FEATURES.md](./FEATURES.md)
- [RUNBOOK.md](./RUNBOOK.md)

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

TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_PHONE_NUMBER=your-twilio-number

SENDGRID_API_KEY=
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
SENDGRID_FROM_NAME=MarketEye

FINNHUB_API_KEY=
ALPHA_VANTAGE_API_KEY=
COINGECKO_API_KEY=

ENVIRONMENT=development
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]
```

### Email (SendGrid)

Alert mail and password-reset mail go through the SendGrid HTTP API.

1. Set `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, and `SENDGRID_FROM_NAME`.
2. Set `FRONTEND_BASE_URL` to the browser origin with **no trailing slash**.
   Reset links are `{FRONTEND_BASE_URL}/reset-password?token=...`.
3. Without a SendGrid key, the API still accepts forgot-password requests and
   logs a demo placeholder. Configure SendGrid before relying on email in
   production.

### Admin console

Grant admin in PostgreSQL:

```sql
UPDATE users SET is_superuser = true WHERE email = 'you@example.com';
```

Sign in and open `/admin`. HTTP routes live under `/api/v1/admin` and need the
same Bearer JWT as the rest of the app.

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/admin/overview` | Usage totals |
| `GET` | `/api/v1/admin/users` | Paginated users |
| `PATCH` | `/api/v1/admin/users/{user_id}` | `is_active` / `is_superuser` |
| `GET` | `/api/v1/admin/system/health` | DB/Redis latency |
| `GET` | `/api/v1/admin/stocks/usage` | Top tracked symbols |

### Frontend (.env)

```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

Live alert updates use SSE, not a WebSocket, even though `VITE_WS_URL` remains
in the example file.

## Project structure

```
MarketEye/
├── backend/
│   ├── app/
│   │   ├── api/v1/           # auth, users, assets, tracked, watchlists,
│   │   │                     # alerts, portfolio, public, notifications, admin
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/         # market data, SendGrid/Twilio, SSE
│   │   ├── workers/          # alerts, market data, portfolio
│   │   └── main.py
│   ├── alembic/
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/            # Landing, auth, Dashboard, Admin
│   │   ├── components/       # Asset tiles, Recharts PriceChart, nav
│   │   └── hooks/            # SSE alert stream, browser notifications
│   └── package.json
├── docker-compose.yml
├── docker-compose.prod.yml
└── README.md
```

## Dashboard surfaces

- Track symbols and open a Recharts history chart (`STOCK`, `ETF`,
  `MUTUAL_FUND`, `INDEX`, `CRYPTO`)
- Create price and 24h percent alerts
- Watchlists
- Settings: profile, quiet hours, notification preference
- Browser notifications plus the SSE alert stream

The virtual portfolio HTTP API (`/api/v1/portfolio`) stores holdings. The
dashboard **My Portfolio** tab currently lists tracked symbols.

## Testing

```bash
cd backend
pytest

cd frontend
npx tsc --noEmit
npm run lint
```

Backend tests that need the `users` table require a schema that SQLite can
compile. Public and market-data unit tests run without that table.

## License

MIT — see [LICENSE](./LICENSE).

## Disclaimer

**MarketEye is for informational purposes only. It is not a broker and does not execute trades. Data may be delayed. This is not financial advice. Always verify with your broker before making investment decisions.**
