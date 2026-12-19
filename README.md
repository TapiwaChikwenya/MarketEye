# MarketEye

**24/7 investment watcher.** Track stocks, ETFs, crypto, and mutual funds, and
send alerts by email, SMS, voice call, or in-app push.

This README describes what `main` actually ships. Older notes that mention SMTP,
cyberpunk styling, Lightweight Charts, or WebSockets are out of date.

## Features

| Feature | What ships |
|---|---|
| Market monitoring | Stocks, ETFs, crypto, mutual funds, indexes |
| Alerts | Price above/below and 24h percent up/down. Volume, market-cap, and portfolio rules are rejected at create time because the worker does not evaluate them |
| Notifications | Email via SendGrid, SMS and voice via Twilio, in-app push over SSE |
| Portfolio | Holdings with P&L. Quantity must be greater than zero; cost basis cannot be negative |
| Auth | JWT login. Access tokens carry a password fingerprint, so a reset invalidates earlier sessions. Registration requires a password of at least 8 characters |
| Quiet hours | Stored per account. The worker currently compares them in UTC |
| Charts | Recharts area charts on the public history endpoint |
| UI | Warm paper background with a dark nav shell |
| Admin | `/admin` for superusers: users, health, tracked-symbol usage |

## Tech stack

### Backend
- **FastAPI**
- **PostgreSQL**
- **Redis**
- **SQLAlchemy** (async)
- **Celery** workers and beat
- **SSE** for the alert stream (`GET /api/v1/notifications/stream`)

### Frontend
- **React + TypeScript**
- **Vite**
- **TailwindCSS**
- **Framer Motion**
- **shadcn/ui**
- **Recharts** for price charts

### Market data
- **yfinance 0.2.36** — Yahoo Finance (stocks, ETFs, mutual-fund NAV, history)
- **Finnhub** — primary stock quotes when `FINNHUB_API_KEY` is set
- **CoinGecko** — cryptocurrency data
- **Alpha Vantage** — backup market data

yfinance 1.9.0 was published on 2026-12-17. This repo stays on 0.2.36 until a
deliberate upgrade; the 1.x line is a different API surface.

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

### Production-style Docker deployment (LAN/another device)

```bash
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye

# Create/Update .env at repo root
# Required:
#   SECRET_KEY=<strong-random-secret>
# Optional:
#   POSTGRES_USER=marketeye
#   POSTGRES_PASSWORD=change-me
#   POSTGRES_DB=marketeye
#   FINNHUB_API_KEY=<recommended>
#   ALPHA_VANTAGE_API_KEY=<optional>
#   CORS_ORIGINS=http://<server-ip>,http://localhost
#   VITE_API_URL=   # leave empty to auto-use current host

docker compose -f docker-compose.prod.yml up -d --build

# Optional: nginx static UI on port 80 only (does not use :5173)
# docker compose -f docker-compose.prod.yml --profile prod-ui up -d --build frontend

# Local UI development (live reload): npm run dev → http://localhost:5173

# App (prod-ui profile): http://<server-ip>/
# App (local dev):       http://localhost:5173
# API docs: http://<server-ip>/docs
# Health:   http://<server-ip>/health
```

#### If another device cannot reach the site

- Use the server LAN IP (for example `http://192.168.x.x`), not `localhost`.
- Ensure host firewall allows inbound TCP `80` (and `8000` if directly testing backend).
- Confirm both devices are on the same subnet and AP client isolation is disabled.
- Verify published ports are listening:
  - `docker compose -f docker-compose.prod.yml ps`
  - `curl http://localhost/health`
- If app loads but API calls fail in browser, hard refresh after rebuild (`Ctrl/Cmd+Shift+R`) to clear old frontend bundle.

### Manual setup

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your configuration
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

In another terminal, start the Celery worker and beat scheduler:

```bash
celery -A app.celery_app worker --loglevel=info
celery -A app.celery_app beat --loglevel=info
```

On startup the API also runs `Base.metadata.create_all`, so a fresh database
gets tables even before Alembic. Prefer Alembic for production schema changes.

#### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

## Documentation

