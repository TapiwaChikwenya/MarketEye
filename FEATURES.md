# MarketEye Features

This file describes what `main` actually ships. Older copy that mentioned a cyberpunk theme, SMTP, WebSockets, Lightweight Charts, or volume/portfolio alerts is obsolete.

## User interface

- Warm paper background with a dark nav and marketing hero
- Routes: `/`, `/login`, `/register`, `/forgot-password`, `/reset-password`, `/dashboard`, `/admin`
- Dashboard: search, tracked tiles, Recharts history, alert create/list, notification list, settings
- Admin: usage overview, user list, system health, top tracked symbols

## Market data

Supported types: `STOCK`, `ETF`, `CRYPTO`, `MUTUAL_FUND`, `INDEX`.

Provider chain:

1. Finnhub when `FINNHUB_API_KEY` is set
2. yfinance 0.2.36
3. Alpha Vantage when keyed
4. CoinGecko / CoinCap for crypto

Public landing endpoints live under `/api/v1/public`. Authenticated search can persist new catalog rows.

## Alerts

Evaluated conditions:

- Price above
- Price below
- Percent change up (24h)
- Percent change down (24h)

Create rejects volume, market-cap, and portfolio conditions. Each user is capped at `MAX_ALERTS_PER_USER` (default 100). Daily send cap is `MAX_NOTIFICATIONS_PER_DAY`.

Repeat modes exist on the rule (`one_time`, hourly, daily, unlimited). Quiet hours are stored on the user; the worker skips delivery when both start and end are set.

## Notifications

| Channel | Delivery |
|---|---|
| EMAIL | SendGrid HTTP API |
| SMS | Twilio |
| CALL | Twilio |
| PUSH | In-app SSE plus optional browser `Notification` |
| MULTI | Email + push |

Missing SendGrid/Twilio keys log a demo send. Password reset uses SendGrid and `FRONTEND_BASE_URL`.

## Portfolio vs tracked list

- `/api/v1/portfolio` stores holdings, cost basis, and P&L. Celery recomputes marks.
- The dashboard tab labeled portfolio is the tracked-asset list (`/api/v1/tracked`).

## Auth and admin

JWT access tokens, password reset tokens, and `is_superuser` for `/admin` and `/api/v1/admin/*`.

## What is not shipped

- Brokerage linking or trade execution
- Native mobile apps
- SMS/email via SMTP
- TradingView Lightweight Charts
- Watchlist-wide technical alerts
