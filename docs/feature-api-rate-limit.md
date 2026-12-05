# API rate limit

## Purpose

Bound how often one client can call the HTTP API, including login and
forgot-password. The settings `RATE_LIMIT_PER_MINUTE` and
`RATE_LIMIT_PER_HOUR` were already in configuration and were not enforced.

## Scope

In: every path under `/api/`.
Out: `/health`, `/`, `/docs`, `/redoc`, `/openapi.json`, and CORS preflight.
Out: Celery workers. They do not serve HTTP.
Out: a shared Redis counter. A Redis outage must not take the API down.

## Inputs and outputs

| Input | Output |
|---|---|
| TCP peer, or `X-Real-IP` when `TRUST_PROXY=true` | request proceeds |
| same key over the minute or hour budget | HTTP 429, `Retry-After: 60`, `{"detail":"Too many requests"}` |

Defaults are 60 requests per minute and 1000 per hour.

## Dependencies

None beyond the process. The window is an in-memory list of timestamps.

## Functional flow

```mermaid
flowchart TD
  A[HTTP request] --> B{OPTIONS, /health, or not /api?}
  B -->|yes| C[Route]
  B -->|no| D[Key: peer, or X-Real-IP if TRUST_PROXY]
  D --> E{Under both windows?}
  E -->|yes| C
  E -->|no| F[429 Retry-After 60]
```

## Failure paths

- `TRUST_PROXY` is false and the browser reaches nginx: every visitor shares
  nginx's Docker address. The household shares one 60/minute budget. Set
  `TRUST_PROXY=true` only after port 8000 is not reachable from untrusted
  clients, because a direct caller can set `X-Real-IP`.
- `X-Forwarded-For` is ignored. The caller chooses the left-most value.
- A value in `X-Real-IP` that is not one IP address is ignored, and the TCP
  peer is used instead.
- Extra uvicorn workers each have their own window, so the effective budget
  is the setting times the worker count.
- A denied request is not stored, so a flood does not grow the list without
  bound. Hits older than one hour are dropped.

## Security considerations

The limit is a brake, not authentication. It does not replace a strong
`SECRET_KEY` or the production check that rejects placeholder secrets.
Do not enable `TRUST_PROXY` while port 8000 is published to the LAN.

## Performance considerations

Each allowed call appends one float under a lock. The list is pruned to the
last hour. At the default hour cap that is at most 1000 floats per client.

## Troubleshooting

| Symptom | Check |
|---|---|
| 429 on a single dashboard | Another client is on the same peer. Behind nginx with `TRUST_PROXY` off, that peer is the proxy. |
| Limit seems higher than 60 | More than one uvicorn worker, or the process was restarted and the window cleared. |
| Header did not change the bucket | `TRUST_PROXY` is false, or `X-Real-IP` was not a single IP. |
