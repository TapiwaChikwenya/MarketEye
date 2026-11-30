# Alert stream tickets

## Purpose

Deliver price alerts to an open dashboard without putting the 24-hour login token in the browser's EventSource URL.

## Scope

- `POST /api/v1/notifications/stream-ticket` mints a 60-second ticket. The caller sends the normal `Authorization` header.
- `GET /api/v1/notifications/stream?token=` accepts only that ticket.
- The dashboard hook mints a new ticket on every connect and reconnect.
- Out of scope: moving the stream to a cookie. EventSource on this origin still cannot set `Authorization`.

## Inputs and outputs

| Input | Output |
|---|---|
| Bearer access token on `POST /stream-ticket` | `{ticket, expires_in}` |
| Stream ticket on `GET /stream` | `text/event-stream` for that user |
| Access token, password-reset token, or expired ticket on `GET /stream` | 401 |

## Dependencies

- The same JWT signing key as access tokens, with `typ=stream`.
- Redis pub/sub already used by the SSE subscriber. The ticket change does not add a store.

## Functional flow

```mermaid
flowchart LR
  dash[Dashboard] -->|Authorization bearer| mint[POST /stream-ticket]
  mint --> ticket[60s stream ticket]
  ticket --> es[EventSource /stream]
  es --> sse[SSE subscriber]
  worker[Alert worker] --> sse
  sse --> dash
```

## Failure paths

- Ticket fetch fails: the hook backs off and tries again. It does not fall back to the login token.
- Ticket expires while the socket is open: the connection stays up. The next reconnect mints a new ticket.
- A copied stream URL older than 60 seconds returns 401 and cannot call any other route.

## Security considerations

- `decode_access_token` rejects `typ=stream`, so a ticket in a proxy log is not an API key.
- `decode_stream_ticket` rejects access tokens and password-reset tokens.
- The ticket still appears in the request URL for its one minute of life. That is the EventSource limit. It is not the 24-hour session.

## Performance considerations

- One extra authenticated POST per connect. The SSE connection itself is unchanged.
- Tickets are stateless JWTs. Nothing is written to Postgres or Redis to mint one.
