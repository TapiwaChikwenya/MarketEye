# MarketEye

**24/7 investment watcher.** Monitor stocks, ETFs, mutual funds, and crypto, then send price alerts by email, SMS, or voice call.

This README describes the product that ships on this branch: SendGrid email, Recharts, SSE alert toasts, and the warm paper UI.

## Features

### Public landing and market data
- **Purpose:** show trending stocks, crypto, and funds without an account.
- **Scope:** `/`, `/api/v1/public/trending`, `/api/v1/public/search`, `/api/v1/public/market-stats`.
- **Inputs / outputs:** provider quotes in; cached landing JSON out. An empty provider refresh keeps the last good cache.
- **Dependencies:** yfinance 0.2.36, CoinGecko, optional Alpha Vantage.
- **Docs:** [docs/feature-public-market-data.md](docs/feature-public-market-data.md)

### Accounts and sessions
- **Purpose:** register, sign in, reset a password, and keep inactive users out of the app.
- **Scope:** JWT login, forgot/reset password through SendGrid, `/admin` for `is_superuser`.
- **Failure paths:** inactive users cannot log in. A reset link for an inactive account is rejected. Password reset needs `FRONTEND_BASE_URL` with no trailing slash.

### Watchlists, tracked assets, and search
- **Purpose:** follow symbols on the dashboard Trending and Tracked tabs.
- **Scope:** authenticated `/api/v1/assets/search`, watchlists, tracked assets. Search merges catalog rows with provider results and survives a concurrent insert of the same symbol.
- **Charts:** Recharts in `frontend/src/components/PriceChart.tsx`.

### Alerts and notifications
- **Purpose:** evaluate price and 24h percent rules and deliver them.
- **Scope that is evaluated today:** `PRICE_ABOVE`, `PRICE_BELOW`, `PERCENT_CHANGE_UP`, `PERCENT_CHANGE_DOWN`.
- **Not evaluated on this branch:** volume, market-cap, portfolio-value, and custom indicator alerts. Those condition names exist on the model; the worker does not fire them.
- **Channels:** email (SendGrid HTTP API), SMS and voice (Twilio). Browser toasts use Server-Sent Events at `/api/v1/notifications/stream`.
- **Failure paths:** inactive users do not receive deliveries. Quiet hours currently use UTC. Demo mode can report a send when credentials are missing; treat that as a known limitation.

### Portfolio API
- **Purpose:** store virtual holdings and refresh P&L in a Celery worker.
- **Scope:** `/api/v1/portfolio`. Adding the same `asset_id` twice merges quantity and weighted average cost.
- **UI:** the dashboard focuses on trending, tracked assets, watchlists, and alerts. Portfolio routes are API-first on this branch.

### Admin
- **Purpose:** usage, users, health, and tracked-symbol stats for superusers.
- **Scope:** `/admin` and `/api/v1/admin/*`.

### UI
Warm paper background, ink text, sapphire primary, and a dark navigation bar.

## Tech stack

### Backend
- FastAPI, PostgreSQL, Redis, SQLAlchemy, Celery
- Alert fan-out over SSE, not WebSockets

### Frontend
- React + TypeScript, Vite, TailwindCSS, Framer Motion, shadcn/ui
- Recharts for price history

### Market data
- yfinance (pinned at 0.2.36 on this branch; upstream 1.9.0 as of 2026-12-17 is a later, unattended bump)
- CoinGecko
- Alpha Vantage (optional backup)

## Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- Docker & Docker Compose (optional)

## Quick start

### Using Docker (Recommended)

```bash
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye
docker-compose up -d
# Frontend: http://localhost:5173
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

Celery worker and beat must be running for alert evaluation, quote refresh, portfolio marks, and daily OHLC backfill.

### Production-Style Docker Deployment (LAN/Another Device)

```bash
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye
# Set SECRET_KEY and database values in the repo-root .env
docker compose -f docker-compose.prod.yml up -d --build
# Optional UI on port 80:
# docker compose -f docker-compose.prod.yml --profile prod-ui up -d --build frontend
```

### Manual setup

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Dev can create tables on startup. Production compose runs alembic upgrade head.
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
- [QUICKSTART.md](./QUICKSTART.md)
- [RUNBOOK.md](./RUNBOOK.md)
- [TROUBLESHOOTING.md](./TROUBLESHOOTING.md)

## Environment variables

Copy `backend/.env.example` to `backend/.env`.

### Backend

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
SENDGRID_API_KEY=SG.your-sendgrid-api-key-here
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
SENDGRID_FROM_NAME=MarketEye
SENDGRID_SANDBOX_MODE=False
ALPHA_VANTAGE_API_KEY=your-api-key
COINGECKO_API_KEY=
ENVIRONMENT=development
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]
```

### SendGrid setup (email alerts and password reset)

1. Create a restricted SendGrid key with Mail Send access.
2. Set `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, and `SENDGRID_FROM_NAME`. The from-address must match a verified sender.
3. Set `FRONTEND_BASE_URL` to the SPA origin with no trailing slash. Reset links are `{FRONTEND_BASE_URL}/reset-password?token=...`.
4. Without SendGrid, forgot-password still returns the generic message. Development may log or return a reset link; production must configure SendGrid.

### Admin console

Grant admin with `UPDATE users SET is_superuser = true WHERE email = 'you@example.com';`. Sign in and open `/admin`.

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/admin/overview` | Aggregated usage |
| `GET` | `/api/v1/admin/users` | Paginated user list |
| `PATCH` | `/api/v1/admin/users/{user_id}` | Update `is_active` / `is_superuser` |
| `GET` | `/api/v1/admin/system/health` | Uptime, DB/Redis latency, cache TTLs |
| `GET` | `/api/v1/admin/stocks/usage` | Top tracked symbols |

### Frontend

```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

`VITE_WS_URL` is unused by the current SSE client; leave it for older env files.

## Project structure

```
MarketEye/
├── backend/app/api/v1/     # auth, assets, alerts, tracked, watchlists, portfolio, public, admin, notifications
├── backend/app/workers/    # alerts, market data, portfolio
├── frontend/src/pages/     # Landing, Login, Register, Dashboard, Admin, password reset
├── docker-compose.yml
└── README.md
```

## Testing

```bash
cd backend
pytest tests/test_alert_delivery_rules.py tests/test_public_api.py tests/test_market_data.py -q
```

The full backend suite still needs the SQLite UUID/JSONB compile fix before admin HTTP tests can create the schema. Frontend has `npm run lint` and `npm run build`; there is no `npm test` script.

## License

MIT. See the repository license file if present.

## Disclaimer

**MarketEye is for informational purposes only. It is not a broker and does not execute trades. Data may be delayed. This is not financial advice.**
