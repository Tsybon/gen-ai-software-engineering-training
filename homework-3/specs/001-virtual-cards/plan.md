# Implementation Plan: Virtual Cards

**Branch**: `homework-3-submission` | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-virtual-cards/spec.md`

## Summary

A Python service that owns virtual card state, limits, holds, and audit for retail customers.
A licensed processor holds card data and asks us for every authorization decision. The
decision path reads the PostgreSQL primary under row locks and fails closed. All changes are
idempotent, version-checked, and written with one hash-chained audit record in the same
transaction. Design details: [research.md](./research.md), [data-model.md](./data-model.md),
[contracts/](./contracts/).

## Technical Context

**Language/Version**: Python 3.12

**Primary Dependencies**: FastAPI, Pydantic v2 (strict mode), SQLAlchemy 2 (async) + Alembic,
asyncpg, httpx (processor client), OpenTelemetry SDK, structlog

**Storage**: PostgreSQL 16 (single primary + synchronous standby); object storage with WORM
bucket for audit exports and daily chain anchors

**Testing**: pytest, pytest-asyncio, testcontainers (PostgreSQL), hypothesis (limit
arithmetic), schemathesis (contract tests from the API contracts), k6 (load)

**Target Platform**: Linux containers on the bank's Kubernetes platform behind the API gateway

**Project Type**: web service (customer API, ops API, processor webhooks, background workers)

**Performance Goals**: 300 authorizations/s peak; auth decision p99 ≤ 150 ms (server budget
120 ms); reads p95 ≤ 200 ms; writes p95 ≤ 400 ms; audit export 1 M rows ≤ 5 min

**Constraints**: fail closed on authorization; no PAN/CVV anywhere; read-your-write for card
state; integer money; Europe/Kyiv windows; 99.95% availability for authorization

**Scale/Scope**: 1 M customers, 2 M non-closed cards, 50 M transactions/year, ~20 ops users

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How the design complies | Status |
|-----------|-------------------------|--------|
| I Card Data Boundary | Only token + last4 stored (data-model `cards`); reveal through processor view (contracts/customer-api); Luhn redaction filter + CI scan (R12) | ✅ |
| II Audit Everything | Audit record in same transaction; hash chain; INSERT-only grants + trigger; daily anchor (R5) | ✅ |
| III Money Is Exact | `bigint` minor units; Pydantic strict int; Kyiv windows (data-model `spend_counters`) | ✅ |
| IV Safe Writes | `idempotency_keys` table (R3); `If-Match` + row lock (R4) | ✅ |
| V Fail Closed | 120 ms server budget, lock/statement timeouts → decline (R2) | ✅ |
| VI Least Privilege / Four Eyes | Central policy module (R9); `CHECK (released_by <> placed_by)` | ✅ |
| VII Spec-First, Test-First | Every task in tasks.md names its FR; tests precede implementation per story | ✅ |
| VIII Measurable SLOs | k6 scenario + histograms (R14); targets above | ✅ |

Post-design re-check (after Phase 1): ✅ no violations; Complexity Tracking empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-virtual-cards/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── customer-api.md
│   ├── ops-api.md
│   └── processor-webhooks.md
├── checklists/requirements.md
├── tasks.md
└── analysis.md
```

### Source Code (planned, not part of the homework)

```text
src/vcards/
├── api/
│   ├── customer.py          # /v1 routes
│   ├── ops.py               # /ops/v1 routes
│   ├── processor.py         # /processor/v1 webhooks
│   └── errors.py            # error envelope, exception mapping
├── domain/
│   ├── money.py             # Money value object (int minor units)
│   ├── card.py              # Card state machine
│   ├── limits.py            # limit validation + decision rules
│   ├── windows.py           # Europe/Kyiv day/month windows
│   └── authorization.py     # decide()
├── services/
│   ├── cards.py             # issue, freeze, unfreeze, limits, close
│   ├── holds.py             # place/release with four-eyes
│   ├── transactions.py      # event ingest, listing
│   ├── velocity.py          # flag rules
│   └── audit.py             # append + verify chain
├── infra/
│   ├── db.py, models.py     # SQLAlchemy models, sessions
│   ├── idempotency.py       # key store
│   ├── processor_client.py  # outbound calls
│   ├── outbox.py            # relay worker
│   ├── security.py          # OIDC/SSO, HMAC, policy module
│   └── logging.py           # JSON logs + PAN redaction filter
├── workers/
│   ├── reconcile.py         # every 5 min
│   ├── audit_export.py
│   └── audit_anchor.py      # daily chain verify + WORM anchor
migrations/
tests/
├── unit/  ├── integration/  ├── contract/  ├── e2e/  └── fakes/processor_sim.py
load/authorization.js
tools/pan_scan.py, tools/audit_verify.py
```

**Structure Decision**: one deployable service with three route groups and three workers.
Domain logic is pure Python (no I/O) so limit and state rules are unit-testable without a
database.

## Implementation Notes (guardrails for builders)

- **Money**: `Money(amount: int, currency: str)`; arithmetic only between equal currencies;
  JSON `{"amount": int, "currency": "UAH"}`. Display formatting (`1 234,56 ₴`) happens in clients.
- **IDs**: UUIDv7 for our IDs; processor IDs stored as opaque text; never expose database `seq`.
- **Time**: store UTC; compute windows with `zoneinfo("Europe/Kyiv")` from the authorization's
  `occurred_at`, not server time.
- **Transactions**: every service change = one DB transaction: lock card → check version →
  apply → write audit → write outbox → store idempotency response → commit.
- **External calls**: never inside an open DB transaction.
- **Errors**: domain errors are typed exceptions mapped to the error table in contracts; unknown
  errors → 500 with request ID only; never echo input that could contain card data.
- **Logging**: JSON; allowed identity fields: `customer_id`, `card_id`, `request_id`,
  `ops_user_id`. Never names, phones, emails, tokens, secrets, full request bodies.
- **Configuration**: secrets from the secret manager; processor HMAC secret rotates every
  90 days with two active keys.

## Complexity Tracking

No violations.