- [API Documentation](http://localhost:8000/docs) — Interactive OpenAPI docs
- [Architecture Guide](./docs/architecture.md) — system topology, flows, and operations
- [Public Market Data Feature](./docs/feature-public-market-data.md) — landing/demo data paths and safeguards
- [FEATURES.md](./FEATURES.md) — feature catalog
- [RUNBOOK.md](./RUNBOOK.md) — SendGrid and operations

## Environment variables

Copy `backend/.env.example` to `backend/.env` and adjust values.

### Backend (.env)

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

# Email (SendGrid HTTP API)
SENDGRID_API_KEY=SG.your-sendgrid-api-key-here
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
SENDGRID_FROM_NAME=MarketEye
SENDGRID_SANDBOX_MODE=False

ALPHA_VANTAGE_API_KEY=your-api-key
COINGECKO_API_KEY=
FINNHUB_API_KEY=

ENVIRONMENT=development
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]
MAX_ALERTS_PER_USER=100
MAX_NOTIFICATIONS_PER_DAY=50
```

### SendGrid setup (email alerts and password reset)

Email uses the **SendGrid HTTP API**, not SMTP.

1. Create a restricted API key with Mail Send access.
2. Set `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, and `SENDGRID_FROM_NAME`.
   The from-address must match a verified sender.
3. Set `FRONTEND_BASE_URL` to the SPA origin with no trailing slash. Reset
   links are `{FRONTEND_BASE_URL}/reset-password?token=...`.
4. Without a real SendGrid key, forgot-password still returns a generic
   message. In development the JSON body can include `reset_link`. Demo
   notification sends are a separate path from production delivery.

See [RUNBOOK.md](./RUNBOOK.md) for container env wiring.

### Admin console and API

Access is limited to users with **`is_superuser = true`**.

```sql
UPDATE users SET is_superuser = true WHERE email = 'you@example.com';
```

**Web UI:** sign in, then open **`/admin`**.

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/admin/overview` | Aggregated usage |
| `GET` | `/api/v1/admin/users` | Paginated user list |
| `PATCH` | `/api/v1/admin/users/{user_id}` | Update `is_active` / `is_superuser` |
| `GET` | `/api/v1/admin/system/health` | Uptime, DB/Redis latency, TTLs |
| `GET` | `/api/v1/admin/stocks/usage` | Top tracked symbols |

A deactivated account cannot log in. Existing access tokens, including the
SSE stream, are rejected once the password fingerprint or `is_active` check
fails.

### Frontend (.env)

```env
VITE_API_URL=http://localhost:8000
```

The live alert stream uses SSE, not a WebSocket URL.

## Project structure

```
MarketEye/
├── backend/
│   ├── app/
│   │   ├── api/              # API routes
│   │   ├── core/             # Core configuration
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Business logic
│   │   ├── workers/          # Celery tasks
│   │   └── main.py           # FastAPI app
│   ├── alembic/              # Database migrations
│   ├── tests/                # Backend tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── pages/            # Page components
│   │   ├── hooks/            # Custom hooks
│   │   ├── lib/              # Utilities
│   │   ├── services/         # API services
│   │   └── App.tsx
│   └── package.json
├── docker-compose.yml
└── README.md
```

## UI

The app uses a warm paper field, ink text, and a dark nav/hero shell. Accent
color is sapphire. Price charts are Recharts area charts.

## Key features

### Alert conditions
- Price above / below a threshold
- 24h percent change up / down

Volume, market-cap, portfolio-value, and custom-indicator alerts are not
evaluated. Create returns 400 for those condition types.

### Notification channels
- Email via SendGrid
- SMS via Twilio
- Voice calls via Twilio
- In-app push via SSE

### Portfolio analytics
- Holdings and P&L
- Top gainers/losers on the landing summary

## Testing

```bash
cd backend
pytest
```

The frontend package has `lint`, `dev`, and `build`. It does not ship an
`npm test` script.

Admin HTTP tests that create the `users` table still fail on SQLite UUID
compilation until that schema adapter lands.

## Disclaimer

**MarketEye is for informational purposes only. It is not a broker and does not execute trades. Data may be delayed. This is not financial advice. Always verify with your broker before making investment decisions.**

## Acknowledgments

- Market data powered by Yahoo Finance, CoinGecko, Finnhub, and Alpha Vantage
- Charts by Recharts
- Icons by Lucide
