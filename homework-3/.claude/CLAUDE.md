# Claude Code rules: Virtual Cards

Short rules Claude Code loads in every session of this project. Full guidance: `agents.md`.
Project law: `.specify/memory/constitution.md`.

## Workflow

- Spec Kit order: constitution → specify → clarify → plan → tasks → analyze → implement.
- Start each task from `specs/001-virtual-cards/tasks.md`. Name the task ID and FR in the
  commit message: `feat(cards): freeze declines next auth [T033, FR-005]`.
- Test first. Show the failing test output before the implementation.
- When the spec is unclear, stop and ask. Do not invent behavior for money, limits, or roles.

## Naming and patterns

- Packages: `vcards.api`, `vcards.domain`, `vcards.services`, `vcards.infra`, `vcards.workers`.
- Services: `<Noun>Service` with verb methods (`CardService.freeze`).
- Domain errors: `<Problem>Error` (`CardOnHoldError`), mapped in `api/errors.py`.
- Error codes: `snake_case`, listed in `contracts/`. Do not invent new codes without adding them.
- Audit actions: `<entity>.<past_verb>` (`card.frozen`, `hold.released`).
- Money fields end in `_amount` (int minor units) with a sibling `currency`.
- Time fields end in `_at` (UTC `datetime` with tzinfo).

## FinTech-safe defaults

- Unknown → decline. Timeout → decline. Missing permission → 403 and audit.
- New write endpoint → `Idempotency-Key` + `If-Match` + audit record + test for each.
- Never `float` for money. Never a PAN, CVV, or expiry in code, logs, fixtures, or prompts.
- Never log request bodies. Allowed log identity fields: `customer_id`, `card_id`,
  `request_id`, `ops_user_id`.
- Never call the processor inside a database transaction.
- No cache on the authorization path.

## Avoid

- `print`, bare `except:`, `except Exception: pass`.
- `datetime.now()` without tz. `time.time()` in domain code.
- Raw SQL built with f-strings.
- Mocks of PostgreSQL in integration tests.
- New dependencies without a reason in the PR.
- Editing migrations that are already merged. Add a new one.

## Before saying "done"

Run and report: `uv run pytest`, `uv run mypy src`, `uv run ruff check`,
`uv run python -m tools.pan_scan logs/test-run/`.
