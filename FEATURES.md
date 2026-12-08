# MarketEye features

What this tree ships. Older copies of this file described volume alerts, SMTP, tier caps, email verification, and a cyberpunk theme. Those are not what the code does.

## Purpose

Watch a catalog of market symbols, keep a manual portfolio, and send a notification when a price or 24-hour percent rule matches.

## Scope

| Area | Shipped | Not evaluated |
|---|---|---|
| Quotes | Stocks, ETFs, crypto, mutual funds, indexes | Broker execution |
| Alerts | Price above, price below, 24h percent up, 24h percent down | Volume, market cap, portfolio dollar moves, custom formulas, indicator overlays |
| Notify | SendGrid email, Twilio SMS, Twilio voice, SSE stream, browser `Notification` while the tab is open | Background Web Push, SMTP |
| Portfolio | Manual holdings, cost basis, periodic P&L | Brokerage sync. A holding with no catalog price is skipped |
| Accounts | JWT, bcrypt, forgot-password, superuser `/admin` | Email or phone verification, refresh tokens, enforced free/pro limits |

`subscription_tier` is a column an admin can set. `MAX_ALERTS_PER_USER` and `RATE_LIMIT_PER_MINUTE` are settings nothing reads. `MAX_NOTIFICATIONS_PER_DAY` (default 50) is enforced: sent notification rows in the rolling 24 hours.

## Inputs and outputs

| Input | Output |
|---|---|
| `POST /api/v1/alerts/` with a price or percent rule | Stored rule. Other condition types return 400 |
| Celery `evaluate_all_alerts` every 60 seconds | SendGrid, Twilio, and/or SSE when the rule matches and the daily cap and quiet hours allow it |
| `POST /api/v1/auth/forgot-password` | SendGrid message when `SENDGRID_API_KEY` is set |
| `GET /api/v1/public/trending` | Public quotes for the landing page |

## Dependencies

PostgreSQL, Redis, Celery, SendGrid (email), Twilio (SMS and voice), Finnhub / yfinance / CoinGecko / CoinCap / Alpha Vantage (quotes). The UI is React, Vite, Tailwind, and Recharts.

## Functional flow

```mermaid
flowchart TD
  Beat[Celery beat every 60s] --> Prices[update_all_asset_prices]
  Beat --> Eval[evaluate_all_alerts]
  Eval --> Lock[pg_advisory_xact_lock on Postgres]
  Lock --> Rule{price or 24h percent}
  Rule -->|no| Skip[leave the rule armed]
  Rule -->|yes| Cap{under daily sent cap and outside quiet hours UTC}
  Cap -->|no| Skip
  Cap -->|yes| Send[SendGrid or Twilio or SSE]
  Send --> Log[notification log]
  Log --> Commit[commit releases the lock]
```

A second worker blocks on the Postgres lock until the first pass commits, then sees those sent rows. SQLite tests do not take the lock.

Voice calls wrap the spoken text in one `<Say>` verb. `&`, `<`, and `>` are XML-escaped and the text is capped at 500 characters.

## Architecture

```mermaid
flowchart LR
  UI[React dashboard] --> API[FastAPI /api/v1]
  API --> DB[(PostgreSQL)]
  Beat[Celery beat] --> Redis[(Redis)]
  Redis --> Worker[Celery worker]
  Worker --> DB
  Worker --> SG[SendGrid]
  Worker --> Twilio
  UI --> SSE[notifications/stream]
```

Quiet hours use `datetime.utcnow()`, not the account timezone. Percent rules read `change_percent_24h`. `lookback_period` is stored and ignored, so a 1-hour window is not a separate calculation.

## Failure paths

| Case | What happens |
|---|---|
| SendGrid or Twilio returns an error | The log row is `failed`. A one-time rule stays active |
| No SendGrid key or Twilio client | The service logs a demo line and returns status `sent`. The worker treats that as delivery |
| Two workers, Postgres | The advisory lock serializes the pass |
| Two workers, SQLite | No lock. Do not run two evaluators against SQLite |
| Volume or portfolio condition | Create returns 400 |

## Security

- Passwords are bcrypt hashes. JWTs are signed with `SECRET_KEY`.
- The alert stream still accepts the access token as a query parameter.
- Voice text is escaped before it is placed in TwiML.
- Forgot-password and alert mail go through SendGrid. Click and open tracking are turned off so reset links are not rewritten.
- Admin routes require `is_superuser`.

## Performance

- Price refresh and alert evaluation are scheduled every 60 seconds. Portfolio math is every 5 minutes.
- Notification logs older than 30 days are deleted at 00:00 UTC.
- Daily OHLCV backfill is scheduled at 22:30 UTC.
- The evaluation lock is one Postgres transaction per pass, not a lock per alert.

## Troubleshooting

| Symptom | Check |
|---|---|
| Email never arrives and a one-time alert is already off | `SENDGRID_API_KEY` empty. Demo mode reports `sent` |
| Voice call fails for a name that contains `&` | Confirm the worker is this build. `voice_twiml` must escape the text |
| Alert never fires for volume | That condition is rejected at create and is not evaluated |
| Quiet hours look wrong in the evening | The comparison is UTC |

## Tests

```bash
cd backend
pytest tests/test_voice_and_eval_lock.py tests/test_alert_delivery_rules.py -q
```
