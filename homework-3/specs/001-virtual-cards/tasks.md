---

description: "Task list for Virtual Cards"
---

# Tasks: Virtual Cards

**Input**: Design documents from `specs/001-virtual-cards/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Requested (constitution VII). In each story, test tasks come first and must fail
before the implementation tasks start.

**Organization**: Grouped by user story. Each task names the requirement it serves and ends
with a **Done when** line an implementer can check off.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on unfinished tasks)
- **[Story]**: user story from spec.md (US1–US7)

## Phase 1: Setup

- [ ] T001 Create project layout from plan.md with `pyproject.toml` (Python 3.12, uv), ruff, mypy --strict, pytest markers `unit|integration|contract|e2e` in `pyproject.toml`
  - Done when: `uv run pytest` and `uv run mypy src` run green on an empty package.
- [ ] T002 [P] Add CI pipeline: lint, type check, tests, coverage ≥ 80% on `src/vcards/domain` and `src/vcards/services`, PAN scan of test logs in `.github/workflows/ci.yml`, and second-reviewer rule for `domain/authorization.py`, `domain/limits.py`, `services/holds.py`, `services/audit.py` in `.github/CODEOWNERS` (SC-005, constitution gates)
  - Done when: a PR with a planted PAN in a test log fails CI; a PR touching `services/holds.py` needs two approvals.
- [ ] T003 [P] Add testcontainers PostgreSQL 16 fixture and transactional test session in `tests/conftest.py`
  - Done when: an integration test can create and roll back a table.
- [ ] T004 [P] Build processor simulator with modes `ok`, `slow`, `error`, `duplicate_events`, `out_of_order` in `tests/fakes/processor_sim.py`
  - Done when: each mode is selectable per test and covered by a self-test.

## Phase 2: Foundational (blocks all stories)

- [ ] T005 [P] Write unit tests for `Money` (int only, same-currency arithmetic, no floats, JSON shape) in `tests/unit/test_money.py` (constitution III)
  - Done when: tests fail because `Money` does not exist.
- [ ] T006 Implement `Money` value object in `src/vcards/domain/money.py`
  - Done when: T005 passes; constructing with `float` or `Decimal` raises `TypeError`.
- [ ] T007 [P] Write unit tests for Kyiv windows incl. DST change days and month end in `tests/unit/test_windows.py` (FR-010)
  - Done when: tests cover 2026-03-29, 2026-10-25, 23:59:59/00:00:01, Jan 31→Feb 1.
- [ ] T008 Implement `day_window(ts)` and `month_window(ts)` in `src/vcards/domain/windows.py`
  - Done when: T007 passes.
- [ ] T009 Create Alembic migration for all tables, enums, CHECKs, partial indexes from data-model.md in `migrations/versions/0001_initial.py`
  - Done when: upgrade and downgrade run clean on an empty database; `\d cards` matches data-model.md.
- [ ] T010 [P] Write integration tests: audit append, chain hash, UPDATE/DELETE rejected, chain verify detects a modified row in `tests/integration/test_audit.py` (FR-023, FR-024)
  - Done when: tests fail before T011.
- [ ] T011 Implement `AuditService.append()` (advisory lock, SHA-256 chain) and `verify(range)` in `src/vcards/services/audit.py`, plus DB trigger and grants in `migrations/versions/0002_audit_guard.py`
  - Done when: T010 passes; `UPDATE audit_log` as app role raises an error.
- [ ] T012 [P] Write integration tests for idempotency: replay returns stored response, different body → 422, concurrent same key → one effect in `tests/integration/test_idempotency.py` (FR-027)
  - Done when: tests fail before T013.
- [ ] T013 Implement idempotency store and FastAPI dependency in `src/vcards/infra/idempotency.py`
  - Done when: T012 passes; keys expire after 24 h (purge job tested with frozen time).
- [ ] T014 [P] Write unit tests for the role policy matrix (every endpoint × role → allow/deny) in `tests/unit/test_policy.py` (FR-017, FR-026)
  - Done when: matrix covers all endpoints in contracts/.
- [ ] T015 Implement OIDC/SSO token validation, role mapping, and policy module in `src/vcards/infra/security.py`
  - Done when: T014 passes; denied calls write `access.denied` audit records.
- [ ] T016 [P] Implement JSON logging with Luhn PAN redaction filter and redaction metric in `src/vcards/infra/logging.py`; tests in `tests/unit/test_logging_redaction.py` (FR-025)
  - Done when: a log call with `4111111111111111` outputs `[REDACTED_PAN]` and increments the metric.
- [ ] T017 [P] Implement error envelope and exception→HTTP mapping from contracts in `src/vcards/api/errors.py`
  - Done when: every code in contracts error tables has a mapping test.
- [ ] T018 [P] Implement transactional outbox table access and relay worker with backoff in `src/vcards/infra/outbox.py`
  - Done when: a failed send is retried with growing delay and `attempts` increases.
- [ ] T019 [P] Add OpenTelemetry tracing and RED metrics middleware in `src/vcards/infra/telemetry.py` (R14)
  - Done when: a request produces a span with `request_id` and no body attributes.

**Checkpoint**: foundation ready; user stories can start.

## Phase 3: User Story 1 — Issue and view a card (P1) 🎯 MVP

**Goal**: customer issues a card, sees it masked, reveals details in the processor view.
**Independent test**: issue → list → reveal for one test customer.

- [ ] T020 [P] [US1] Contract tests for `POST/GET /v1/cards`, `GET /v1/cards/{id}`, `POST /v1/cards/{id}/reveal-sessions` in `tests/contract/test_customer_cards.py`
  - Done when: schemathesis runs against contracts/customer-api.md shapes and fails (no routes yet).
- [ ] T021 [P] [US1] Integration tests: 5-card limit, 6th → 409, closed/failed cards not counted, retry with same key → one card in `tests/integration/test_issue_card.py` (FR-001, FR-002, E1, E22)
  - Done when: tests fail before T023.
- [ ] T022 [P] [US1] Integration tests: processor timeout → `failed` + hidden + 503; reconciliation cancels orphan in `tests/integration/test_issue_failure.py` (FR-030, E24, E27)
  - Done when: tests fail before T024.
- [ ] T023 [US1] Implement `CardService.issue()` (pending → processor call outside tx → active/failed, audit, outbox `card.issued`, velocity hook) in `src/vcards/services/cards.py`
  - Done when: T021 passes.
- [ ] T024 [US1] Implement processor client `create_card`, `create_reveal_token` with timeouts from contracts in `src/vcards/infra/processor_client.py` and reconciliation worker in `src/vcards/workers/reconcile.py`
  - Done when: T022 passes.
- [ ] T025 [US1] Implement list/get card queries returning masked representation in `src/vcards/services/cards.py` (FR-003, FR-026)
  - Done when: other customer's card returns 404 and writes one `access.denied` audit record (E16); response never has more than `last4`.
- [ ] T026 [US1] Implement reveal session with 5/hour counter and audit in `src/vcards/services/cards.py` (FR-004, FR-029)
  - Done when: 6th reveal in an hour → 429; token TTL 60 s asserted against simulator.
- [ ] T027 [US1] Add routes in `src/vcards/api/customer.py`
  - Done when: T020 passes.

## Phase 4: User Story 2 — Freeze and unfreeze (P1)

**Goal**: one-tap freeze blocks spending at the next authorization.
**Independent test**: freeze → authorization declined; unfreeze → approved.

- [ ] T028 [P] [US2] Unit tests for card state machine (all allowed and forbidden transitions, hold override) in `tests/unit/test_card_state.py` (FR-005–007, FR-020)
  - Done when: table-driven test covers every pair of status × action.
- [ ] T029 [P] [US2] Unit tests for `decide()` check order and reasons for status/hold in `tests/unit/test_authorization_status.py` (FR-011)
  - Done when: frozen → `card_frozen`, closed → `card_closed`, hold → `compliance_hold`, unknown → `unknown_card`, other currency → `currency_not_supported`.
- [ ] T030 [P] [US2] Integration test: freeze committed then authorization within 1 s → decline; concurrent freeze/unfreeze → one 409 in `tests/integration/test_freeze.py` (SC-002, E3, E5)
  - Done when: tests fail before T033.
- [ ] T031 [US2] Implement state machine in `src/vcards/domain/card.py`
  - Done when: T028 passes.
- [ ] T032 [US2] Implement `decide()` status part (pure function) in `src/vcards/domain/authorization.py`
  - Done when: T029 passes.
- [ ] T033 [US2] Implement freeze/unfreeze with `If-Match`, row lock, no-op on repeat (no duplicate audit) in `src/vcards/services/cards.py` and routes in `src/vcards/api/customer.py`
  - Done when: T030 passes; repeat freeze writes 0 audit records.
- [ ] T034 [US2] Implement authorization webhook (HMAC + mTLS check, 120 ms budget, lock/statement timeouts, dedupe by `auth_id`, decision row) in `src/vcards/api/processor.py` and `src/vcards/services/authorization.py` (FR-011, FR-014)
  - Done when: simulated DB stall of 200 ms → `decline/decision_timeout`; same `auth_id` twice → same answer.
- [ ] T035 [US2] Implement freeze-toggle velocity rule (≥ 10 in 1 h) in `src/vcards/services/velocity.py` (FR-021, E21)
  - Done when: 10th toggle creates one open flag and still succeeds.

## Phase 5: User Story 3 — Spending limits (P2)

**Goal**: purchases over any limit are declined.
**Independent test**: boundary authorizations around each limit.

- [ ] T036 [P] [US3] Property tests (hypothesis) for limit validation: ranges, int only, cross-limit consistency in `tests/unit/test_limits_validation.py` (FR-008, FR-009, E8–E10)
  - Done when: generated invalid sets are always rejected with the right code.
- [ ] T037 [P] [US3] Unit tests for limit decisions: below/at/above each limit, zero limit, reason order in `tests/unit/test_authorization_limits.py` (FR-011, FR-012)
  - Done when: "exactly at limit" approves; zero limit declines.
- [ ] T038 [P] [US3] Integration tests: parallel authorizations near the limit never overspend; Kyiv midnight reset; limit lowered below spend in `tests/integration/test_limits_concurrency.py` (E11, E12, R2)
  - Done when: 50 parallel 100-UAH auths on a 1 000-UAH daily limit → exactly 10 approvals.
- [ ] T039 [US3] Implement validation and decision rules in `src/vcards/domain/limits.py`
  - Done when: T036, T037 pass.
- [ ] T040 [US3] Implement `PUT /v1/cards/{id}/limits` with version check and audit before/after in `src/vcards/services/cards.py`, `src/vcards/api/customer.py`
  - Done when: stale `If-Match` → 409 and limits unchanged (E4).
- [ ] T041 [US3] Extend authorization service to lock spend counters (day then month), check, and increment in `src/vcards/services/authorization.py`
  - Done when: T038 passes; p99 of the decision stays ≤ 120 ms server time in the integration benchmark.

## Phase 6: User Story 4 — Transactions (P2)

**Goal**: newest-first list with stable paging.
**Independent test**: 120 transactions over 3 pages.

- [ ] T042 [P] [US4] Contract tests for `POST /processor/v1/events` and `GET /v1/cards/{id}/transactions` in `tests/contract/test_transactions.py`
  - Done when: tests fail before routes exist.
- [ ] T043 [P] [US4] Integration tests: duplicate and out-of-order events, refund/reversal reduce original window, cleared amount difference, event on closed card in `tests/integration/test_events.py` (FR-013, FR-015, E13–E15)
  - Done when: tests fail before T045.
- [ ] T044 [P] [US4] Integration tests: keyset paging, default 50, max 100, inserts during paging, empty state in `tests/integration/test_transaction_list.py` (FR-016, E23)
  - Done when: tests fail before T046.
- [ ] T045 [US4] Implement event ingest (signature, dedupe by `event_id`, sequence ordering, counter adjustments) in `src/vcards/services/transactions.py`, `src/vcards/api/processor.py`
  - Done when: T043 passes.
- [ ] T046 [US4] Implement transaction listing with opaque cursor in `src/vcards/services/transactions.py`, `src/vcards/api/customer.py`
  - Done when: T044 passes; tampered cursor → 400.
- [ ] T047 [US4] Add freshness metric `transaction_visible_lag_seconds` in `src/vcards/services/transactions.py` (FR-031, SC-012)
  - Done when: metric is emitted per event and has an alert rule at p95 > 5 s.

## Phase 7: User Story 6 — Compliance hold, four eyes (P2)

**Goal**: officers block a card; a second officer releases it.
**Independent test**: officer A holds; A cannot release; B releases.

- [ ] T048 [P] [US6] Contract tests for hold endpoints in `tests/contract/test_ops_holds.py`
  - Done when: tests fail before routes exist.
- [ ] T049 [P] [US6] Integration tests: hold blocks auth, unfreeze, limit change, and close (423), freeze is no-op, self-release → 403, release restores prior status, reason required, hold on closed → 409 in `tests/integration/test_holds.py` (FR-018–020, E18, E19)
  - Done when: tests fail before T050.
- [ ] T050 [US6] Implement `HoldService.place/release` with `status_before_hold`, audit with reason, outbox event in `src/vcards/services/holds.py`
  - Done when: T049 passes; DB `CHECK` also rejects self-release if the service check is bypassed.
- [ ] T051 [US6] Add ops hold routes in `src/vcards/api/ops.py`
  - Done when: T048 passes.

## Phase 8: User Story 5 — Close a card (P3)

**Goal**: permanent close; spending stops at once.
**Independent test**: close → auth declined → refund still stored.

- [ ] T052 [P] [US5] Integration tests: close from active/frozen, close on hold → 423, changes after close → 409 `card_closed`, slot freed, terminate sent via outbox with retries in `tests/integration/test_close.py` (FR-006, E22)
  - Done when: tests fail before T053.
- [ ] T053 [US5] Implement close (confirm flag, state, audit, outbox `card.closed`) in `src/vcards/services/cards.py`, route in `src/vcards/api/customer.py`, terminate relay in `src/vcards/infra/processor_client.py`
  - Done when: T052 passes; processor down for 1 h → terminate succeeds after recovery.

## Phase 9: User Story 7 — Support lookup and audit export (P3)

**Goal**: masked support search; verifiable audit export.
**Independent test**: support search shows masked data and cannot write; export verifies.

- [ ] T054 [P] [US7] Contract tests for ops search, audit browse, export endpoints in `tests/contract/test_ops_read.py`
  - Done when: tests fail before routes exist.
- [ ] T055 [P] [US7] Integration tests: support masked read, write/reveal → 403 + audit, `ops.card_viewed` recorded, range > 31 days → 422, empty range export in `tests/integration/test_ops_read.py` (FR-017, FR-022, E17, E25)
  - Done when: tests fail before T056.
- [ ] T056 [US7] Implement ops search and card view in `src/vcards/api/ops.py`
  - Done when: T055 search cases pass.
- [ ] T057 [US7] Implement audit browse with keyset paging in `src/vcards/api/ops.py`, `src/vcards/services/audit.py`
  - Done when: 31-day range pages without gaps.
- [ ] T058 [US7] Implement export worker (stream CSV/JSONL to WORM bucket, manifest with first/last hash, single-use 15-min link) in `src/vcards/workers/audit_export.py`
  - Done when: T055 export cases pass; 1 M-row fixture exports in ≤ 5 min (SC-008).
- [ ] T059 [US7] Implement velocity flag review queue routes in `src/vcards/api/ops.py` and issue-burst rule (≥ 3 issues / 24 h) in `src/vcards/services/velocity.py` (FR-021)
  - Done when: third issue in 24 h creates one open flag; review sets `reviewed_by`.
- [ ] T060 [US7] Implement daily chain verify + anchor to WORM in `src/vcards/workers/audit_anchor.py` and `tools/audit_verify.py`
  - Done when: a modified row in a test database makes the job fail and alert.

## Phase 10: Polish and cross-cutting

- [ ] T061 [P] k6 load scenario: 300 auth/s for 10 min with 2 M cards seeded; customer read/write mix in `load/authorization.js` (SC-003, SC-004, SC-011)
  - Done when: report shows auth p99 ≤ 150 ms, reads p95 ≤ 200 ms, writes p95 ≤ 400 ms, 0 errors.
- [ ] T062 [P] Retry-storm test: 1 000 repeated issue/limit/freeze requests with same keys in `tests/e2e/test_retry_storm.py` (SC-006)
  - Done when: 0 duplicate cards, 0 duplicate audit records.
- [ ] T063 [P] Audit reconciliation test: every state change in an e2e run has exactly one audit record in `tests/e2e/test_audit_reconciliation.py` (SC-007)
  - Done when: diff between changes and audit records is empty.
- [ ] T064 [P] Gateway rate-limit config (30 changes/min, 120 reads/min per subject) in `deploy/gateway/rate-limits.yaml`, with e2e check in `tests/e2e/test_rate_limits.py` (FR-029, E26)
  - Done when: 31st change in a minute → 429 with `Retry-After`.
- [ ] T065 [P] PAN scan tool used by CI in `tools/pan_scan.py` (SC-005)
  - Done when: detects Luhn-valid 13–19 digit sequences, ignores 12-digit and non-Luhn numbers.
- [ ] T066 [P] Alerts and dashboards: decline reasons, `decision_timeout` rate > 0.1%, redaction count > 0, chain verify failure, outbox age > 15 min in `deploy/observability/alerts.yaml` (R14)
  - Done when: each alert has a runbook link.
- [ ] T067 [P] Runbooks: processor outage, audit chain break, PAN found in logs, hold dispute in `docs/runbooks/`
  - Done when: each runbook names the owner, first 3 steps, and escalation.
- [ ] T068 Failover drill on staging: kill primary during load in `docs/drills/failover.md` (SC-010)
  - Done when: no committed change lost, service back ≤ 15 min, declines during outage (no approvals).
- [ ] T069 Compliance review: walk spec edge-case table E1–E28 against tests; sign-off in `docs/compliance/review-001.md`
  - Done when: every E-row links to a passing test.
- [ ] T070 Run quickstart.md end to end
  - Done when: all rows of the quickstart outcome table pass; US1 issue-to-list time < 30 s (SC-001).

## Dependencies and execution order

- Setup (T001–T004) → Foundational (T005–T019) → stories.
- US1 → US2 (authorization needs issued cards) → US3 (extends authorization) → US4.
- US6 depends on US2 (state machine). US5 depends on US2. US7 depends on Foundational audit
  (T011) and US1 cards; it can run in parallel with US3–US6.
- Polish after all stories.

```text
Setup → Foundational → US1 → US2 ─┬─> US3 → US4
                                  ├─> US6
                                  ├─> US5
                     US1 ─────────┴─> US7      → Polish
