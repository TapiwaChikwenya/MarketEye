# MarketEye

24/7 investment watcher. Monitor stocks, ETFs, crypto, and mutual funds, then
fire price and 24-hour percent alerts over email, SMS, voice, and the in-app
stream.

MarketEye is informational only. It is not a broker and does not execute trades.

## Features

- Public landing data: trending, search, quotes, and history
- Authenticated dashboard with a warm paper UI and dark navigation
- Watchlists and a tracked-asset list (the dashboard **My Portfolio** tab lists tracked symbols)
- Portfolio HTTP API and a Celery recompute worker (no dedicated React portfolio page yet)
- Alert rules the worker evaluates today: **price above**, **price below**, **percent up (24h)**, **percent down (24h)**
- Notification channels: SendGrid email, Twilio SMS, Twilio voice, in-app SSE plus browser notifications
- Quiet hours and notification preferences on the user record
- JWT auth, password reset by email, and a superuser admin console at `/admin`
- Recharts price charts
- Redis cache, Celery beat workers, PostgreSQL

Volume, market-cap, and portfolio-level alert conditions are stored in the
schema and UI labels in older docs, but the worker does **not** evaluate them.

## Tech stack

### Backend
- FastAPI
- PostgreSQL (SQLite is used by some unit tests)
- Redis cache and Celery broker
- SQLAlchemy async ORM
- Celery workers: price refresh, alert evaluation, portfolio recompute, notification cleanup, daily history backfill
- Server-Sent Events for the alert stream (`/api/v1/notifications/stream`)

### Frontend
- React + TypeScript
- Vite
- TailwindCSS
- Framer Motion
- Recharts

### Market data
- Finnhub (primary US quotes when `FINNHUB_API_KEY` is set)
- yfinance (pinned at 0.2.36)
- Alpha Vantage (optional backup)
- CoinGecko, with CoinCap fallback
- Mutual funds via yfinance NAV

## Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- Docker and Docker Compose (optional)

## Quick start

### Docker (recommended)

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
# Optional nginx UI: docker compose -f docker-compose.prod.yml --profile prod-ui up -d --build frontend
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
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=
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

Alert mail and password-reset mail go through SendGrid, not SMTP.

1. Set `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, and `SENDGRID_FROM_NAME`.
2. Set `FRONTEND_BASE_URL` to the SPA origin with no trailing slash. Reset links are `{FRONTEND_BASE_URL}/reset-password?token=...`.
3. Without a SendGrid key, forgot-password still returns success and the server logs a demo placeholder. Configure SendGrid before relying on email in production.

### Admin console

Users with `is_superuser = true` can open `/admin`.

```sql
UPDATE users SET is_superuser = true WHERE email = 'you@example.com';
```

Admin routes live under `/api/v1/admin` and require the same Bearer JWT as the rest of the app.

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
```

The live alert path is SSE, not a browser WebSocket.

## Project structure

```
MarketEye/
├── backend/
│   ├── app/api/v1/     # auth, assets, alerts, watchlists, tracked, portfolio, notifications, admin, public
│   ├── app/services/   # market data, SendGrid/Twilio notifications, SSE
│   ├── app/workers/    # Celery tasks
│   ├── alembic/
│   └── tests/
├── frontend/src/       # pages, Recharts, SSE hook
├── docker-compose.yml
└── README.md
```

## UI

The signed-in app uses a warm paper background with a dark navigation bar.
Charts are Recharts. Dashboard search cancels in-flight public search requests
so a slower older query cannot overwrite a newer one.

## Alert conditions evaluated by the worker

- Price above threshold
- Price below threshold
- 24-hour percent up
- 24-hour percent down

## Notification channels

- Email via SendGrid
- SMS via Twilio
- Voice calls via Twilio (TwiML)
- In-app SSE and browser notifications

## Testing

```bash
cd backend
pytest
```

The frontend has no `npm test` script. Use `npm run lint` and `npm run build`.

Public history returns **503** when the provider call fails, so an empty chart
is not confused with an outage.

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md).

## License

MIT. See [LICENSE](./LICENSE).

## Disclaimer

**MarketEye is for informational purposes only. It is not a broker and does not execute trades. Data may be delayed. This is not financial advice.**
