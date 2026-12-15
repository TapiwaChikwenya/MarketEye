# MarketEye 📈

**24/7 Investment Watcher** - Monitor markets and assets with intelligent alerts via SMS, calls, push notifications, and email.

## 🚀 Features

- 📊 Market quotes for stocks, ETFs, crypto, mutual funds, and indexes
- 🔔 Alert rules for price above, price below, and 24h percent up or down
- 📱 Email via SendGrid, SMS and voice via Twilio, in-app push via server-sent events
- 💼 Portfolio holdings with cost basis and unrealized P&L
- 📌 Per-user tracked symbols and watchlists
- 🎨 Warm paper UI, sapphire primary, dark navigation shell
- 🔒 JWT login, forgot-password, and reset-password
- 🌙 Quiet hours compared in UTC
- 📈 Recharts area chart for public history
- 🛡️ Superuser admin overview, user flags, and system health

## 🛠️ Tech Stack

### Backend
- **FastAPI** - High-performance Python web framework
- **PostgreSQL** - Relational database
- **Redis** - Caching and message broker
- **SQLAlchemy** - ORM with async support
- **Celery** - Background task processing
- **WebSockets** - Real-time updates

### Frontend
- **React + TypeScript** - Type-safe UI development
- **Vite** - Lightning-fast build tool
- **TailwindCSS** - Utility-first CSS framework
- **Framer Motion** - Beautiful animations
- **shadcn/ui** - High-quality component library
- **Recharts** - Area chart for public price history

### Market Data (Free APIs)
- **yfinance** - Yahoo Finance (stocks, ETFs, indices)
- **CoinGecko** - Cryptocurrency data
- **Alpha Vantage** - Backup market data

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

Transactional email uses the **SendGrid v3 HTTP API**: alert notifications, and **forgot-password** messages that contain a reset link.

1. Create a SendGrid API key and set `SENDGRID_API_KEY` in `backend/.env`. Keys used by this app start with `SG.`.
2. Set `SENDGRID_FROM_EMAIL` and `SENDGRID_FROM_NAME` to a sender SendGrid allows. `SENDGRID_SANDBOX_MODE=true` validates the request and does not deliver.
3. **Set `FRONTEND_BASE_URL`** to the exact origin users use in the browser, with **no trailing slash** (for example `https://app.example.com` in production). Password reset links are built as `{FRONTEND_BASE_URL}/reset-password?token=...`. If this is wrong, links in emails will point at the wrong host.
4. **Without SendGrid**, the API still accepts forgot-password requests, but email is not delivered. In development the server can include `reset_link` in the JSON response. Configure SendGrid before relying on password reset or email alerts in production.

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

## 🎨 UI

The signed-in app uses a warm paper background, ink text, and a sapphire primary. The navigation and marketing hero use a dark shell. Charts are Recharts area charts, not a candlestick library. Routes:

| Path | Who |
|---|---|
| `/` | Landing, public quotes and history |
| `/login`, `/register` | Account |
| `/forgot-password`, `/reset-password` | Password reset |
| `/dashboard` | Signed-in watcher |
| `/admin` | Superuser only |

## 📱 Key Features

### Alert conditions the worker evaluates

`evaluate_all_alerts` compares the stored quote:

- Price at or above the threshold
- Price at or below the threshold
- 24h percent change at or above the threshold
- 24h percent change at or below the negative threshold

`volume_above` and `market_cap_above` can be stored on a rule. This worker does not evaluate them. A failed send does not mark a one-time alert as fired. Quiet hours use UTC. The daily notification cap counts sent rows from the last 24 hours.

### Notification channels

- Email via SendGrid
- SMS and voice via Twilio
- In-app push by publishing to the server-sent event stream

### Portfolio

Holdings with a current price update cost basis, current value, and unrealized P&L. A holding with no current price is left out of that pass.

### Tracked symbols

`POST /api/v1/tracked` and `POST /api/v1/tracked/sync` accept `STOCK`, `CRYPTO`, `ETF`, `MUTUAL_FUND` (or `mutual fund`), and `INDEX`. Any other type, or a blank symbol, is **422**. They are not stored as stocks.

```mermaid
flowchart TD
  body[Track or sync body] --> parse[Normalize ticker and asset type]
  parse -->|unknown type or blank symbol| reject[HTTP 422, nothing stored]
  parse -->|known| save[Insert tracked_assets row]
```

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
