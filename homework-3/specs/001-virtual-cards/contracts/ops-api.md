# Contract: Ops API (`/ops/v1`)

Auth: corporate SSO token; role from group claim: `support_agent` or `compliance_officer`.
Same idempotency, error body, and `If-Match` rules as the customer API.

| Method | Path | Role | Purpose | Spec |
|--------|------|------|---------|------|
| GET | /ops/v1/cards?customer_id=&last4= | support, compliance | Search (customer_id required) | FR-017 |
| GET | /ops/v1/cards/{id} | support, compliance | Masked card + holds + flags | FR-017 |
| POST | /ops/v1/cards/{id}/holds | compliance | Place hold `{reason}` | FR-018 |
| POST | /ops/v1/holds/{hold_id}/release | compliance (≠ placer) | Release `{reason}` | FR-019 |
| GET | /ops/v1/velocity-flags?status=open | compliance | Review queue | FR-021 |
| POST | /ops/v1/velocity-flags/{id}/review | compliance | Mark reviewed `{note}` | FR-021 |
| GET | /ops/v1/audit?from=&to=&customer_id=&card_id=&cursor= | compliance | Browse audit, ≤ 31 days | FR-022 |
| POST | /ops/v1/audit-exports | compliance | Start export `{from, to, filter, format: csv|jsonl}` | FR-022 |
| GET | /ops/v1/audit-exports/{id} | compliance (requester) | Status + single-use link (15 min) | FR-022 |

Every ops read of a single card writes an `ops.card_viewed` audit record (who looked at whom).

Errors in addition to the customer list:

| HTTP | code | When |
|------|------|------|
| 403 | `forbidden` | Role lacks permission (audited as `access.denied`) |
| 403 | `four_eyes_violation` | Releaser placed the hold |
| 409 | `hold_already_open` | Card already on hold |
| 409 | `card_closed` | Hold on closed card |
| 422 | `range_too_large` | Audit range > 31 days |
| 422 | `reason_required` | Reason missing or < 10 chars |
