# MarketEye 📈

**24/7 Investment Watcher** - Monitor markets and assets with intelligent alerts via SMS, calls, push notifications, and email.

## 🚀 Features

- 📊 Market quotes for stocks, ETFs, crypto, and mutual funds (yfinance, with Finnhub and Alpha Vantage when keys are set)
- 🔔 Alerts for price above/below and 24-hour percent up/down. Volume, market-cap, and portfolio-level rules are rejected at create time
- 📱 Email via SendGrid, SMS and voice via Twilio, and in-app push over server-sent events. Missing provider keys run in demo mode and do not mark a notification as delivered
- 💼 Portfolio API with cost basis and unrealized P&L. There is no portfolio page in the UI yet
- 🎨 Dark cyber theme (Landing, Dashboard, Admin)
- 🔒 JWT authentication, plus password-reset links that cannot be used as API tokens
- 🌙 Quiet hours evaluated in the account timezone (`users.time_zone`)
- 📈 Price history chart (Recharts area chart). No RSI, MACD, or other indicators

## 🛠️ Tech Stack

### Backend
- **FastAPI** - High-performance Python web framework
- **PostgreSQL** - Relational database
- **Redis** - Caching and message broker
- **SQLAlchemy** - ORM with async support
- **Celery** - Background task processing
- **Server-sent events** - Live in-app alert stream (`GET /api/v1/notifications/stream`)

### Frontend
- **React + TypeScript** - Type-safe UI development
- **Vite** - Lightning-fast build tool
- **TailwindCSS** - Utility-first CSS framework
- **Framer Motion** - Animations
- **shadcn/ui** - Component library
- **Recharts** - Price history area chart

### Market Data (Free APIs)
- **yfinance** - Yahoo Finance (stocks, ETFs, indices). Unofficial; no rate-limit contract
- **Finnhub** - Quotes when `FINNHUB_API_KEY` is set. Free tier is 60 calls/minute and does not include historical candles
- **CoinGecko** - Cryptocurrency data
- **Alpha Vantage** - Optional backup when `ALPHA_VANTAGE_API_KEY` is set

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

# Email (SendGrid HTTP API). Without a key, sends stay in demo mode.
SENDGRID_API_KEY=
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
SENDGRID_FROM_NAME=MarketEye

# Market Data APIs (optional)
ALPHA_VANTAGE_API_KEY=your-api-key
COINGECKO_API_KEY=

# Application
ENVIRONMENT=development
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]
```

### SendGrid setup (email alerts and password reset)

Alert mail and forgot-password links go out through the SendGrid HTTP API.

1. Create a SendGrid API key that can send mail, and verify the from-address.
2. Set `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, and `SENDGRID_FROM_NAME` in `backend/.env`.
3. Set `FRONTEND_BASE_URL` to the exact origin users use in the browser, with **no trailing slash** (for example `https://app.example.com` in production). Password reset links are built as `{FRONTEND_BASE_URL}/reset-password?token=...`.
4. Without `SENDGRID_API_KEY`, forgot-password and alert email stay in demo mode: the API accepts the request, and the server logs a placeholder instead of delivering mail.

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

The app features a cyberpunk-inspired dark theme with:
- Neon accent colors (cyan, magenta, lime)
- Smooth animations and transitions
- Real-time sparkline charts
- Glassmorphism effects
- Responsive grid layouts

## 📱 Key Features

### Alert conditions that evaluate
- Price above a threshold
- Price below a threshold
- 24-hour percent change up
- 24-hour percent change down

Volume, market-cap, portfolio-dollar, and indicator rules are not evaluated. Creating one returns an error.

### Notification channels
- Email via SendGrid (`SENDGRID_API_KEY`)
- SMS and voice via Twilio, when the account SID, token, and from-number are set
- In-app push published on the SSE stream

### Other shipped surfaces
- Public market endpoints for the landing page (`/api/v1/public`)
- Watchlists and tracked assets
- Admin API and `/admin` page
- Password reset email (same SendGrid path)
- Portfolio totals on `GET /api/v1/portfolio` (P&L percent is 0 when cost basis is 0)

### Not in the product yet
- Portfolio screens in the React app
- Hourly percent alerts
- Technical indicators
- Exchange-holiday calendar
- `RATE_LIMIT_*` enforcement
- `lookback_period` (stored, not read)
- A frontend `npm test` script

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest
```

The frontend has no `npm test` script. Backend tests that need Postgres types are not a substitute for the API suite above.

## 🤝 Contributing

Contributions are welcome! Please read our [Contributing Guide](./CONTRIBUTING.md) for details.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](./LICENSE) file for details.

## ⚠️ Disclaimer

**MarketEye is for informational purposes only. It is not a broker and does not execute trades. Data may be delayed. This is not financial advice. Always verify with your broker before making investment decisions.**

## 🙏 Acknowledgments

- Market data from Yahoo Finance (yfinance), CoinGecko, Finnhub, and Alpha Vantage
- Charts by Recharts
- Icons by Lucide

---

Built with ❤️ by the MarketEye team
