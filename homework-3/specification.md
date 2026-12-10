# Virtual Cards Specification

> Read this file, then build the low-level tasks so that the high-level and mid-level
> objectives are met. Source of truth for detail: `specs/001-virtual-cards/`.
> Project rules: `.specify/memory/constitution.md`, `agents.md`, `.claude/CLAUDE.md`.

## 1. High-Level Objective

Retail customers of the bank control virtual payment cards in the app. They issue, freeze,
limit, and close cards without a call to support. The service audits every change, and
compliance can see it.

**Scope boundary**: virtual card lifecycle, limits, transaction history, and the compliance
view for one currency (UAH). Physical cards, PIN, KYC, disputes, and FX are out of scope.

## 2. Actors

| Actor | Channel | Can do |
|-------|---------|--------|
| Cardholder | Mobile/web app (bank login) | Own cards only: issue, view, reveal, freeze, limits, transactions, close |
| Support agent | Ops console (SSO) | Search and view masked card data. No changes |
| Compliance officer | Ops console (SSO) | Place and release holds (four eyes), review flags, view and export audit |
| Card processor | mTLS + signed webhooks | Ask for authorization decisions, send transaction events |

## 3. Mid-Level Objectives

Each objective says what changes in the world when it succeeds and how we check it.
Full requirements: `specs/001-virtual-cards/spec.md` (FR-001…FR-031).

| ID | Objective (observable outcome) | Requirements | Verified by |
|----|--------------------------------|--------------|-------------|
| MO-1 | A verified customer has a working card in under 30 s and never more than 5 open cards. | FR-001–004, FR-030 | e2e US1. Integration 5-card limit. Retry storm (0 duplicates) |
| MO-2 | After the customer presses Freeze, no new purchase is approved (≥ 1 s after confirmation). Unfreeze restores spending. | FR-005, FR-007, FR-011, FR-014 | Freeze→authorize integration test. SC-002 load check |
| MO-3 | No purchase is approved above any per-transaction, daily, or monthly limit, even under parallel purchases. | FR-008–013 | Boundary + property tests. 50-parallel-auth test → exact count |
| MO-4 | The customer sees every purchase, refund, and reversal once, newest first, within 5 s. | FR-015, FR-016, FR-031 | Event dedupe tests. Paging test. Lag metric |
| MO-5 | A compliance officer can block any card at once. Only a second officer can unblock it. | FR-018–021 | Four-eyes integration test. DB constraint test |
| MO-6 | Every change and every denied access attempt has exactly one tamper-evident audit record that compliance can export. | FR-022–024 | Audit reconciliation. Chain verify. Export ≤ 5 min |
| MO-7 | Card numbers, CVV, and expiry never exist in our systems, logs, or exports. | FR-004, FR-025 | PAN scan in CI and in production logs (0 hits) |
| MO-8 | Retries and concurrent requests never create duplicates or lost updates. | FR-027, FR-028 | Idempotency and version-conflict tests |

## 4. Non-Functional Requirements and Policy

### 4.1 Security

- Card data boundary: we store the processor token and last 4 digits only. Full details are
  shown in the processor-hosted view, opened by a single-use token valid 60 s.
- Customers: bank OIDC token. Ops users: corporate SSO with role groups. Processor: mTLS plus
  HMAC signature with a 300 s replay window.
- Access to another customer's card returns 404 (no existence leak) and is audited.
- Secrets come from the secret manager. Processor HMAC secret rotates every 90 days.

### 4.2 Privacy

- Logs, traces, and metrics carry only `customer_id`, `card_id`, `request_id`, `ops_user_id`.
  No names, phones, emails, tokens, or request bodies.
- A Luhn-based filter redacts 13–19 digit numbers in logs. Any redaction raises an alert.
- Support agents see masked data only. Every ops card view writes `ops.card_viewed`.

### 4.3 Audit and compliance

