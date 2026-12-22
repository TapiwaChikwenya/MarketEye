# MarketEye Features

This file lists what the current `main` tree actually ships. Older copy that
described a cyberpunk theme, SMTP mail, Lightweight Charts, WebSockets, volume
alerts, or hourly percent alerts is out of date.

## User interface

- Warm paper dashboard with a dark navigation shell
- Live asset tiles with 24h change
- Recharts price history for stocks, ETFs, mutual funds, indexes, and crypto
- Search, tracked assets, watchlists, alerts, settings, and `/admin`
- Browser notifications plus an SSE alert stream

## Market data

Supported types: stocks, crypto, ETFs, mutual funds, indexes.

Sources: yfinance, CoinGecko, and optional Finnhub / Alpha Vantage.

Public routes under `/api/v1/public` serve landing-page quotes, search, and
history without a login.

## Alerts

Evaluated conditions:

- Price above
- Price below
- Percent change up (24h)
- Percent change down (24h)

Create-time API rejects volume, market-cap, and portfolio conditions so a rule
cannot sit active and never fire.

Repeat behaviors: one-time, once per hour, once per day, unlimited.

Quiet hours can be enabled in Settings. The worker currently compares UTC
clock times. Each alert can override quiet hours.

## Notifications

- Email through SendGrid
- SMS through Twilio
- Voice calls through Twilio
- In-app / browser push
- `MULTI` sends email and in-app together

Without provider credentials the notifiers log a demo result.

## Tracked assets, watchlists, portfolio

- Track symbols independently of watchlists
- Create and delete watchlists
- Virtual portfolio HTTP API stores holdings, quantity, and cost basis
- Adding a holding for an unknown `asset_id` returns 404
- The dashboard **My Portfolio** tab lists tracked symbols

## Auth and admin

- Register / login, JWT access tokens
- Password reset through SendGrid
- `/admin` and `/api/v1/admin/*` require `is_superuser`

## Settings

- Name, phone, timezone, preferred contact method
- Quiet hours start and end are loaded from `/users/me` and saved with the
  defaults `22:00`–`08:00` when quiet hours are turned on without editing times

Preferred contact method is stored. Delivery still follows each alert's
channel.
