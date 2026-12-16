# Data Model: Virtual Cards

PostgreSQL 16. All IDs are UUIDv7 (time-ordered) unless stated. All timestamps are
`timestamptz` in UTC. All money is `bigint` minor units + `char(3)` ISO 4217 code.

## cards

| Field | Type | Rules |
|-------|------|-------|
| id | uuid PK | public card ID |
| customer_id | text | from bank identity; indexed |
| processor_token | text, nullable, unique | set when Active; never a PAN |
| last4 | char(4), nullable | digits only |
| nickname | varchar(30), nullable | 1–30 chars, trimmed, no control characters |
| status | enum | `pending`, `active`, `frozen`, `closed`, `failed` |
| status_before_hold | enum, nullable | restore target on hold release |
| on_hold | boolean | default false |
| currency | char(3) | `UAH` |
| per_txn_limit, daily_limit, monthly_limit | bigint, nullable | 0 ≤ v ≤ 100 000 000; NULL = no limit |
| version | integer | starts at 1; +1 on every change |
| created_at, updated_at, closed_at | timestamptz | |

Constraints: `CHECK (per_txn_limit <= daily_limit)` when both set; same for
per_txn ≤ monthly and daily ≤ monthly. Partial index on `(customer_id) WHERE status IN
('pending','active','frozen')` for the 5-card rule.

### Status transitions

```text
pending ──processor ok──▶ active ◀──unfreeze── frozen
   │                        │ └────freeze─────▶  │
   └──timeout/error──▶ failed                    │
active / frozen ──close──▶ closed (terminal)  ◀──┘
```

`on_hold = true` can be set on `active` or `frozen`. While on hold: cardholder unfreeze, limit changes,
and close return 423 `card_on_hold` (constitution VI); freeze returns 200 with no change
(spending is already blocked); every
authorization declines with `compliance_hold`. Release restores `status_before_hold`.

## spend_counters

| Field | Type | Rules |
|-------|------|-------|
| card_id | uuid FK | |
| window | enum | `day`, `month` |
| window_start | date | Kyiv-local date (day) or first day of month |
| spent | bigint | ≥ 0 |

PK `(card_id, window, window_start)`. Rows older than 2 months are archived.

## authorization_decisions

| Field | Type | Rules |
|-------|------|-------|
| id | uuid PK | |
| processor_auth_id | text unique | dedupe of retried authorization calls |
| card_id | uuid, nullable | null for unknown token |
| amount, currency | bigint, char(3) | amount > 0 |
| merchant_name, mcc | text, char(4) | |
| decision | enum | `approve`, `decline` |
| reason | enum, nullable | see spec FR-011 |
| card_version | integer | version used for the decision |
| decided_at | timestamptz | |
| latency_ms | integer | |

## transactions

| Field | Type | Rules |
|-------|------|-------|
| id | uuid PK | |
| card_id | uuid FK | indexed with `(card_id, occurred_at DESC, id DESC)` |
| processor_event_id | text unique | dedupe |
| processor_sequence | bigint | ordering of events for one purchase |
| purchase_ref | text | groups authorized/cleared/reversed/refunded |
| type | enum | `authorized`, `cleared`, `reversed`, `refunded` |
| amount, currency | bigint, char(3) | |
| merchant_name, mcc | text, char(4) | |
| occurred_at, received_at | timestamptz | |

## compliance_holds

| Field | Type | Rules |
|-------|------|-------|
| id | uuid PK | |
| card_id | uuid FK | at most one open hold per card (partial unique index) |
| placed_by, placed_reason, placed_at | text, text(10–500), timestamptz | |
| released_by, released_reason, released_at | nullable | `CHECK (released_by <> placed_by)` |

## velocity_flags

| Field | Type | Rules |
|-------|------|-------|
| id | uuid PK | |
| customer_id | text | |
| rule | enum | `issue_burst_24h`, `freeze_toggle_1h` |
| triggered_at | timestamptz | |
| review_status | enum | `open`, `reviewed` |
| reviewed_by, reviewed_at | nullable | |

One open flag per customer per rule (partial unique index); repeats update `triggered_at`.

## audit_log

| Field | Type | Rules |
|-------|------|-------|
| seq | bigint identity PK | chain order |
| id | uuid | |
| occurred_at | timestamptz | |
| actor_id, actor_role | text, enum | role ∈ cardholder, support_agent, compliance_officer, processor, system |
| action | text | e.g. `card.frozen`, `limits.updated`, `hold.placed`, `access.denied` |
| target_type, target_id | text | |
| before, after | jsonb | masked: never card data |
| reason | text, nullable | required for ops actions |
| request_id | text | |
| prev_hash, record_hash | char(64) | SHA-256 hex |

Grants: application role `INSERT, SELECT`; trigger blocks `UPDATE`, `DELETE`, `TRUNCATE`.
Retention 7 years; monthly partitions; old partitions moved to cold storage, never edited.

## idempotency_keys

| Field | Type | Rules |
|-------|------|-------|
| subject_id | text | customer or ops user ID |
| key | varchar(64) | client UUID |
| request_hash | char(64) | SHA-256 of method + path + canonical body |
| response_status, response_body | int, jsonb | |
| expires_at | timestamptz | created + 24 h |

PK `(subject_id, key)`. Hourly purge of expired rows.

## outbox

| Field | Type | Rules |
|-------|------|-------|
| id | bigint identity PK | |
| topic | text | `card.closed`, `card.issued`, `velocity.flagged`, … |
| payload | jsonb | no card data |
| created_at, sent_at, attempts, last_error | | relay retries with backoff |

## reveal_counters, export_jobs

- `reveal_counters(customer_id, hour_start, count)` — enforces 5 reveals/hour.
- `export_jobs(id, requested_by, from, to, filter, format, status, object_key, first_hash,
  last_hash, created_at, finished_at)`.