- One audit record per state change, in the same database transaction.
- Fields: actor, role, action, target, before, after, reason, request ID, UTC time.
- The audit log is append-only with a SHA-256 hash chain. The database blocks UPDATE and DELETE.
- A daily job verifies the chain and anchors the last hash in WORM storage.
- Retention is 7 years (assumed).
- Ops actions (hold, release, flag review) need a reason of 10–500 characters.
- Four eyes: only a different compliance officer can release a hold.

### 4.4 Reliability

| Target (assumed) | Value | Why |
|------------------|-------|-----|
| Authorization availability | 99.95% monthly (≈ 22 min downtime) | Card payments are the core customer promise |
| Customer and ops API availability | 99.9% monthly | Management actions can wait minutes. Payments cannot |
| Data loss on failover (RPO) | 0 committed changes | Synchronous standby. Money and audit records cannot be lost |
| Recovery (RTO) | ≤ 15 min | Standard for tier-1 banking services |
| Behavior during outage | Every authorization declines | Fail closed: a decline is safer than a wrong approval |

### 4.5 Performance (assumed targets)

| Metric | Target | Why this number |
|--------|--------|-----------------|
| Authorization decision, server time | p99 ≤ 120 ms | Leaves 30 ms for network inside the 150 ms promise to the processor |
| Authorization round trip seen by the processor | p99 ≤ 150 ms | Card schemes give the issuer chain a few seconds. The processor needs most of it for its own work and retries |
| Customer reads (list, details, transactions page) | p95 ≤ 200 ms | Feels instant on mobile. Reachable with indexed lookups |
| Customer writes (issue excluded) | p95 ≤ 400 ms | Row lock + audit + outbox in one transaction |
| Card issue | p95 ≤ 3 s, hard timeout 10 s | Depends on the processor's create-card call |
| Freeze/close/hold effect on authorization | ≤ 1 s | Read from primary, no cache: effect is immediate after commit |
| New transaction visible to customer | p95 ≤ 5 s | Event ingest is a single insert |
| Peak load | 300 authorizations/s, 2 M open cards | ≈ 3× expected peak for 1 M customers |
| Pagination | Cursor, 50 default, 100 max | Stable under inserts. Bounded response size |
| Rate limits per customer | 30 changes/min, 120 reads/min, 5 reveals/hour | Stops scripted abuse. Far above real use |
| Audit export | ≤ 31 days per request, 1 M rows ≤ 5 min | Inspection-sized. Runs as a background job |

All numbers are **assumed targets** for a mid-size retail bank. A load test (task LT-1) must
confirm them before release.

## 5. Implementation Notes

Rules an implementer or an AI agent must not break.

1. **Money**: integer minor units + ISO 4217 code (`{"amount": 15000, "currency": "UAH"}` is
   150.00 UAH). No `float`, no `Decimal` in the domain model. Display formatting lives in clients.
2. **Limits**: each limit is optional, from 0 to 1 000 000.00 UAH. Per-transaction ≤ daily ≤
   monthly when both sides are set. Zero means "decline every purchase". Exactly at the limit
   is approved.
3. **Time windows**: Europe/Kyiv calendar day and month, computed from the authorization time
   (`occurred_at`), not the server clock. Store all timestamps in UTC.
4. **IDs**: UUIDv7 for our IDs. Processor IDs are opaque strings. Never expose database
   sequence numbers.
5. **Idempotency**: every change requires `Idempotency-Key` (UUID). Replay within 24 h returns
   the first response. Same key with a different body → 422 `idempotency_key_reused`.
6. **Concurrency**: changes on a card require `If-Match: "<version>"`. The service locks the
   row, compares the version, applies, increments. Stale → 409 `card_version_conflict`.
7. **One transaction per change**: lock → check → apply → audit record → outbox event →
   idempotency response → commit. No external call inside an open database transaction.
