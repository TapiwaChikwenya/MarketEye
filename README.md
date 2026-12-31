# MarketEye

Self-hosted market watcher: quotes, price and percent-change alerts, tracked symbols, watchlists, and a virtual portfolio API.

## Features that ship

| Feature | What ships |
|---|---|
| Auth | Register, login, JWT access tokens, forgot/reset password |
| Public landing | Trending quotes and search without signing in. `/api/v1/public/market-stats` returns **illustrative sample figures**, labeled as such on the landing page |
| Dashboard | Trending tiles, search, **Tracked assets** tab, alerts, notification settings |
| Charts | Recharts price history (`frontend/src/components/PriceChart.tsx`) |
| Alerts | Create/evaluate **price above/below** and **percent change up/down**. Volume, market-cap, and portfolio conditions are rejected at create time until the worker evaluates them |
| Repeat rules | One-time, once per day, once per hour, unlimited |
| Quiet hours | Stored on the user (`quiet_hours_enabled`, start, end, `time_zone`) |
| Notifications | Email via **SendGrid HTTP API**, SMS and voice via Twilio, in-app push, live **SSE** stream at `/api/v1/notifications/stream` |
| Tracked assets | Per-user symbol list used by the dashboard |
| Watchlists | Named lists of catalog assets |
| Portfolio API | `/api/v1/portfolio` holdings and a 5-minute Celery recompute. The dashboard tab labeled Tracked assets is the tracked-symbol list, not the holdings book |
| Admin | `/admin` UI and `/api/v1/admin/*` for superusers |
| Workers | Celery beat: price refresh for assets in use (alerts, watchlists, holdings, tracked symbols), alert evaluation, portfolio update |
| Market data | yfinance 0.2.36, CoinGecko, optional Finnhub / Alpha Vantage / CoinCap |

Phone and email verification flags exist on the user record. Changing `phone_number` clears `phone_verified`. There is no verification challenge flow yet, so SMS/CALL currently send to the saved number when Twilio is configured.

`MAX_ALERTS_PER_USER` and rate-limit settings exist in config; enforcement of those caps is incomplete on this branch.

## Tech stack

**Backend:** FastAPI, PostgreSQL, Redis, SQLAlchemy async, Celery, SSE  
**Frontend:** React, TypeScript, Vite, TailwindCSS, Framer Motion, shadcn/ui, Recharts  
**Email:** SendGrid (`SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, `SENDGRID_FROM_NAME`)

## Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- Docker and Docker Compose (optional)

## Quick start

```bash
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye
docker-compose up -d
# Frontend: http://localhost:5173
# Backend:  http://localhost:8000
# Docs:     http://localhost:8000/docs
```

Copy `backend/.env.example` to `backend/.env`. Required: `DATABASE_URL`, `DATABASE_URL_SYNC`, `SECRET_KEY`. Email needs a real SendGrid key. SMS/calls need Twilio.

### Frontend

```env
VITE_API_URL=http://localhost:8000
```

Live alerts use SSE, not a WebSocket URL.

## HTTP API (`/api/v1`)

| Area | Prefix | Notes |
|---|---|---|
| Public | `/public` | trending, search, quotes, history, illustrative market-stats |
| Auth | `/auth` | register, login, forgot-password, reset-password |
| Users | `/users/me` | profile, quiet hours, contact method |
| Assets | `/assets` | search and quotes |
| Watchlists | `/watchlists` | CRUD |
| Alerts | `/alerts` | price and percent-change rules |
| Portfolio | `/portfolio` | holdings API |
| Tracked | `/tracked` | tracked symbols |
| Notifications | `/notifications` | history, summary, SSE stream |
| Admin | `/admin` | superuser only |

## UI

Warm paper background with a dark nav and marketing hero. Dashboard routes: `/`, `/login`, `/register`, `/forgot-password`, `/reset-password`, `/dashboard`, `/admin`.

## Testing

```bash
cd backend
pytest

cd frontend
npx tsc --noEmit
npm run build
```

There is no `npm test` script. Some admin/password tests need the SQLite UUID schema fixture that is not on `main` yet.

## Docs

- [FEATURES.md](FEATURES.md)
- [docs/architecture.md](docs/architecture.md)
- [docs/feature-public-market-data.md](docs/feature-public-market-data.md)
- [QUICKSTART.md](QUICKSTART.md)
- [RUNBOOK.md](RUNBOOK.md)
- [SETUP_GUIDE.md](SETUP_GUIDE.md)
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md)

## Disclaimer

MarketEye is informational only. It is not a broker and does not execute trades. Data may be delayed. This is not financial advice.
