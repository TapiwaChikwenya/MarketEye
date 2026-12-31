# MarketEye Features

This file lists what the current tree ships. If a control exists in the UI or API but the worker does not evaluate it, that is called out.

## User interface

- Warm paper dashboard with a dark nav and marketing hero
- Routes: landing, login, register, forgot/reset password, dashboard, admin
- Dashboard tabs: Trending and Tracked assets
- Search, asset tiles, Recharts price history
- Alert create/list and notification settings, including quiet hours fields

## Market data

- Asset types: stock, ETF, mutual fund, index, crypto
- Providers: yfinance 0.2.36, CoinGecko, CoinCap, optional Finnhub and Alpha Vantage
- Public endpoints for trending, search, quotes, and history
- Celery refreshes prices every 60 seconds for assets that are on an alert, watchlist, portfolio holding, or tracked-symbol list

## Alerts

Evaluated today:

- Price above
- Price below
- Percent change up
- Percent change down

Present on the model but rejected at create time:

- Volume above
- Market cap above
- Portfolio value up/down

Repeat behaviors: one-time, once per hour, once per day, unlimited.

Quiet hours fields are stored on the user. Timezone-aware evaluation is not fully wired on this branch.

## Notifications

- Email through the SendGrid HTTP API
- SMS and voice through Twilio when credentials and a phone number are present
- In-app notification list and summary
- Live updates over Server-Sent Events (`/api/v1/notifications/stream`)
- Changing the saved phone number clears `phone_verified`
- There is no email or phone verification challenge yet

## Portfolio, watchlists, tracked assets

- Portfolio HTTP API and a 5-minute Celery recompute of holdings
- Watchlist CRUD
- Per-user tracked symbols (the dashboard "Tracked assets" tab)
- Free/Pro tier fields exist; watchlist and alert caps from the old marketing table are not enforced

## Auth and admin

- JWT login, bcrypt password hashes
- Password reset by email when SendGrid is configured
- Superuser admin UI and `/api/v1/admin` routes
- CORS allowlist, with optional LAN origins in debug

## Public landing stats

`GET /api/v1/public/market-stats` returns illustrative sample figures and `"illustrative": true`. The landing page labels them as sample figures.

## Background workers

- Market data refresh for in-use assets
- Alert evaluation
- Portfolio recompute
- Tables are created on API startup. Alembic is present; this branch does not ship revision files.

## Not shipped

- Native mobile apps
- Brokerage linking or trade execution
- Token refresh
- Enforced Free/Pro billing
- SMTP email
- TradingView Lightweight Charts
- WebSocket alert stream