8. **Authorization order of checks**: unknown token → closed → hold → frozen → currency →
   per-transaction → daily → monthly. The first failed check gives the reason code.
9. **Fail closed**: lock timeout 50 ms, statement timeout 80 ms, total budget 120 ms. Any
   timeout or unexpected error → decline with `decision_timeout`.
10. **Card states**: `pending → active ⇄ frozen → closed`. `pending → failed` after 10 s
    without processor confirmation. `closed` and `failed` are final. A hold is a flag on
    `active` or `frozen`. While it is set, every cardholder change except freeze returns 423.
11. **Errors**: one envelope `{"error": {"code", "message", "request_id", "details"}}`.
    Messages are safe to show to users and never echo input values.
12. **Events**: the service deduplicates processor events by `event_id` and orders them by
    `sequence`.
    Reversals and refunds reduce the spend counter of the original window.

Detailed design: `specs/001-virtual-cards/research.md` (14 decisions with rejected
alternatives), `data-model.md`, `contracts/`.

## 6. Edge Cases and Failure Modes

| # | Situation | Expected behavior (user-visible) | Audit / compliance | MO |
|---|-----------|----------------------------------|--------------------|----|
| E1 | Issue request retried with same key | One card. Retry returns the same response | One `card.issued` | MO-8 |
| E2 | Same key, different body | 422 `idempotency_key_reused` | Logged with request ID | MO-8 |
| E3 | Freeze and unfreeze at the same time | One applies. Other gets 409 "card changed, reload" | Only applied change audited | MO-2, MO-8 |
| E4 | Two limit updates race | Stale one gets 409. No lost update | Only applied change audited | MO-3, MO-8 |
| E5 | Authorization during freeze commit | Uses committed state. After confirmation every decision declines | Decision stores card version | MO-2 |
| E6 | Database slow during authorization | Decline `decision_timeout` | Counted. Alert if > 0.1% | MO-2 |
| E7 | Unknown card token | Decline `unknown_card` | Security event | MO-7 |
| E8 | Limit = 0 | Saved. Every purchase declined | Limit change audited | MO-3 |
| E9 | Negative, fractional, or too large limit | 400 with field name | None | MO-3 |
| E10 | Daily > monthly, or per-transaction > daily | 422 `limits_inconsistent` naming both values | None | MO-3 |
| E11 | Limit lowered below today's spend | Saved. Next purchases declined | Audited with before/after | MO-3 |
| E12 | Purchase at 23:59:59 vs 00:00:01 Kyiv | Counted in the window of its own time | — | MO-3 |
| E13 | Refund or reversal | Spend of the original window reduced | Event stored | MO-3, MO-4 |
| E14 | Duplicate or out-of-order event | Stored once. Final status by sequence | Duplicate counted in metrics | MO-4 |
| E15 | Event for a closed card | Stored and shown | — | MO-4 |
| E16 | Customer opens another customer's card | 404 "not found" | `access.denied` record | MO-6 |
| E17 | Support agent tries to change or reveal | 403 | `access.denied` record | MO-5, MO-7 |
| E18 | Officer releases own hold | 403 `four_eyes_violation` | Attempt audited | MO-5 |
| E19 | Hold on closed, pending, or failed card | 409 | — | MO-5 |
| E20 | Reveal link reused or older than 60 s | Processor view refuses. Retry offered | Reveal attempts audited | MO-7 |
| E21 | ≥ 3 cards issued in 24 h or ≥ 10 freeze toggles in 1 h | Action succeeds. Customer flagged | `velocity.flagged`, review queue | MO-5 |
| E22 | Customer with 5 cards closes one | Can issue a new card at once | — | MO-1 |
| E23 | No cards or no transactions | Empty state with next action, not an error | — | MO-1, MO-4 |
| E24 | Processor down during issue | 503 "try again later". No half-created card shown | Failure logged | MO-1 |
| E25 | Audit export with no records | Empty file with header. Chain still verifies | Export audited | MO-6 |
| E26 | Rate limit exceeded | 429 with `Retry-After`. Nothing changed | ≥ 10/min logged as security event | MO-8 |
| E27 | Processor never confirms a new card | After 10 s card `failed` and hidden. Retry allowed | `card.issue_failed`. Reconciliation every 5 min | MO-1 |
| E28 | Cardholder unfreezes, edits limits, or closes during a hold | 423 "card is under review, contact support" | Attempt audited | MO-5 |

