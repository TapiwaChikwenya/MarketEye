# MarketEye

Self-hosted investment watcher: track stocks, ETFs, crypto, and mutual funds, then send alerts by email, SMS, voice call, or in-app push.

MarketEye is informational only. It is not a broker and does not execute trades. Data may be delayed. This is not financial advice.

## Features

| Feature | What ships |
|---|---|
| Market data | Stocks, ETFs, crypto, mutual funds via Finnhub, yfinance, Alpha Vantage, CoinGecko, CoinCap |
| Public landing | Trending, search, history, and sample market stats without signing in |
| Auth | JWT register/login, forgot-password and reset-password email |
| Tracked assets | Per-user tracked symbol list on the dashboard |
| Watchlists | Create lists and add or remove assets |
| Alerts | Price above/below and 24h percent up/down. Volume, market-cap, and portfolio rules are rejected at create |
| Notifications | Email via SendGrid, SMS and voice via Twilio, in-app push over SSE plus browser notifications |
| Quiet hours | Optional do-not-disturb window with per-alert override. Worker currently uses UTC wall clock |
| Portfolio API | Virtual holdings, cost basis, and a 5-minute P&L job. The dashboard lists tracked symbols; holdings UI is API-only |
| Charts | Recharts price history on the dashboard |
| Admin | Superuser console at `/admin` and `/api/v1/admin/*` |
| UI | Warm paper dashboard with a dark nav shell |

## Tech stack

- Backend: FastAPI, PostgreSQL, Redis, SQLAlchemy async, Celery
- Frontend: React, TypeScript, Vite, TailwindCSS, Recharts
- Real-time alerts: Server-Sent Events at `/api/v1/notifications/stream`

## Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- Docker and Docker Compose (optional)

## Quick start

### Docker (development)

```bash
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye
docker compose up -d
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API docs: http://localhost:8000/docs
- Host Postgres is published on **5433**, Redis on **6380**

### Production-style Docker

```bash
# Root .env needs SECRET_KEY. Optional: POSTGRES_*, FINNHUB_API_KEY, CORS_ORIGINS, VITE_API_URL
docker compose -f docker-compose.prod.yml up -d --build
# Optional nginx UI on port 80:
# docker compose -f docker-compose.prod.yml --profile prod-ui up -d --build frontend
```

If another device cannot reach the site, use the server LAN IP, open firewall ports 80 and 8000, and hard-refresh after a rebuild.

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

`backend/.gitignore` currently ignores `alembic/versions/*.py`. If that directory is empty, the API also creates tables on startup in development.

Frontend:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

## Pages

| Path | Purpose |
|---|---|
| `/` | Public landing |
| `/login`, `/register` | Auth |
| `/forgot-password`, `/reset-password` | Password reset |
| `/dashboard` | Tracked assets, alerts, charts, settings |
| `/admin` | Superuser console |

## HTTP API (`/api/v1`)

Public: `GET /public/trending`, `/public/history`, `/public/search`, `/public/market-stats`, `/public/asset/{symbol}/history`, `/public/asset/{symbol}/price`

Auth: `POST /auth/register`, `/auth/login`, `/auth/forgot-password`, `/auth/reset-password`

Users: `GET|PUT /users/me`

Assets: `GET /assets/search`, `GET /assets/{id}`, `GET /assets/{id}/price`, `GET /assets/{id}/history`, `POST /assets/`

Watchlists: CRUD under `/watchlists`

Alerts: CRUD under `/alerts`

Portfolio: `GET /portfolio/`, `POST /portfolio/holdings`, `DELETE /portfolio/holdings/{id}`

Tracked: `GET|POST /tracked/`, `DELETE /tracked/{symbol}`, `POST /tracked/sync`

Notifications: `GET /notifications/`, `/notifications/summary`, `GET /notifications/stream?token=`, `POST /notifications/test`

Admin: `/admin/overview`, `/admin/users`, `PATCH /admin/users/{id}`, `/admin/system/health`, `/admin/stocks/usage`

Root: `GET /`, `GET /health`, `GET /docs`, `GET /redoc`

## Environment

Copy `backend/.env.example`. Main keys:

- Database: `DATABASE_URL`, `DATABASE_URL_SYNC`
- Redis: `REDIS_URL`
- JWT: `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`
- Reset: `PASSWORD_RESET_TOKEN_EXPIRE_MINUTES`, `FRONTEND_BASE_URL`
- Twilio: `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER`
- SendGrid: `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, `SENDGRID_FROM_NAME`, `SENDGRID_SANDBOX_MODE`
- Market data: `FINNHUB_API_KEY`, `ALPHA_VANTAGE_API_KEY`, `COINGECKO_API_KEY`
- App: `ENVIRONMENT`, `DEBUG`, `CORS_ORIGINS`, `API_V1_PREFIX`
- Alerts: `ALERT_CHECK_INTERVAL_SECONDS`, `MAX_ALERTS_PER_USER`, `MAX_NOTIFICATIONS_PER_DAY`

Frontend: `VITE_API_URL`. Leave it empty on LAN so the browser uses the current host.

### Email (SendGrid)

Password-reset and alert email use the SendGrid HTTP API, not SMTP. Set `SENDGRID_API_KEY` and a verified `SENDGRID_FROM_EMAIL`. Set `FRONTEND_BASE_URL` to the SPA origin with no trailing slash. Without SendGrid, forgot-password still returns a generic message and the server logs a placeholder.

### Admin console

```sql
UPDATE users SET is_superuser = true WHERE email = 'you@example.com';
```

Sign in, then open `/admin`. Admin HTTP routes require a Bearer JWT and `is_superuser`.

## Project structure

```
MarketEye/
├── backend/
│   ├── app/api, core, models, schemas, services, workers
│   ├── alembic/
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/pages, components, hooks, services
│   └── package.json
├── docker-compose.yml
├── docker-compose.prod.yml
└── README.md
```

## Testing

```bash
cd backend
pytest

cd frontend
npm run lint
npm run build
```

The frontend has no `npm test` script.

## Docs

- [FEATURES.md](./FEATURES.md)
- [docs/architecture.md](./docs/architecture.md)
- [docs/feature-public-market-data.md](./docs/feature-public-market-data.md)
- [QUICKSTART.md](./QUICKSTART.md)
- Interactive OpenAPI: http://localhost:8000/docs

## License

MIT — see [LICENSE](./LICENSE).

## Disclaimer

MarketEye is for informational purposes only. It is not a broker and does not execute trades. Data may be delayed. This is not financial advice.
