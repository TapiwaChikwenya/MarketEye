# MarketEye

**24/7 investment watcher.** Monitor stocks, ETFs, crypto, and mutual funds, then send alerts by email, SMS, voice call, or in-browser notification.

This README describes what `main` actually ships.

## Features

| Feature | What ships |
|---|---|
| Market data | yfinance, CoinGecko, optional Finnhub and Alpha Vantage, CoinCap fallback |
| Asset types | STOCK, ETF, CRYPTO, MUTUAL_FUND, INDEX |
| Alerts that evaluate | Price above/below, 24h percent up/down |
| Alerts the API rejects | Volume, market-cap, and portfolio-value rules (create returns an error) |
| Notifications | SendGrid email, Twilio SMS/call, browser `Notification` + SSE stream |
| Tracked assets | “My Portfolio” tab stores symbols and hydrates quotes, including names that are not on the trending list |
| Holdings API | `/api/v1/portfolio` exists for lots and P&L; the dashboard tab is tracked assets |
| Watchlists | Named lists of symbols |
| Auth | JWT login, register, forgot/reset password |
| Admin | `/admin` and `/api/v1/admin/*` for `is_superuser` accounts |
| Quiet hours | Per-user start/end; evaluation currently uses UTC |
| Charts | Recharts on the dashboard |
| Public landing | `/public/trending`, search, price, and history without login |
| Demo mode | Missing Twilio/SendGrid credentials log instead of sending |

## Tech stack

### Backend
- FastAPI, SQLAlchemy async, Alembic
- PostgreSQL (SQLite is used by some unit tests)
- Redis cache and Celery broker
- Celery worker + beat for quotes, alerts, and portfolio jobs
- SSE (`/api/v1/notifications/stream`) for live alert events

### Frontend
- React + TypeScript + Vite
- TailwindCSS, Framer Motion, shadcn/ui
- Recharts (`PriceChart.tsx`)
- Warm paper dashboard with a dark landing/nav

### Market data
- **yfinance** 0.2.36 — Yahoo Finance
- **CoinGecko** — crypto
- **Finnhub** / **Alpha Vantage** — optional stock backups

## Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- Docker and Docker Compose (optional)

## Quick start

### Docker (dev)

```bash
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye
docker compose up -d
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API docs: http://localhost:8000/docs

### Production-style Docker (LAN)

```bash
# Required: SECRET_KEY
# Optional: POSTGRES_*, FINNHUB_API_KEY, ALPHA_VANTAGE_API_KEY, CORS_ORIGINS, SENDGRID_*, TWILIO_*
docker compose -f docker-compose.prod.yml up -d --build
# Optional UI on port 80:
# docker compose -f docker-compose.prod.yml --profile prod-ui up -d --build frontend
```

If another device cannot reach the site, use the server LAN IP, open TCP 80 (and 8000 when testing the API directly), and hard-refresh after a rebuild.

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
```

In other terminals:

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

- [API docs](http://localhost:8000/docs)
- [Architecture](./docs/architecture.md)
- [Public market data](./docs/feature-public-market-data.md)
- [FEATURES.md](./FEATURES.md)
- [QUICKSTART.md](./QUICKSTART.md)
- [RUNBOOK.md](./RUNBOOK.md) — SendGrid apply/test notes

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

SENDGRID_API_KEY=SG.your-sendgrid-api-key-here
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
SENDGRID_FROM_NAME=MarketEye
SENDGRID_SANDBOX_MODE=False

ALPHA_VANTAGE_API_KEY=
COINGECKO_API_KEY=
FINNHUB_API_KEY=

ENVIRONMENT=development
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]
```

### SendGrid (email alerts and password reset)

1. Create a SendGrid API key with Mail Send access.
2. Set `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, and `SENDGRID_FROM_NAME`. The from-address must match a verified sender.
3. Set `FRONTEND_BASE_URL` with no trailing slash. Reset links are `{FRONTEND_BASE_URL}/reset-password?token=...`.
4. Without a real `SG.` key, forgot-password still succeeds and development responses may include `reset_link`. Production must configure SendGrid.

### Admin console

```sql
UPDATE users SET is_superuser = true WHERE email = 'you@example.com';
```

Sign in, then open `/admin`. HTTP routes live under `/api/v1/admin` and need a Bearer JWT.

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/admin/overview` | Usage totals |
| `GET` | `/api/v1/admin/users` | Paginated users |
| `PATCH` | `/api/v1/admin/users/{user_id}` | `is_active` / `is_superuser` |
| `GET` | `/api/v1/admin/system/health` | DB/Redis latency |
| `GET` | `/api/v1/admin/stocks/usage` | Top tracked symbols |

Deactivated users cannot open the SSE alert stream.

### Frontend `.env`

```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

Live alerts use SSE, not a WebSocket route. `VITE_WS_URL` is unused by the current dashboard.

## Project structure

```
MarketEye/
├── backend/app/          # FastAPI, workers, services
├── backend/alembic/
├── backend/tests/
├── frontend/src/
├── docker-compose.yml
├── docker-compose.prod.yml
└── README.md
```

## UI

The dashboard uses a warm paper field with ink text. The landing page keeps a dark hero. Charts are Recharts. Class names such as `cyber-grid-bg` remain in CSS; they no longer describe a neon cyberpunk theme.

## Alert conditions that fire

- Price above / below a threshold
- 24h percent change up / down

Create rejects volume, market-cap, and portfolio-value conditions so a rule cannot sit active and never fire.

## Notification channels

- Email via SendGrid
- SMS via Twilio
- Voice call via Twilio
- Browser notification via the SSE stream (`useAlertStream`)

## Testing

```bash
cd backend
pytest tests/test_market_data.py tests/test_public_api.py tests/test_alert_delivery_rules.py tests/test_sendgrid_integration.py tests/test_alert_email_notifications.py -q

cd frontend
npm run lint
npm run build
```

Admin HTTP tests that create the `users` table still need the SQLite UUID compile fix before they pass on the in-memory test database.

## License

MIT — see [LICENSE](./LICENSE).

## Disclaimer

MarketEye is for informational purposes only. It is not a broker and does not execute trades. Data may be delayed. This is not financial advice.

## Acknowledgments

- Market data from Yahoo Finance, CoinGecko, Finnhub, Alpha Vantage, and CoinCap
- Charts by Recharts
- Icons by Lucide