## 7. Verification

How we know each objective is met. Test files are listed in `specs/001-virtual-cards/tasks.md`.

| Layer | What it proves | Objectives |
|-------|----------------|------------|
| Unit tests (pure domain) | Money rules, Kyiv windows (incl. DST days), state machine, limit validation (property-based), decision order | MO-2, MO-3, MO-8 |
| Integration tests (real PostgreSQL in testcontainers) | Row locks, idempotency, audit chain and DB guards, four eyes, event dedupe, paging | MO-1–MO-8 |
| Contract tests (schemathesis) | Every endpoint and error code matches `contracts/` | All |
| e2e tests (processor simulator) | User stories US1–US7 end to end | MO-1–MO-6 |
| Load test (k6) | Performance table in §4.5 at 300 auth/s for 10 min | MO-2, MO-3 |
| Retry storm | 1 000 repeated requests → 1 effect | MO-8 |
| Reconciliation | Every change in an e2e run has exactly one audit record | MO-6 |
| PAN scan | 0 Luhn-valid 13–19 digit numbers in test and production logs | MO-7 |
| Failover drill | RPO 0, RTO ≤ 15 min, only declines during outage | §4.4 |
| Compliance review | Each edge case E1–E28 links to a passing test. Signed off by compliance | All |

**Release gate**: all of the above green, domain/service coverage ≥ 80%, compliance sign-off.

## 8. Context

### Beginning context

- `homework-3/TASKS.md`, `homework-3/specification-TEMPLATE-example.md` (the brief).
- Existing (hypothetical) bank platform: OIDC login with verified customers, corporate SSO,
  API gateway with per-subject rate limits, Kubernetes, PostgreSQL 16 service, secret manager,
  WORM object storage, OpenTelemetry collector.
- A contracted card processor with a sandbox: create card, reveal token, terminate card, list
  cards, authorization webhook, event webhook.
- No virtual card code, tables, or data exist.

### Ending context

- Service `vcards` deployed with routes `/v1` (customers), `/ops/v1` (ops),
  `/processor/v1` (webhooks) and workers: outbox relay, reconciliation, audit export,
  audit anchor.
- Database tables: `cards`, `spend_counters`, `authorization_decisions`, `transactions`,
  `compliance_holds`, `velocity_flags`, `audit_log`, `idempotency_keys`, `outbox`,
  `reveal_counters`, `export_jobs` (see `data-model.md`).
- Code layout as in `specs/001-virtual-cards/plan.md`. Tests under `tests/` (unit,
  integration, contract, e2e). Load test `load/authorization.js`. Tools `pan_scan`,
  `audit_verify`.
- Dashboards and alerts for §4.4–4.5. Runbooks for processor outage, chain break, PAN found,
  hold dispute. Signed compliance review.

## 9. Low-Level Tasks

24 slices grouped by objective. Each slice expands to the numbered tasks (T0xx) in
`specs/001-virtual-cards/tasks.md`, where tests come first.

### F-1. Money and time primitives (MO-3)

**Prompt**: "Create `Money` (int minor units + currency) and Kyiv day/month window functions.
Write the tests first."
**Files**: `src/vcards/domain/money.py`, `src/vcards/domain/windows.py`
**Functions**: `Money`, `day_window(ts)`, `month_window(ts)`
**Details**: reject `float`/`Decimal`. Arithmetic only for equal currencies. Windows from
`occurred_at` converted to Europe/Kyiv.
**Done when**: tests for DST days (2026-03-29, 2026-10-25), midnight, and month end pass.
→ T005–T008

