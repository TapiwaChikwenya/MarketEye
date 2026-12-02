# MarketEye 📈

**24/7 Investment Watcher** - Monitor markets and assets with intelligent alerts via SMS, calls, push notifications, and email.

## 🚀 Features

What `main` actually does:

- 📊 Quote cache for stocks, ETFs, crypto, mutual funds, and indexes (Finnhub, yfinance, Alpha Vantage, CoinGecko, CoinCap). A background job refreshes catalog rows about once a minute. The landing page can show public trending and history without a login.
- 🔔 Alerts that evaluate today: price above, price below, and 24-hour percent up or down. One-time, hourly, daily, or unlimited repeat. Quiet hours use the UTC clock. Volume, market-cap, portfolio-level, and custom-indicator rules are stored in the schema and rejected by the create API.
- 📱 Email via the SendGrid HTTP API, SMS and voice via Twilio, and an in-app stream (Server-Sent Events) plus an optional browser notification while the dashboard is open. A missing API key logs a demo line and does **not** count as delivery, so a one-time alert stays armed.
- 💼 One virtual portfolio per user, manual holdings, and P&L fields recalculated about every five minutes. Holdings must point at a catalog asset.
- 🎨 Light interface (warm paper, ink navigation, DM Sans). Motion on the main views.
- 🔒 JWT login and registration, bcrypt passwords, forgot-password through SendGrid (a development reset link when SendGrid is off).
- 🛡️ Superuser admin at `/admin`: usage, users, health, and top symbols.
- 📈 History chart on Recharts. No indicator overlays in the UI.

`subscription_tier` (`free` / `pro`) is stored and an admin can set it. The API does not enforce tier limits. `MAX_ALERTS_PER_USER` and the rate-limit settings are configuration only. There is no email or phone verification flow and no refresh-token endpoint.

## 🛠️ Tech Stack

### Backend
- **FastAPI** - High-performance Python web framework
- **PostgreSQL** - Relational database
- **Redis** - Caching and message broker
- **SQLAlchemy** - ORM with async support
- **Celery** - Background task processing
- **Server-Sent Events** - in-app alert stream (`/api/v1/notifications/stream`)

### Frontend
- **React + TypeScript** - Type-safe UI development
- **Vite** - Lightning-fast build tool
- **TailwindCSS** - Utility-first CSS framework
- **Framer Motion** - Beautiful animations
- **shadcn/ui** - High-quality component library
- **Recharts** - Price history chart (Lightweight Charts is not used by the UI)

### Market Data (Free APIs)
- **Finnhub** - equity quotes when `FINNHUB_API_KEY` is set
- **yfinance** - Yahoo Finance (stocks, ETFs, indices)
- **CoinGecko** and **CoinCap** - cryptocurrency data
- **Alpha Vantage** - backup quotes. A quote from this provider alone has no trade time.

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

# JWT — use a long random value. The compose default is a placeholder.
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# Password reset emails (links point to your SPA)
PASSWORD_RESET_TOKEN_EXPIRE_MINUTES=60
FRONTEND_BASE_URL=http://localhost:5173

# Twilio (SMS/Calls). Omit all three to log a demo line instead of sending.
TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_PHONE_NUMBER=your-twilio-number

# Email (SendGrid HTTP API) — see [SendGrid setup](#sendgrid-setup-email-alerts--password-reset)
SENDGRID_API_KEY=
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
SENDGRID_FROM_NAME=MarketEye
SENDGRID_SANDBOX_MODE=false

# Market Data APIs (optional)
FINNHUB_API_KEY=
ALPHA_VANTAGE_API_KEY=your-api-key
COINGECKO_API_KEY=

# Application
ENVIRONMENT=development
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

`CORS_ORIGINS` is split on commas. A JSON list string is not parsed.

### SendGrid setup (email alerts & password reset)

Transactional email uses SendGrid's HTTP API: alert notifications and forgot-password messages. The app does not open an SMTP connection.

1. Create a SendGrid API key and a verified sender.
2. Set `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, and `SENDGRID_FROM_NAME` in `backend/.env`. `SENDGRID_FROM_EMAIL` must be a sender SendGrid will accept.
3. Set `SENDGRID_SANDBOX_MODE=true` only for a smoke test. Sandbox accepts the request and does not deliver.
4. Set `FRONTEND_BASE_URL` to the exact origin users use in the browser, with **no trailing slash** (for example `https://app.example.com`). Password reset links are `{FRONTEND_BASE_URL}/reset-password?token=...`.
5. With no API key, forgot-password still returns success and, in development, can include the reset link in the response. The server logs the demo line. A one-time alert is not marked sent.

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
```

Leave `VITE_API_URL` empty in the production UI image so the browser uses the host it loaded. There is no WebSocket URL.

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

## 🎨 UI

The shipped interface is a light layout: warm paper background, ink navigation, sapphire actions, and white cards. `darkMode` is configured in Tailwind and no page sets the `dark` class. Toasts use a dark chrome. Browser `theme-color` is dark. That is the shell, not a dark product theme.

## 📱 Key Features

### Alert conditions that run

- Price above or below a threshold
- 24-hour percent up or down (`change_percent_24h`). `lookback_period` is stored and not read, so there is no hourly window.
- Repeat: once, every hour, every day, or unlimited
- Quiet hours on the UTC clock, with a per-alert override
- Channels: `EMAIL`, `SMS`, `CALL`, `PUSH` (the SSE stream), `MULTI` (email plus that stream)

Create rejects volume, market-cap, and portfolio-value condition types. A failed or demo send does not deactivate a one-time rule and does not increment the trigger count.

### Notification channels

- Email via SendGrid
- SMS and voice via Twilio
- In-app stream over Server-Sent Events, optional browser notification, and a short chime while the dashboard is open

Push is not a mobile push product. The stream is connected only while that page is open.

### Portfolio

- One portfolio per user, created on first read
- Manual holdings. `POST /portfolio/holdings` returns 404 when `asset_id` is not in the catalog
- Cost basis and P&L fields, refreshed by a Celery task about every five minutes
- No portfolio-level alert evaluation

### Also in the API

- Watchlists and tracked symbols
- Public trending and history without a token
- Admin routes under `/api/v1/admin` for superusers
- Password reset
- Historical price backfill tasks

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest

# Frontend
# There is no npm test script. `npm run build` typechecks the UI.
```

## 🤝 Contributing

Contributions are welcome. Open a pull request against `main` with tests for backend changes.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](./LICENSE) file for details.

## ⚠️ Disclaimer

**MarketEye is for informational purposes only. It is not a broker and does not execute trades. Data may be delayed. This is not financial advice. Always verify with your broker before making investment decisions.**

## 🙏 Acknowledgments

- Market data from Finnhub, Yahoo Finance, CoinGecko, CoinCap, and Alpha Vantage
- Charts by Recharts
- Icons by Lucide

---

Built with ❤️ by the MarketEye team
