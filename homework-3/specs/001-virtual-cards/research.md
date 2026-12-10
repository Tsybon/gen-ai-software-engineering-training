# Research: Virtual Cards

Phase 0 output. Each entry: decision, rationale, alternatives. No open questions remain.

## R1. Where card state is read during authorization

- **Decision**: Read card status, hold flag, limits, and spend counters from the PostgreSQL
  primary inside one short transaction. No cache on this path.
- **Rationale**: Freeze, close, and hold must affect the next authorization (constitution V,
  VIII). A primary read gives read-your-write with no invalidation logic. 300 auth/s is a
  small load for one PostgreSQL primary with indexed lookups.
- **Alternatives**: Redis cache of card state (rejected: stale reads break SC-002);
  read replica (rejected: replication lag breaks freeze visibility).

## R2. Spend counting under concurrency

- **Decision**: One row per card per window in `spend_counters`. The authorization
  transaction locks the card's daily and monthly rows (`SELECT … FOR UPDATE`, ordered daily
  then monthly to avoid deadlocks), checks limits, increments, and writes the decision.
  `SET LOCAL statement_timeout = '80ms'` and `lock_timeout = '50ms'`; any timeout → decline.
- **Rationale**: Two parallel purchases on one card must not both pass a limit check that only
  one fits (lost update). Row locks give a simple, provable rule.
- **Alternatives**: Optimistic counter with retry (rejected: retries eat the latency budget);
  summing transactions on each request (rejected: O(n) per authorization).

## R3. Idempotency

- **Decision**: Table `idempotency_keys` with unique `(customer_id, key)`, SHA-256 of the
  canonical request body, stored status and body, `expires_at = now() + 24h`. The key row is
  inserted in the same transaction as the change. A second request with the same key waits on
  the unique index, then returns the stored response. Different body → 422.
- **Rationale**: Exactly-once effect for mobile retries (FR-027) without a separate store.
- **Alternatives**: Redis `SETNX` (rejected: not atomic with the database change).

## R4. Concurrent changes on one card

- **Decision**: `cards.version` integer. Clients send `If-Match: "<version>"` on changes.
  Server locks the row (`FOR UPDATE`), compares, applies, increments. Mismatch → 409
  `card_version_conflict`.
- **Rationale**: Deterministic winner, visible to the client (FR-028).
- **Alternatives**: Last write wins (rejected: silent lost update on limits).

## R5. Tamper-evident audit trail

- **Decision**: `audit_log` table, append-only. `record_hash = SHA-256(prev_hash ‖ canonical
  JSON of record)`. Appends take `pg_advisory_xact_lock(<audit chain id>)` to serialize the
  chain. The application role has `INSERT, SELECT` only; a trigger rejects `UPDATE/DELETE`.
  Daily job verifies the chain and writes the day's last hash to WORM object storage.
- **Rationale**: Meets constitution II and FR-024. Audit writes follow state changes
  (tens per second), so a serialized chain fits. Authorization decisions go to their own
  table, not the chain, so the hot path never takes the audit lock.
- **Alternatives**: Per-card chains (rejected: export verification harder); external ledger
  database (rejected: extra system for a homework-sized service).

## R6. Card issuance with the processor

- **Decision**: Insert card as `Pending` and commit. Call processor `create card` with our
  card ID as the processor's idempotency key, timeout 10 s. Success → `Active` with token and
  last 4. Timeout or error → `Failed`. Reconciliation job every 5 min lists processor cards
  created in the last 24 h and fixes mismatches (cancels orphans at the processor).
- **Rationale**: No external call inside a database transaction; no orphan cards (E24, E27,
  FR-030).
- **Alternatives**: Outbox-only async issuance (rejected: customer waits with no result).

## R7. Close card at the processor

- **Decision**: Close sets `Closed` in our database immediately (authorizations decline at
  once) and writes an outbox event `card.closed`. A relay sends "terminate card" to the
  processor with retries (exponential backoff, max 24 h), then alerts.
- **Rationale**: Customer-visible effect is instant; processor sync is reliable and retried.

## R8. Inbound processor traffic

- **Decision**: Authorization webhook and transaction event webhook over mTLS plus an HMAC
  signature header with timestamp (reject if older than 5 min). Events deduplicated by
  unique `processor_event_id`; status ordering by `processor_sequence`.
- **Rationale**: Two independent checks for a money path; replay protection (E14).

## R9. Authentication and authorization

- **Decision**: Customers: bank OIDC access token (JWT, `sub` = customer ID). Ops users:
  corporate SSO with group claims mapped to `support_agent` or `compliance_officer`.
  Permission checks in one policy module; every endpoint declares its required role.
  Cross-customer card access returns 404 (FR-026).
- **Alternatives**: Per-endpoint ad hoc checks (rejected: easy to miss one).

## R10. Rate limiting

- **Decision**: Bank API gateway enforces per-subject limits (30 changes/min, 120 reads/min).
  Reveal limit (5/hour) is enforced in the service with a counter row, because it is a
  security control and must hold even if gateway config drifts.
- **Alternatives**: Redis token bucket inside the service (rejected: new dependency).

## R11. Transaction list pagination

- **Decision**: Keyset pagination on `(occurred_at DESC, id DESC)`; opaque base64url cursor
  holding both values; `limit` default 50, max 100.
- **Rationale**: Stable under inserts (US4 scenario 3); index-only scans meet p95 200 ms.

## R12. Card data protection in logs

- **Decision**: A logging filter redacts any 13–19 digit sequence passing Luhn to
  `[REDACTED_PAN]` and counts redactions as a metric (alert if > 0). CI scans test-run logs
  with the same detector and fails the build on any hit.
- **Rationale**: Defense in depth for constitution I; we never receive PANs, so any hit is a
  bug or an attack.

## R13. Audit export

- **Decision**: Asynchronous export job. `POST` creates a job; a worker streams rows by keyset
  into CSV or JSON Lines in object storage; a manifest holds the first and last hash; result
  link is single-use and valid 15 min. Range ≤ 31 days.
- **Rationale**: 1 M records in ≤ 5 min (SC-008) without holding an HTTP request open.

## R14. Observability

- **Decision**: OpenTelemetry traces for every request, RED metrics per endpoint, histogram
  `authorization_decision_seconds`, counters for decline reasons, idempotent replays,
  409 conflicts, PAN redactions, audit chain verification result. Logs are JSON with
  `request_id`, `customer_id`, `card_id` only.
