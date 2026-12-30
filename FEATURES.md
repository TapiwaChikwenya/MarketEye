# MarketEye Features

This file lists capabilities that exist on `main`. Items that used to be
advertised but are not implemented are called out at the end.

## User interface

- Warm paper dashboard with a dark navigation bar
- Landing page with public quotes
- Auth screens: login, register, forgot password, reset password
- Dashboard tabs: Trending and Tracked assets
- Watchlists, alerts, settings, notification history
- Superuser `/admin` console
- Price charts rendered with Recharts

## Market data

Supported asset types: stocks, ETFs, crypto, mutual funds, indexes.

Provider chain:

- Stocks / ETFs: Finnhub, then yfinance, then Alpha Vantage
- Crypto: CoinGecko, then CoinCap
- Mutual funds: yfinance

Quotes are cached in Redis. Search looks at the local catalog and still asks
providers when the catalog hit is partial.

## Tracked assets and watchlists

- Track and untrack symbols
- Sync a client list (`POST /api/v1/tracked/sync`, max 100 rows)
- Create, rename, and delete watchlists
- Attach assets to a watchlist

## Alerts

Evaluated by the worker:

- Price above / below
- 24h percent change up / down

Rule fields that are stored: notification channel, repeat behavior, quiet-hours
override, optional custom message.

Repeat behaviors: one-time, once per day, once per hour, unlimited.

Quiet hours: enabled flag plus start/end times on the user record. The settings
form loads the saved times.

Caps: `MAX_ALERTS_PER_USER` and `MAX_NOTIFICATIONS_PER_DAY` exist in config.

## Notifications

- Email through SendGrid, including HTML alert templates
- SMS through Twilio
- Voice calls through Twilio
- In-app Server-Sent Events stream
- Notification history and summary counts

Password-reset mail also uses SendGrid.

## Portfolio API

- One virtual portfolio per user
- Add / remove holdings
- Cost basis stored as Decimal
- Missing `asset_id` returns 404
- Celery worker refreshes cached P&L fields

The dashboard Tracked assets tab is not this holdings book.

## Auth and admin

- JWT access tokens
- Password hashing
- Forgot-password and reset-password
- Superuser flag for `/admin` and `POST /api/v1/assets/`

## Workers

- Market data refresh
- Alert evaluation
- Portfolio recompute

## Not shipped

These appeared in older docs and are not implemented on `main`:

- Cyberpunk neon theme, glassmorphism, Lightweight Charts
- Browser WebSocket price feed (live alerts use SSE)
- SMTP email
- Browser push / mobile apps
- Email or phone verification flows
- Refresh tokens
- API rate-limit middleware (`RATE_LIMIT_*` is unused config)
- Free/Pro watchlist or alert quotas
- Drag-and-drop watchlists
- Volume, market-cap, portfolio, and indicator alert engines
- `npm test` (use `tsc --noEmit`)
