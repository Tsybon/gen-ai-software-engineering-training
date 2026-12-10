# Contract: Processor Webhooks (`/processor/v1`)

Transport: mTLS (processor client certificate pinned) **and** header
`X-Signature: t=<unix>,v1=<hex HMAC-SHA256(secret, t + "." + body)>`. Reject if the signature
is wrong or `t` is more than 300 s from server time (401, no body details).

## POST /processor/v1/authorizations

Request:

```json
{
  "auth_id": "pa_123",
  "card_token": "tok_abc",
  "amount": 15000,
  "currency": "UAH",
  "merchant": {"name": "NETFLIX.COM", "mcc": "4899"},
  "occurred_at": "2026-12-10T21:59:59Z"
}
```

Response (always 200 when the request is authentic):

```json
{"auth_id": "pa_123", "decision": "decline", "reason": "daily_limit_exceeded"}
```

Rules:

- Budget: answer within 150 ms p99. Server work stops at 120 ms; past that → `decline`,
  reason `decision_timeout`.
- Same `auth_id` again → return the stored decision, do not count spend twice.
- `currency` other than the card currency → `decline`, reason `currency_not_supported`.
- Order of checks: unknown token → closed → hold → frozen → per-transaction → daily → monthly.
  The first failed check gives the reason.
- The processor declines on its side if it gets no answer in 2 s (contract assumption).

## POST /processor/v1/events

```json
{
  "event_id": "ev_789",
  "sequence": 3,
  "purchase_ref": "pa_123",
  "type": "reversed",
  "card_token": "tok_abc",
  "amount": 15000,
  "currency": "UAH",
  "merchant": {"name": "NETFLIX.COM", "mcc": "4899"},
  "occurred_at": "2026-12-11T08:00:00Z"
}
```

- 200 on stored or duplicate (`event_id` already seen). 400 on schema error.
- `reversed`/`refunded` reduce `spend_counters` of the window of the original authorization.
- `cleared` with an amount different from authorization adjusts the counter by the difference.
- Events for closed cards are stored.

## Outbound calls to the processor

| Call | When | Idempotency | Timeout / retry |
|------|------|-------------|-----------------|
| create card | Issue | our card ID | 10 s, no retry (card → failed) |
| create reveal token | Reveal | reveal session ID | 3 s, no retry |
| terminate card | Close (outbox relay) | our card ID | 5 s, backoff up to 24 h |
| list cards | Reconciliation every 5 min | — | 30 s |
