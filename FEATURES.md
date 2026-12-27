# MarketEye Features

This file describes what the current `main` tree ships. Older copy that mentioned a cyberpunk theme, SMTP, Lightweight Charts, WebSockets, free/pro tiers, or evaluated volume/portfolio alerts is obsolete.

## User interface

- Warm paper background, sapphire primary, dark navigation shell
- Landing, login, register, forgot/reset password, dashboard, admin
- Dashboard tabs for markets, tracked assets (**My Portfolio** label), watchlists, alerts, and settings
- Recharts price charts fed by `/api/v1/public/history`
- Framer Motion transitions and responsive layout

## Market data

Supported types: `STOCK`, `ETF`, `CRYPTO`, `MUTUAL_FUND`, `INDEX`.

Providers:

- Finnhub (optional primary for US stocks)
- yfinance 0.2.36
- Alpha Vantage (optional)
- CoinGecko and CoinCap for crypto

Public endpoints (no auth): trending, search, market stats, history, per-symbol history, per-symbol price. Unknown `asset_type` values return 422. Provider failures on the per-symbol history and price routes return 503.

Daily bars are cached in `price_history` keyed by `(symbol, asset_type, date)`.

## Alerts

Evaluated conditions:

- Price above / below
- Percent change up / down

Rejected at create time until the worker implements them:

- Volume above
- Market cap above
- Portfolio value / position P&L

Repeat behaviors: one-time, once per hour, once per day, unlimited.

Quiet hours and preferred contact method are stored on the user. Delivery uses the per-alert channel. Sends are capped by `MAX_NOTIFICATIONS_PER_DAY`. `MAX_ALERTS_PER_USER` is configured and not enforced yet.

## Notifications

- Email: SendGrid HTTP API (`SENDGRID_*`)
- SMS and voice: Twilio, or demo logs when credentials are missing
- In-app push: Server-Sent Events at `/api/v1/notifications/stream`
- `MULTI`: email + push

## Tracking, watchlists, portfolio

- Track symbols from search or trending cards
- Dashboard refreshes tracked quotes from trending first, then from the public price endpoint for off-list symbols
- Multiple named watchlists
- Portfolio REST API + Celery revaluation; no portfolio React page

## Auth and admin

- JWT login/register
- Password reset email via SendGrid
- Superuser admin UI at `/admin` and `/api/v1/admin/*`

## Background workers

- Market data refresh
- Alert evaluation
- Portfolio recompute
- Notification log cleanup

## Not shipped

- Native mobile apps
- Browser Push API / service workers
- WebSocket price fan-out
- Paid Free/Pro tiers
- Email or phone verification
- Brokerage linking or trade execution
