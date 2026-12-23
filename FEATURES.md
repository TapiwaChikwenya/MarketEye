# MarketEye Features

This file describes what the current `main` branch ships. Older marketing copy
that mentioned a cyberpunk theme, Lightweight Charts, SMTP, WebSockets, volume
alerts, or portfolio-value alerts does not match the code.

## User interface

- Warm paper dashboard (`frontend/src/index.css`) with a dark landing/nav treatment
- Live asset tiles, search, watchlists, tracked symbols, alerts, quiet-hours settings
- Recharts price charts
- Admin console at `/admin` for superusers
- Responsive layout for desktop and mobile

The dashboard **My Portfolio** tab lists tracked symbols. Holdings live on the
`/api/v1/portfolio` API and are not yet a separate dashboard book.

## Market data

Supported types: stocks, crypto, ETFs, mutual funds, indexes.

Sources:

- yfinance (pinned at `0.2.36`)
- CoinGecko
- Alpha Vantage / Finnhub when keys are set

Quotes refresh on the worker cadence. Crypto trades through the weekend.
Missing quotes stay missing; they are not drawn as `$0.00` in the intended
path, though some UI surfaces still need the open PRs that finish that work.

## Alerts

Evaluated today:

- Price above threshold
- Price below threshold
- 24h percent change up
- 24h percent change down

Present on the enum, **not evaluated** (create returns 400):

- Volume above
- Market cap above
- Portfolio value up/down
- Position P&L

`lookback_period` is stored and unused. Percent checks always read
`change_percent_24h`.

### Channels

- Email via SendGrid
- SMS via Twilio when credentials exist
- Voice calls via Twilio when credentials exist
- Browser push via SSE (`EventSource` on `/api/v1/notifications/stream`)

Without provider credentials the send path runs in demo mode.

### Repeat and quiet hours

- One-time, hourly, daily, unlimited (unlimited still has a cooldown)
- Quiet hours stored per user; overnight windows wrap midnight
- Quiet-hour evaluation on main uses UTC

## Portfolio API

- Manual holdings, quantity, cost basis
- Current value and unrealized P&L when a price exists
- No brokerage linking

## Watchlists

- Multiple named watchlists
- Add/remove assets
- Free-tier limits exist in product copy; enforce them in API work still in flight

## Auth and security

- JWT access tokens
- bcrypt password hashes
- Register and reset require passwords of at least 8 characters
- Password-reset tokens cannot be used as API credentials
- CORS allow-list from config

## Workers

- Market data refresh
- Alert evaluation for implemented conditions
- Portfolio mark-to-market
- Notification cleanup

## API

- REST under `/api/v1`
- OpenAPI at `/docs`
- Public trending/search routes for the landing page
- SSE alert stream for signed-in users

## Not shipped

- Native iOS/Android apps
- Brokerage trading
- Volume / market-cap / portfolio-value alert evaluation
- SMTP/Gmail as the mail transport
- Lightweight Charts
- Server-side WebSocket quote feed
- Paid Pro tier checkout

## Disclaimer

MarketEye does not execute trades and is not financial advice.
