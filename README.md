# MarketEye 📈

**24/7 Investment Watcher** — catalog quotes, watchlists, a virtual portfolio, and alerts. This page lists what the current tree evaluates. Schema values that the API rejects are called out so they are not treated as live alerts.

## 🚀 Features

- 📊 Catalog quotes for stocks, ETFs, crypto, mutual funds, and indexes. A Celery job refreshes prices about once a minute. The landing page can show public trending, search, history, and market stats without a login (`/api/v1/public`).
- 🔔 Alerts the worker evaluates: price above, price below, and 24-hour percent up or down (`change_percent_24h`). Create rejects volume, market-cap, and portfolio conditions. `lookback_period` is stored and not read.
- 📱 Email via the SendGrid HTTP API, SMS and voice via Twilio, an in-app Server-Sent Events stream, and an optional browser notification while the dashboard tab is open. There is no background Web Push subscription.
- 💼 One virtual portfolio per user. Holdings are manual. P&L is recalculated about every five minutes from the catalog price. A holding whose asset has no current price is left out of that total.
- 🎨 Warm paper background, DM Sans, dark navigation shell. History chart is Recharts. No indicator overlays.
- 🔒 JWT login and registration, bcrypt passwords, forgot-password through SendGrid.
- 🌙 Quiet hours compared with the UTC clock. A per-alert override skips that window. Repeat is one-time, once an hour, once a day, or unlimited.
- 🛡️ Superuser admin at `/admin` (overview, users, health, top symbols). `is_superuser` is set in the database.

`subscription_tier` is stored and an admin can set it. The API does not enforce tier limits. `MAX_ALERTS_PER_USER` and the rate-limit settings are configuration only. `MAX_NOTIFICATIONS_PER_DAY` (default 50) counts notification rows with status sent in the last 24 hours. There is no email or phone verification and no refresh-token endpoint.

## 🛠️ Tech Stack

### Backend
- **FastAPI** - HTTP API
- **PostgreSQL** - database (asyncpg + SQLAlchemy)
- **Redis** - Celery broker
- **Celery** - price refresh, alert evaluation, portfolio math, notification cleanup
- **Server-Sent Events** - `/api/v1/notifications/stream` (the access token is still a query parameter on this branch)

### Frontend
- **React + TypeScript**
- **Vite**
- **TailwindCSS**
- **Framer Motion**
- **Recharts** - price history (Lightweight Charts is a dependency and is not imported by the UI)

### Market Data
- **Finnhub** - equity quotes when `FINNHUB_API_KEY` is set
- **yfinance** - Yahoo Finance
- **CoinGecko** and **CoinCap** - crypto
- **Alpha Vantage** - backup quotes

## 📋 Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- Docker & Docker Compose (optional)

## 🚀 Quick Start

### Using Docker (Recommended)

```bash
# Clone the repository
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye

# Start all services
docker-compose up -d

# Access the application
# Frontend: http://localhost:5173
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Production-Style Docker Deployment (LAN/Another Device)

```bash
# 1) Clone
git clone https://github.com/TapiwaChikwenya/MarketEye.git
cd MarketEye

# 2) Create/Update .env at repo root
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

# 3) Build and start production stack (API + workers; no UI on :5173)
docker compose -f docker-compose.prod.yml up -d --build

# Optional: nginx static UI on port 80 only (does not use :5173)
# docker compose -f docker-compose.prod.yml --profile prod-ui up -d --build frontend

# Local UI development (live reload): npm run dev → http://localhost:5173

# 4) Access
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

### Manual Setup

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration

# Run database migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# In another terminal, start Celery worker
celery -A app.celery_app worker --loglevel=info

# Start Celery beat scheduler
celery -A app.celery_app beat --loglevel=info
```

#### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration

# Start development server
npm run dev
```

## 📚 Documentation