### F-2. Database schema (all MOs)

**Prompt**: "Create the initial Alembic migration from data-model.md."
**File**: `migrations/versions/0001_initial.py`
**Details**: enums, limit CHECKs, partial index for open cards, partial unique index for one
open hold per card, `CHECK (released_by <> placed_by)`.
**Done when**: upgrade/downgrade clean. Schema matches data-model.md. → T009

### F-3. Audit trail (MO-6)

**Prompt**: "Implement append-only hash-chained audit with database guards."
**Files**: `src/vcards/services/audit.py`, `migrations/versions/0002_audit_guard.py`
**Functions**: `AuditService.append()`, `AuditService.verify(range)`
**Details**: advisory lock for the chain. App role has INSERT/SELECT only. Trigger rejects
UPDATE/DELETE/TRUNCATE.
**Done when**: a modified row makes `verify` fail. `UPDATE audit_log` as app role errors.
→ T010–T011

### F-4. Idempotency (MO-8)

**Prompt**: "Implement the idempotency key store as a FastAPI dependency."
**File**: `src/vcards/infra/idempotency.py`
**Details**: unique `(subject_id, key)`. SHA-256 of method + path + body. Stored response.
24 h expiry.
**Done when**: replay returns stored response. Different body → 422. Two concurrent requests
with one key → one effect. → T012–T013

### F-5. Security, roles, logging (MO-6, MO-7)

**Prompt**: "Implement token validation, role policy, and PAN-redacting JSON logging."
**Files**: `src/vcards/infra/security.py`, `src/vcards/infra/logging.py`
**Done when**: policy matrix test covers every endpoint × role. A log line with
`4111111111111111` prints `[REDACTED_PAN]`. Denied calls write `access.denied`. → T014–T016

### F-6. Errors, outbox, telemetry (all MOs)

**Files**: `src/vcards/api/errors.py`, `src/vcards/infra/outbox.py`, `src/vcards/infra/telemetry.py`
**Done when**: every error code in `contracts/` has a mapping test. Failed outbox sends retry
with backoff. Spans carry `request_id` and no bodies. → T017–T019

### C-1. Issue card (MO-1)

**Prompt**: "Implement card issue: pending row, processor call outside the transaction,
active or failed."
**Files**: `src/vcards/services/cards.py`, `src/vcards/infra/processor_client.py`
**Function**: `CardService.issue()`
**Done when**: 6th open card → 409 `card_limit_reached`. Processor timeout → `failed`, hidden,
503. Same key twice → one card. → T020–T024

### C-2. View and reveal (MO-1, MO-7)

**Function**: `CardService.list()`, `get()`, `create_reveal_session()`
**Done when**: other customer's card → 404 + `access.denied`. 6th reveal in an hour → 429.
Response never contains more than last 4. → T025–T027

### C-3. Reconciliation (MO-1)

**File**: `src/vcards/workers/reconcile.py`
**Done when**: an orphan card at the processor is cancelled within 5 min. → T024

### C-4. State machine (MO-2, MO-5)

**File**: `src/vcards/domain/card.py`
**Done when**: table test covers every status × action pair, including hold rules. → T028, T031

### C-5. Freeze and unfreeze (MO-2)

**Function**: `CardService.freeze()`, `unfreeze()`
**Done when**: authorization ≥ 1 s after freeze → `card_frozen`. Repeat freeze writes no
audit record. Concurrent freeze/unfreeze → one 409. → T030, T033

### A-1. Authorization webhook (MO-2, MO-3)

