# Quickstart: Validate Virtual Cards

How a reviewer proves the feature works once it is built. Commands are the planned ones.

## Prerequisites

- Docker (PostgreSQL 16 via testcontainers), Python 3.12, `uv`.
- Processor simulator (`tests/fakes/processor_sim.py`) with switches for slow, failing, and
  duplicate-event behavior.

## Run

```bash
uv sync
uv run alembic upgrade head
uv run pytest -m "unit or integration or contract"      # functional
uv run pytest -m e2e                                    # user stories US1–US7
uv run python -m tools.pan_scan logs/test-run/          # must print 0 hits
uv run k6 run load/authorization.js                     # 300 rps, 10 min
uv run python -m tools.audit_verify --from 2026-12-01 --to 2026-12-31
```

## Expected outcomes

| Check | Pass condition | Spec |
|-------|----------------|------|
| US1 issue/list/reveal | 201, card visible, 6th card → 409 | FR-001–004 |
| US2 freeze | Authorization ≥ 1 s after freeze → `card_frozen` | SC-002 |
| US3 limits | Boundary table in tests passes, incl. Kyiv midnight | FR-008–013 |
| US4 transactions | 120 items over 3 pages, no gaps or repeats under inserts | FR-016 |
| US5 close | Later auth → `card_closed`; refund still stored | FR-006 |
| US6 hold | Self-release → 403 `four_eyes_violation` | FR-019 |
| US7 ops | Support change → 403 and audited; export chain verifies | FR-017, FR-022 |
| Retry storm | 1 000 repeated requests → 1 effect | SC-006 |
| Latency | auth p99 ≤ 150 ms; reads p95 ≤ 200 ms; writes p95 ≤ 400 ms | SC-003, SC-004 |
| PAN scan | 0 hits | SC-005 |
| Audit reconciliation | Each change has exactly one audit record | SC-007 |