- [API Documentation](http://localhost:8000/docs) - Interactive OpenAPI docs
- [Architecture Guide](./docs/architecture.md) - system topology, flows, and operations
- [Public Market Data Feature](./docs/feature-public-market-data.md) - landing/demo data paths and safeguards

## 🔐 Environment Variables

Copy `backend/.env.example` to `backend/.env` and adjust values. The snippets below highlight the most important groups.

### Backend (.env)

```env
# Database (async + sync URLs for tooling)
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/marketeye
DATABASE_URL_SYNC=postgresql://user:password@localhost:5432/marketeye

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# Password reset emails (links point to your SPA)
PASSWORD_RESET_TOKEN_EXPIRE_MINUTES=60
FRONTEND_BASE_URL=http://localhost:5173

# Twilio (SMS/Calls)
TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_PHONE_NUMBER=your-twilio-number

# Email (SendGrid HTTP API) — see [SendGrid setup](#sendgrid-setup-email-alerts--password-reset)
SENDGRID_API_KEY=
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
SENDGRID_FROM_NAME=MarketEye
SENDGRID_SANDBOX_MODE=false

# Market Data APIs (optional)
ALPHA_VANTAGE_API_KEY=your-api-key
COINGECKO_API_KEY=

# Application
ENVIRONMENT=development
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]
```

### SendGrid setup (email alerts & password reset)

Transactional email uses SendGrid's HTTP API (`NotificationService.send_email`). The app does not open an SMTP connection. `backend/.env.example` lists `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, `SENDGRID_FROM_NAME`, and `SENDGRID_SANDBOX_MODE`.

1. Create a SendGrid API key with Mail Send and a verified sender. `SENDGRID_FROM_EMAIL` must match that sender.
2. Set `FRONTEND_BASE_URL` to the origin users type in the browser, with no trailing slash. Reset links are `{FRONTEND_BASE_URL}/reset-password?token=...`.
3. `SENDGRID_SANDBOX_MODE=true` accepts the request and does not deliver. Use it only for a smoke test.
4. With no API key, `send_email` logs a demo line and returns status `sent`. The alert worker treats that status as delivery, so a one-time alert is marked triggered. Set a real key before relying on email.

### Admin console and API

Access is limited to users with **`is_superuser = true`** in the database (the `users` table).

**Grant admin access (PostgreSQL example):**

```sql
UPDATE users SET is_superuser = true WHERE email = 'you@example.com';
```

**Web UI:** sign in, then open **`/admin`** (for example `http://localhost:5173/admin` in local dev). The navbar shows an **Admin** link when your account is a superuser. Non-admin users are redirected away from `/admin`.

**HTTP API:** all routes are under **`/api/v1/admin`** and require a **Bearer JWT** from `POST /api/v1/auth/login` (same token as the rest of the app). Examples:

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/admin/overview` | Aggregated usage (users, alerts, tracked assets, cache hit/miss, etc.) |
| `GET` | `/api/v1/admin/users` | Paginated user list (`skip`, `limit` query params) |
| `PATCH` | `/api/v1/admin/users/{user_id}` | Update `is_active` / `is_superuser` |
| `GET` | `/api/v1/admin/system/health` | Uptime, DB/Redis latency, configured TTLs |
| `GET` | `/api/v1/admin/stocks/usage` | Top tracked symbols |

Interactive documentation: **[`/docs`](http://localhost:8000/docs)** (Swagger UI) — expand the **Admin** tag. In production, replace the host with your deployed API origin.

### Frontend (.env)

```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

## 🏗️ Project Structure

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
│   ├── public/
│   └── package.json
├── docker-compose.yml
└── README.md
```

## 🎨 UI Preview

The signed-in app uses a warm paper background, ink text, and a dark navigation bar (`frontend/src/index.css`). Motion is Framer Motion. The price chart is Recharts.

## 📱 Key Features

### Alert conditions the worker evaluates
- Price above or below a threshold
- 24-hour percent up or down, compared with `change_percent_24h`
- Repeat: one-time (disarmed only after a send the worker marks delivered), once an hour, once a day, or unlimited
- Quiet hours on the UTC clock, with a per-alert override

Volume, market-cap, and portfolio-value conditions exist on the enum. `POST /api/v1/alerts/` returns 400 for them. The dashboard create form only offers the four evaluated conditions.

On Postgres, `evaluate_all_alerts` takes `pg_advisory_xact_lock` for the whole pass so two workers cannot both pass the daily cap before either commits. SQLite (the unit-test database) does not take that lock.

### Notification channels
- Email via SendGrid
- SMS via Twilio
- Voice via Twilio. The spoken text is XML-escaped and capped at 500 characters, so a name such as `AT&T` or a custom message containing `<` cannot break the `<Say>` verb
- In-app stream (Server-Sent Events) plus an optional browser `Notification` while this tab is open

### Portfolio
- Manual holdings and cost basis
- Totals refreshed about every five minutes
- A holding with no catalog price is skipped for that pass

### HTTP surface
| Prefix | Role |
|---|---|
| `/health` | Process check |
| `/api/v1/public` | Trending, search, history, market stats |
| `/api/v1/auth` | Register, login, forgot-password, reset |
| `/api/v1/users` | Current user |
| `/api/v1/assets` | Catalog |
| `/api/v1/watchlists` | Named lists |
| `/api/v1/alerts` | Rules |
| `/api/v1/portfolio` | Holdings |
| `/api/v1/tracked` | Tracked symbols |
| `/api/v1/notifications` | Log and alert stream |
| `/api/v1/admin` | Superuser overview |

Interactive docs: `/docs`.

### Background schedule (Celery beat, UTC)
- Every 60 seconds: refresh catalog prices, then evaluate alerts
- Every 5 minutes: portfolio totals
- 00:00 UTC: delete notification logs older than 30 days
- 22:30 UTC: backfill daily OHLCV

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

## 🤝 Contributing

Contributions are welcome! Please read our [Contributing Guide](./CONTRIBUTING.md) for details.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](./LICENSE) file for details.

## ⚠️ Disclaimer

**MarketEye is for informational purposes only. It is not a broker and does not execute trades. Data may be delayed. This is not financial advice. Always verify with your broker before making investment decisions.**

## 🙏 Acknowledgments

- Market data powered by Yahoo Finance, CoinGecko, and Alpha Vantage
- Charts by Recharts
- Icons by Lucide

---

Built with ❤️ by the MarketEye team
