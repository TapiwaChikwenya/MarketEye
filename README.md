# MarketEye

**24/7 Investment Watcher** — monitor stocks, ETFs, crypto, and mutual funds, then fire price and percent-change alerts by email, SMS, voice call, or in-app push.

## Features

- Market monitoring for stocks, ETFs, crypto, mutual funds, and indexes
- Alerts the worker actually evaluates: price above/below and percent change up/down
- Volume, market-cap, and portfolio conditions are stored by older clients and rejected at create time until the worker evaluates them
- Notification channels: SendGrid email, Twilio SMS, Twilio voice, and in-app push over Server-Sent Events
- Watchlists and a tracked-asset list on the dashboard
- Portfolio REST API and a Celery worker that revalues holdings (no portfolio page in the React UI yet)
- JWT authentication, password reset, quiet hours, and an admin console for superusers
- Public landing data: trending, search, quotes, and history
- Warm paper UI with a dark nav; charts use Recharts

## Tech stack

### Backend
- **FastAPI** — HTTP API under `/api/v1`
- **PostgreSQL** — users, assets, alerts, watchlists, portfolio, daily price history
- **Redis** — quote cache and Celery broker
- **SQLAlchemy** — ORM with async sessions
- **Celery** — market-data refresh, alert evaluation, portfolio recompute
- **SSE** — `/api/v1/notifications/stream` for live alert events

### Frontend
- **React + TypeScript + Vite**
- **TailwindCSS**, **Framer Motion**, Radix-based UI primitives
- **Recharts** — price charts from `/api/v1/public/history`

### Market data
- **Finnhub** — optional primary US quotes
- **yfinance** — Yahoo Finance fallback (pinned at 0.2.36)
- **Alpha Vantage** — optional backup
- **CoinGecko** / **CoinCap** — crypto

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

### Production-Style Docker Deployment (LAN/Another Device)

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
#   SENDGRID_API_KEY=<required for email delivery>
#   CORS_ORIGINS=http://<server-ip>,http://localhost
#   VITE_API_URL=   # leave empty to auto-use current host

docker compose -f docker-compose.prod.yml up -d --build
# Optional nginx UI: docker compose -f docker-compose.prod.yml --profile prod-ui up -d --build frontend
```

#### If another device cannot reach the site

- Use the server LAN IP (for example `http://192.168.x.x`), not `localhost`.
- Ensure host firewall allows inbound TCP `80` (and `8000` if directly testing backend).
- Confirm both devices are on the same subnet and AP client isolation is disabled.
- Verify published ports with `docker compose -f docker-compose.prod.yml ps` and `curl http://localhost/health`.

### Manual setup

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

In other terminals:

```bash
celery -A app.celery_app worker --loglevel=info
celery -A app.celery_app beat --loglevel=info
```

On startup the API also runs `Base.metadata.create_all` and upgrades the
`price_history` unique key to `(symbol, asset_type, date)` on PostgreSQL.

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
- [FEATURES.md](./FEATURES.md) — shipped vs not-yet-evaluated product surface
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

SENDGRID_API_KEY=SG.your-sendgrid-api-key-here
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
SENDGRID_FROM_NAME=MarketEye
SENDGRID_SANDBOX_MODE=False

FINNHUB_API_KEY=
ALPHA_VANTAGE_API_KEY=
COINGECKO_API_KEY=

ENVIRONMENT=development
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]
```

### SendGrid setup (email alerts and password reset)

1. Create a SendGrid API key with Mail Send permission.
2. Verify `SENDGRID_FROM_EMAIL` as a sender.
3. Set `FRONTEND_BASE_URL` to the SPA origin with no trailing slash. Reset links are `{FRONTEND_BASE_URL}/reset-password?token=...`.
4. Without `SENDGRID_API_KEY`, forgot-password and email alerts stay in demo mode and are logged instead of delivered.

### Admin console and API

Access is limited to users with **`is_superuser = true`**.

```sql
UPDATE users SET is_superuser = true WHERE email = 'you@example.com';
```

Sign in, then open **`/admin`**. HTTP routes live under **`/api/v1/admin`** and need a Bearer JWT from `POST /api/v1/auth/login`.

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/admin/overview` | Aggregated usage |
| `GET` | `/api/v1/admin/users` | Paginated user list |
| `PATCH` | `/api/v1/admin/users/{user_id}` | Update `is_active` / `is_superuser` |
| `GET` | `/api/v1/admin/system/health` | Uptime, DB/Redis latency, cache TTLs |
| `GET` | `/api/v1/admin/stocks/usage` | Top tracked symbols |

### Frontend (.env)

```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

`VITE_WS_URL` is unused. Live alerts use SSE against `VITE_API_URL`.

## Project structure

```
MarketEye/
├── backend/
│   ├── app/
│   │   ├── api/v1/           # auth, assets, alerts, tracked, watchlists, portfolio, public, notifications, admin
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/         # market data, SendGrid/Twilio notifications, SSE
│   │   ├── workers/
│   │   └── main.py
│   ├── alembic/
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # AssetTile, PriceChart, Navbar
│   │   ├── pages/            # Landing, Login, Register, Dashboard, Admin, password reset
│   │   ├── hooks/            # notifications + SSE alert stream
│   │   └── services/
│   └── package.json
├── docker-compose.yml
├── docker-compose.prod.yml
└── README.md
```

## UI

The signed-in app uses a warm paper background, sapphire primary actions, and a dark navigation shell. Price charts are Recharts area charts. The dashboard **My Portfolio** tab lists tracked symbols, not `/api/v1/portfolio` holdings.

Tracked symbols that are missing from the trending payload are quoted from `/api/v1/public/asset/{symbol}/price`.

## Alert conditions

Evaluated every worker pass:

- Price above / below a threshold
- Percent change up / down

Accepted by older docs and clients, rejected at create time until implemented:

- Volume spikes
- Market-cap thresholds
- Portfolio-level alerts

Repeat behaviors: one-time, hourly, daily, unlimited. Quiet hours are stored on the user record. `MAX_NOTIFICATIONS_PER_DAY` caps sends. `MAX_ALERTS_PER_USER` is configured and not yet enforced at create time.

## Notification channels

- Email via SendGrid
- SMS via Twilio
- Voice calls via Twilio
- In-app push via SSE (`PUSH`)
- `MULTI` sends email and push

## Portfolio API

- Create a virtual portfolio and holdings
- Celery recomputes value and P&L
- No React portfolio page ships yet

## Testing

```bash
cd backend
pytest

cd frontend
npx tsc --noEmit
npm run build
```

The frontend has no `npm test` script.

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md).

## License

MIT — see [LICENSE](./LICENSE).

## Disclaimer

**MarketEye is for informational purposes only. It is not a broker and does not execute trades. Data may be delayed. This is not financial advice. Always verify with your broker before making investment decisions.**

## Acknowledgments

- Market data from Finnhub, Yahoo Finance, Alpha Vantage, CoinGecko, and CoinCap
- Charts by Recharts
- Icons by Lucide