**Prompt**: "Implement the processor authorization endpoint with a 120 ms budget, fail closed."
**Files**: `src/vcards/api/processor.py`, `src/vcards/services/authorization.py`,
`src/vcards/domain/authorization.py`
**Function**: `decide(card, limits, counters, request)` (pure), `AuthorizationService.handle()`
**Details**: HMAC + mTLS. Dedupe by `auth_id`. Check order from §5 note 8.
**Done when**: simulated 200 ms DB stall → `decline/decision_timeout`. Same `auth_id` twice →
same answer, spend counted once. → T029, T032, T034

### A-2. Limits (MO-3)

**Files**: `src/vcards/domain/limits.py`, `src/vcards/services/cards.py`
**Function**: `validate_limits()`, `CardService.set_limits()`
**Done when**: property tests reject every invalid set. Stale `If-Match` → 409, limits
unchanged. → T036, T039, T040

### A-3. Spend counters under concurrency (MO-3)

**Prompt**: "Lock day then month counter rows, check, increment, in the authorization transaction."
**Done when**: 50 parallel 100 UAH purchases on a 1 000 UAH daily limit → exactly 10
approvals. Server p99 ≤ 120 ms in the benchmark. → T037, T038, T041

### T-1. Event ingest (MO-4)

**File**: `src/vcards/services/transactions.py`
**Done when**: duplicate event stored once. Out-of-order events end in the right status.
Refund reduces the original window's spend. → T042, T043, T045

### T-2. Transaction list (MO-4)

**Done when**: 120 items in 3 pages with no repeats while new items arrive. Empty state for
no data. Tampered cursor → 400. Lag metric emitted. → T044, T046, T047

### H-1. Compliance hold (MO-5)

**File**: `src/vcards/services/holds.py`, `src/vcards/api/ops.py`
**Function**: `HoldService.place()`, `HoldService.release()`
**Done when**: hold blocks authorization, unfreeze, limits, close (423). Freeze is a no-op.
Self-release → 403. Release restores prior status. Reason required. → T048–T051

### H-2. Velocity flags (MO-5)

**File**: `src/vcards/services/velocity.py`
**Done when**: 3rd issue in 24 h and 10th toggle in 1 h each create one open flag. The
customer action still succeeds. → T035, T059

### L-1. Close card (MO-1, MO-2)

**Done when**: later authorization → `card_closed`. Changes → 409 `card_closed`. Slot freed.
Processor terminate retried until it succeeds. → T052, T053

### O-1. Support search (MO-6, MO-7)

**Done when**: masked results only. Any change or reveal → 403 + audit. Each card view
writes `ops.card_viewed`. → T054–T056

### O-2. Audit browse and export (MO-6)

**Files**: `src/vcards/workers/audit_export.py`, `src/vcards/workers/audit_anchor.py`
**Done when**: > 31 days → 422. Export manifest hashes verify. 1 M rows ≤ 5 min. Daily
anchor job fails and alerts on a modified row. → T057, T058, T060

### LT-1. Load and resilience (§4.4, §4.5)

**Files**: `load/authorization.js`, `docs/drills/failover.md`
**Done when**: k6 report meets every target in §4.5. Failover drill shows RPO 0, RTO ≤ 15 min,
no approvals during outage. → T061, T068

### Q-1. Safety nets (MO-6, MO-7, MO-8)

**Files**: `tests/e2e/test_retry_storm.py`, `tests/e2e/test_audit_reconciliation.py`,
`tools/pan_scan.py`, `deploy/gateway/rate-limits.yaml`
**Done when**: 0 duplicates in retry storm. Audit diff empty. PAN scan 0 hits. 31st change in
a minute → 429. → T062–T065

### Q-2. Operations readiness (§4.3, §4.4)

**Files**: `deploy/observability/alerts.yaml`, `docs/runbooks/`
**Done when**: every alert has a runbook with owner, first 3 steps, escalation. → T066, T067

### Q-3. Compliance sign-off (all MOs)

**File**: `docs/compliance/review-001.md`
**Done when**: every edge case E1–E28 links to a passing test and compliance signs.
→ T069, T070
