# Contract: Customer API (`/v1`)

Auth: bank OIDC bearer token; `sub` is the customer ID. JSON, UTF-8. Money is
`{"amount": <int minor units>, "currency": "UAH"}`.

Every change (POST/PUT/PATCH/DELETE) requires `Idempotency-Key: <uuid>`. Changes on an existing
card require `If-Match: "<version>"`. Responses carry `ETag: "<version>"` and `X-Request-Id`.

## Endpoints

| Method | Path | Purpose | Success | Spec |
|--------|------|---------|---------|------|
| POST | /v1/cards | Issue card `{nickname?}` | 201 card | FR-001, FR-002 |
| GET | /v1/cards | List own cards (non-failed) | 200 `{items}` | FR-003 |
| GET | /v1/cards/{id} | Card details (masked) | 200 card | FR-003 |
| POST | /v1/cards/{id}/reveal-sessions | Get processor view URL + single-use token, TTL 60 s | 201 | FR-004 |
| POST | /v1/cards/{id}/freeze | Freeze | 200 card | FR-005 |
| POST | /v1/cards/{id}/unfreeze | Unfreeze | 200 card | FR-005, FR-020 |
| PUT | /v1/cards/{id}/limits | Replace limits `{per_transaction?, daily?, monthly?}` (null = remove) | 200 card | FR-008–010 |
| POST | /v1/cards/{id}/close | Close `{confirm: true}` | 200 card | FR-006 |
| GET | /v1/cards/{id}/transactions?cursor=&limit= | Newest first | 200 `{items, next_cursor}` | FR-016 |

## Card representation

```json
{
  "id": "0193…",
  "last4": "4821",
  "nickname": "Netflix",
  "status": "active",
  "on_hold": false,
  "limits": {
    "per_transaction": {"amount": 50000, "currency": "UAH"},
    "daily": null,
    "monthly": {"amount": 300000, "currency": "UAH"}
  },
  "spent": {"day": {"amount": 12000, "currency": "UAH"}, "month": {"amount": 87000, "currency": "UAH"}},
  "version": 7,
  "created_at": "2026-12-10T09:15:00Z"
}
```

## Errors

Body: `{"error": {"code": "<code>", "message": "<user-safe text>", "request_id": "…",
"details": {…}}}`. Messages never contain card data or internal identifiers.

| HTTP | code | When |
|------|------|------|
| 400 | `validation_error` | Bad field (details name the field) |
| 400 | `idempotency_key_missing` | No key on a change |
| 404 | `card_not_found` | Unknown card or another customer's card |
| 409 | `card_version_conflict` | `If-Match` is stale |
| 409 | `card_limit_reached` | 5 cards in pending/active/frozen |
| 409 | `card_closed` | Change on a closed card |
| 422 | `idempotency_key_reused` | Same key, different body |
| 422 | `limits_inconsistent` | per_txn > daily, daily > monthly, … |
| 423 | `card_on_hold` | Unfreeze, limits, or close under compliance hold |
| 428 | `precondition_required` | `If-Match` missing |
| 429 | `rate_limited` | `Retry-After` header set |
| 503 | `processor_unavailable` | Issue failed; safe to retry with a new key |
