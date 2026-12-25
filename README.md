# MarketEye

24/7 investment watcher: track stocks, ETFs, crypto, mutual funds, and indexes,
and send alerts by email, SMS, voice call, or browser push.

This README describes what the current `main` tree actually ships.

## Features

- Public landing page with live trending quotes, search, and history
- Authenticated dashboard: tracked assets, watchlists, price and 24h percent alerts
- Notification history, quiet hours, timezone, and phone number on the account
- Browser push over Server-Sent Events (`/api/v1/notifications/stream`)
- Virtual portfolio **API** (`/api/v1/portfolio`) with a Celery P&L worker
- Admin console at `/admin` for superusers
- JWT login, register, forgot-password, and reset-password
- Warm paper UI with a dark navigation shell

### Alerts that fire today

The worker evaluates:

- Price above / price below
- Percent change up / down over the stored 24h change

Creating a volume, market-cap, or portfolio-value rule is rejected so a rule
cannot sit active and never fire. Quiet hours currently use the UTC clock.

### Notification channels

- Email via SendGrid HTTP API
- SMS and voice calls via Twilio (demo-logged when Twilio is unset)
- Browser notifications via SSE plus the Notification API

### What is stored but not a full product surface

- Portfolio holdings have no React screen yet. The dashboard **My Portfolio**
  tab lists tracked symbols.
- `preferred_contact_method` is saved on the user; delivery uses the per-alert
  channel.
- `lookback_period` is stored; percent alerts use the 24h change.
- `MAX_ALERTS_PER_USER` and rate-limit settings exist in config and are not
  enforced in request handlers.
- Schema is created with SQLAlchemy `create_all` on startup. The Alembic
  folder has no revision files.

## Tech stack

### Backend
- FastAPI, SQLAlchemy async, PostgreSQL, Redis, Celery
- Market data: Finnhub when keyed, yfinance, Alpha Vantage, CoinGecko, CoinCap
- Email: SendGrid
- Real-time: SSE, not WebSockets

### Frontend
- React, TypeScript, Vite, TailwindCSS, Framer Motion, shadcn/ui
- Charts: Recharts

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
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API docs: http://localhost:8000/docs

### Production-style Docker deployment (LAN/another device)

```bash
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye
```

Create or update `.env` at the repo root:

```
SECRET_KEY=<strong-random-secret>
POSTGRES_USER=marketeye
POSTGRES_PASSWORD=change-me
POSTGRES_DB=marketeye
FINNHUB_API_KEY=<recommended>
ALPHA_VANTAGE_API_KEY=<optional>
CORS_ORIGINS=http://<server-ip>,http://localhost
VITE_API_URL=
```

```bash
docker compose -f docker-compose.prod.yml up -d --build
# Optional nginx UI on port 80:
# docker compose -f docker-compose.prod.yml --profile prod-ui up -d --build frontend
```

Local UI development: `npm run dev` → http://localhost:5173

- App (prod-ui profile): http://\<server-ip\>/
- App (local dev): http://localhost:5173
- API docs: http://\<server-ip\>/docs
- Health: http://\<server-ip\>/health

#### If another device cannot reach the site

- Use the server LAN IP (for example `http://192.168.x.x`), not `localhost`.
- Ensure host firewall allows inbound TCP `80` (and `8000` if directly testing backend).
- Confirm both devices are on the same subnet and AP client isolation is disabled.
- Verify published ports with `docker compose -f docker-compose.prod.yml ps` and `curl http://localhost/health`.
- If the app loads but API calls fail, hard refresh after rebuild.

### Manual setup

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Tables are created on API startup. Then start workers:

```bash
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
- [FEATURES.md](./FEATURES.md) — marketing inventory; prefer this README for shipped behavior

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
SENDGRID_API_KEY=SG.your-sendgrid-api-key-here
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
SENDGRID_FROM_NAME=MarketEye
SENDGRID_SANDBOX_MODE=False
ALPHA_VANTAGE_API_KEY=your-api-key
FINNHUB_API_KEY=
COINGECKO_API_KEY=
ENVIRONMENT=development
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]
```

### SendGrid setup (email alerts and password reset)

1. Create a restricted SendGrid key with Mail Send access.
2. Set `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, and `SENDGRID_FROM_NAME`.
   The from-address must match a verified sender.
3. Set `FRONTEND_BASE_URL` to the SPA origin with no trailing slash.
   Reset links are `{FRONTEND_BASE_URL}/reset-password?token=...`.
4. Without a key, forgot-password still returns success and the API logs a
   demo reset link. Configure SendGrid before relying on email in production.

### Admin console and API

Grant admin with `UPDATE users SET is_superuser = true WHERE email = 'you@example.com';`

Sign in and open `/admin`. HTTP routes live under `/api/v1/admin` and need the
same Bearer JWT as the rest of the app.

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/admin/overview` | Aggregated usage |
| `GET` | `/api/v1/admin/users` | Paginated user list |
| `PATCH` | `/api/v1/admin/users/{user_id}` | Update `is_active` / `is_superuser` |
| `GET` | `/api/v1/admin/system/health` | Uptime, DB/Redis latency, TTLs |
| `GET` | `/api/v1/admin/stocks/usage` | Top tracked symbols |

### Frontend (.env)

```env
VITE_API_URL=http://localhost:8000
```

Live alerts use SSE against the API origin. There is no `VITE_WS_URL` consumer.

## Project structure

```
MarketEye/
├── backend/
│   ├── app/
│   │   ├── api/              # API routes
│   │   ├── core/             # Settings, auth, UUID parsing
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Market data, email, SSE
│   │   ├── workers/          # Celery tasks
│   │   └── main.py
│   ├── alembic/              # Present; no revision files yet
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   └── package.json
├── docker-compose.yml
└── README.md
```

## Background jobs

Celery beat runs price refresh and alert evaluation about every 60 seconds,
portfolio recompute every 5 minutes, daily notification cleanup, and daily
OHLC backfill.

## Testing

```bash
cd backend
pytest
```

The frontend package has no `npm test` script. Use `npx tsc --noEmit` and
`npm run lint` in `frontend/` when those tools are installed.

Malformed UUID path ids return 404. A malformed JWT `sub` returns 401.

## Disclaimer

**MarketEye is for informational purposes only. It is not a broker and does not execute trades. Data may be delayed. This is not financial advice. Always verify with your broker before making investment decisions.**

## Acknowledgments

- Market data from Finnhub, Yahoo Finance, CoinGecko, CoinCap, and Alpha Vantage
- Charts by Recharts
- Icons by Lucide