```

## Parallel examples

- Foundational: T005, T007, T010, T012, T014, T016, T017, T018, T019 together (different files).
- US1: T020, T021, T022 together; then T023 and T024 in parallel.
- US3: T036, T037, T038 together.
- After US2: US5, US6, US7 teams in parallel.

## Implementation strategy

1. MVP = Setup + Foundational + US1 + US2: customer can issue, see, freeze cards, and the
   processor gets safe decisions. Demo and stop for review.
2. Add US3 + US4 (limits and history): the full customer feature.
3. Add US6, US5, US7: compliance and ops readiness. Release gate = Phase 10 green.

## Traceability (requirement → tasks)

| Requirement | Tasks |
|-------------|-------|
| FR-001–003 | T021, T023, T025 |
| FR-004 | T026 |
| FR-005–007 | T028, T031, T033 |
| FR-008–010 | T007, T008, T036, T039, T040 |
| FR-011–014 | T029, T032, T034, T037, T041 |
| FR-015–016 | T043–T046 |
| FR-017 | T014, T055, T056 |
| FR-018–020 | T049–T051 |
| FR-021 | T035, T059 |
| FR-022 | T055, T057, T058 |
| FR-023–024 | T010, T011, T060, T063 |
| FR-025 | T016, T065 |
| FR-026 | T014, T025 |
| FR-027 | T012, T013, T062 |
| FR-028 | T030, T033, T040 |
| FR-029 | T026, T064 |
| FR-030 | T022, T024 |
| FR-031 | T047 |
| SC-001–012 | T061–T070 + story tests above |
