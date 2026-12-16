# agents.md: Virtual Cards

Guidance for any AI coding agent (Claude Code, Copilot, Cursor, Codex) that works on this
project. The constitution (`.specify/memory/constitution.md`) wins if anything here conflicts.

## 1. Before you write code

1. Read `specification.md`, then the task you are given in `specs/001-virtual-cards/tasks.md`.
2. Find the requirement (FR-xxx) and edge cases (E-xx) the task serves. If the task names
   none, stop and ask.
3. Write the failing test first. Run it. See it fail for the right reason.
4. Write the smallest code that makes it pass. Run the full test group for the area.
5. If the spec is silent or contradicts itself, do not guess. Write the question in the PR
   description and use the safer option: decline, reject, or audit.

## 2. Tech stack

| Area | Use | Do not use |
|------|-----|-----------|
| Language | Python 3.12, type hints everywhere, `mypy --strict` | untyped code, `Any` without a comment |
| Web | FastAPI, Pydantic v2 strict models | Flask, manual JSON parsing |
| Database | PostgreSQL 16, SQLAlchemy 2 async, Alembic | other databases, raw string-built SQL |
| HTTP client | httpx with explicit timeouts | `requests`, calls without timeout |
| Tests | pytest, testcontainers, hypothesis, schemathesis, k6 | SQLite as a PostgreSQL stand-in |
| Observability | OpenTelemetry, structlog JSON | `print`, plain-text logs |
| Packages | `uv` | new dependencies without a note in the PR |

## 3. Banking domain rules (non-negotiable)

- **Card data**: never store, log, print, or put in a test fixture a full card number, CVV,
  or expiry. Use processor tokens and last 4 digits. Test PANs (`4111111111111111`) appear only
  in the PAN-scanner tests.
- **Money**: `Money(amount: int, currency: str)`. Never `float`. Never `round()` on money.
- **Time**: store UTC. Limit windows use Europe/Kyiv from the event time.
- **Writes**: every change endpoint requires `Idempotency-Key` and, for an existing card,
  `If-Match`. One database transaction: lock → check → apply → audit → outbox → commit.
- **No external calls** inside an open database transaction.
- **Authorization**: fail closed. Any timeout or unexpected error returns decline.
- **Audit**: every state change and every denied access writes exactly one audit record in the
  same transaction. Never update or delete audit rows. Never bypass the audit service.
- **Roles**: check permissions in the policy module only. Support agents read masked data and
  change nothing. Hold release needs a different officer.
- **Hold wins**: while a compliance hold exists, only freeze (no-op) is allowed for the cardholder.

## 4. How to treat edge cases

- The edge-case table (spec §6, E1–E28) is part of the requirements. Each row needs a test.
- When you find a new edge case, add a row to `specs/001-virtual-cards/spec.md` and a test,
  in the same PR.
- Default behavior for anything unclear: reject the request, keep state unchanged, audit the
  attempt, return a safe message.
- Never return different errors for "does not exist" and "not yours". Both are 404.

## 5. Code style

- Domain code (`src/vcards/domain/`) is pure: no I/O, no clock calls (pass `now`).
- Functions under 50 lines. Files under 400 lines. No nesting deeper than 3 levels.
- Typed exceptions per domain error. The API layer maps them to the error table in
  `contracts/`. Do not raise `HTTPException` from services.
- Names: `snake_case` functions, `PascalCase` classes, `UPPER_SNAKE` constants. Booleans start
  with `is_`, `has_`, `can_`.
- No magic numbers: limits, timeouts, and windows are named constants in `config.py`.
- Comments explain why, not what.

## 6. Testing and verification

- Test names describe behavior: `test_freeze_declines_next_authorization`.
- Arrange-Act-Assert. One behavior per test.
- Integration tests use a real PostgreSQL container. No mocks for the database.
- Mock the processor only through `tests/fakes/processor_sim.py`.
- Coverage ≥ 80% on `domain/` and `services/`. 100% of edge-case rows covered.
- Before you mark a task done: run `uv run pytest`, `uv run mypy src`, `uv run ruff check`, and
  `uv run python -m tools.pan_scan logs/test-run/`. Paste the summary in the PR.
- Performance-sensitive changes (authorization, limits, listing) need a k6 run result.

## 7. Security and compliance checks for every PR

- [ ] No card data, secrets, or personal data in code, logs, fixtures, or error messages.
- [ ] Every new endpoint declares its role and has a policy-matrix test.
- [ ] Every new state change writes an audit record (test asserts it).
- [ ] Every new write is idempotent and version-checked.
- [ ] Migrations are backward compatible (expand → migrate → contract).
- [ ] Changes to authorization, limits, holds, or audit have a second human reviewer.

## 8. What you must not do

- Do not change the constitution, the audit table guards, or the four-eyes constraint to make
  a test pass.
- Do not weaken a test or an edge case to make code pass. Fix the code.
- Do not add caching on the authorization path.
- Do not log request or response bodies.
- Do not commit `.env` files, keys, or certificates.
- Do not rewrite Git history or force-push.
