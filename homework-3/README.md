# Homework 3: Specification-Driven Design, Virtual Cards

> **Student Name**: Serhii Tsybulnik (GitHub: Tsybon)
> **Feature**: virtual card lifecycle for retail bank customers
> **Deliverable type**: documents only, no application code

## 1. Task summary

The task asks for a specification package for a small finance feature in a regulated
environment. I chose virtual cards: a customer issues a card, freezes it, sets limits, sees
transactions, and closes it. Support agents and compliance officers get their own view.

The package has four required files and the full trail of how I made them:

| File | What it is |
|------|------------|
| [`specification.md`](specification.md) | Main spec in the homework's layer order: objective → mid-level objectives → NFRs → implementation notes → edge cases → verification → context → 24 low-level tasks |
| [`agents.md`](agents.md) | Rules for any AI coding agent: stack, banking rules, edge-case policy, tests, PR checks |
| [`.claude/CLAUDE.md`](.claude/CLAUDE.md) | Claude Code editor rules: naming, patterns, FinTech-safe defaults, what to avoid |
| `README.md` | This file |

Extra material (beyond the brief):

| Path | What it is |
|------|------------|
| [`process/01-wayfinder-map.md`](process/01-wayfinder-map.md) | Wayfinder map: destination, 8 decision tickets, out-of-scope list |
| [`process/02-grill-me-log.md`](process/02-grill-me-log.md) | 20 design questions with the chosen answer and the reason |
| [`.specify/memory/constitution.md`](.specify/memory/constitution.md) | Spec Kit constitution: 8 non-negotiable principles |
| [`specs/001-virtual-cards/spec.md`](specs/001-virtual-cards/spec.md) | 7 user stories, 31 functional requirements, 28 edge cases, 12 success criteria |
| [`specs/001-virtual-cards/plan.md`](specs/001-virtual-cards/plan.md) | Technical plan, constitution gate, code layout |
| [`specs/001-virtual-cards/research.md`](specs/001-virtual-cards/research.md) | 14 design decisions with rejected alternatives |
| [`specs/001-virtual-cards/data-model.md`](specs/001-virtual-cards/data-model.md) | Tables, constraints, state transitions |
| [`specs/001-virtual-cards/contracts/`](specs/001-virtual-cards/contracts/) | Customer API, ops API, processor webhooks |
| [`specs/001-virtual-cards/tasks.md`](specs/001-virtual-cards/tasks.md) | 70 test-first tasks with "Done when" lines and a traceability table |
| [`specs/001-virtual-cards/analysis.md`](specs/001-virtual-cards/analysis.md) | Consistency check across spec, plan, tasks, and constitution |
| [`specs/001-virtual-cards/quickstart.md`](specs/001-virtual-cards/quickstart.md) | How a reviewer proves the built feature works |

## 2. How I made the package

| Step | Tool | Output |
|------|------|--------|
| 1. Find the destination and scope | `wayfinder` skill | `process/01-wayfinder-map.md` |
| 2. Settle design questions one by one | `grill-me` skill | `process/02-grill-me-log.md` |
| 3. Project principles | Spec Kit `constitution` | `.specify/memory/constitution.md` |
| 4. What and why | Spec Kit `specify` + quality checklist | `spec.md`, `checklists/requirements.md` |
| 5. Close gaps | Spec Kit `clarify` (5 questions) | Clarifications section in `spec.md` |
| 6. How | Spec Kit `plan` | `plan.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md` |
| 7. Work breakdown | Spec Kit `tasks` | `tasks.md` |
| 8. Cross-check | Spec Kit `analyze` | `analysis.md` (1 critical finding, fixed) |
| 9. Homework files | Manual assembly from steps 3–8 | `specification.md`, `agents.md`, `.claude/CLAUDE.md` |
| 10. Plain language | `ste80-humanizer` skill | Final wording of the four homework files |

Spec Kit stopped before `implement`, because the brief forbids code. I answered the first two
design questions myself and delegated the rest to the agent. The logs mark which is which.

## 3. Rationale

**Why virtual cards.** The feature is small, but it has real money risk: concurrent freeze and
unfreeze, limits checked at payment time, a card closed mid-purchase. That gives many concrete
edge cases with no artificial scope.

**Why this layer structure.** Each layer answers one question for one reader.
- The high-level objective tells a manager what success looks like.
- The mid-level objectives (MO-1…MO-8) are observable outcomes. Each names its requirements and
  its verification, so a reviewer can trace an objective to a test.
- The implementation notes are the rules an agent most often breaks: float money, missing
  idempotency, external calls inside a database transaction.
- The low-level tasks are slices of one session each. Each names files, functions, and a
  "Done when" check, and links to the detailed test-first tasks in `tasks.md`.

**Why the edge cases are a table in the spec.** The brief asks that edge cases are part of the
spec, not an essay. Each row shows the user-visible result, the audit effect, and the objective
it protects. The compliance sign-off task (Q-3) requires a passing test for every row.

**How I chose the performance targets.** I started from the processor contract, because the
authorization path has a hard time budget. I assumed the processor gives us 150 ms p99 and kept
30 ms for the network, so the server gets 120 ms. Lock and statement timeouts (50 ms and
80 ms) sit inside that budget, so a slow database turns into a decline, not a late answer.
Read and write targets (200 ms and 400 ms p95) match what feels instant in a mobile app and fit
indexed lookups plus one transaction. The load figure (300 authorizations/s) is about 3× the
expected peak for 1 M customers.

The spec labels all numbers as assumed targets (§4.5). Task LT-1 must confirm them before
release.

**How I chose the verification depth.** Risk sets the depth.
- Money and permission rules get unit tests plus property-based tests.
- Concurrency gets integration tests on a real PostgreSQL, because mocks hide locking bugs.
- Audit gets a reconciliation check and a hash-chain check.
- Card-data safety gets an automated PAN scan in CI and in production logs.
- Availability gets a failover drill.
Low-risk display rules get only contract tests.

## 4. Industry best practices and where they appear

| Practice | Why it matters | Where |
|----------|----------------|-------|
| PCI DSS scope reduction (tokenization, processor-hosted reveal) | Card data never enters our systems, so a breach cannot leak it | `specification.md` §4.1, §5 note 10. Constitution I. `research.md` R12 |
| Append-only, hash-chained audit trail with WORM anchor | Tamper evidence for regulators and investigations | §4.3. Constitution II. `research.md` R5. Task F-3 |
| Four-eyes principle (maker-checker) | No single person can unblock a risky card | §4.3. FR-019. `data-model.md` CHECK. Task H-1 |
| Least privilege and role-based access | Support sees masked data only | §2, §4.2. FR-017. `contracts/ops-api.md` |
| Idempotency keys on all writes | Mobile retries never create duplicate cards or changes | §5 note 5. FR-027. Task F-4. E1, E2 |
| Optimistic concurrency (`If-Match` + version) | No lost updates on limits or status | §5 note 6. FR-028. E3, E4 |
| Fail-closed authorization | A decline is cheaper than a fraudulent approval | §4.4. §5 note 9. Constitution V. E6 |
| Integer minor units for money | No rounding errors in limits | §5 note 1. Constitution III |
| Transactional outbox | Events and state change commit together | §5 note 7. `research.md` R7 |
| No existence leak (404 for other customers' cards) | Prevents card enumeration | §4.1. FR-026. E16 |
| Velocity rules for fraud signals | Early warning without blocking honest users | FR-021. E21. Task H-2 |
| Data minimization in logs | GDPR and Ukrainian personal data law | §4.2. `agents.md` §3 |
| Measurable SLOs with error budgets | Performance is a requirement, not a wish | §4.4, §4.5. Constitution VIII |
| Reconciliation with the processor | Detects orphan or mismatched cards | E27. FR-030. Task C-3 |
| Test-first and traceability | Every requirement maps to a test and a task | constitution VII. `tasks.md` traceability table. §7 |
| Spec-driven development with an AI agent | Agent works from explicit rules, not guesses | `agents.md`. `.claude/CLAUDE.md`. Section 2 of this README |

## 5. Screenshots

Rendered views of the key sections, in [`docs/screenshots/`](docs/screenshots/):

| File | Shows |
|------|-------|
| [`01-mid-level-objectives.png`](docs/screenshots/01-mid-level-objectives.png) | `specification.md` §3: objectives mapped to requirements and verification |
| [`02-performance-targets.png`](docs/screenshots/02-performance-targets.png) | `specification.md` §4.5: assumed targets with reasons |
| [`03-edge-cases.png`](docs/screenshots/03-edge-cases.png) | `specification.md` §6: 28 edge cases with audit effect |
| [`04-analyze-findings.png`](docs/screenshots/04-analyze-findings.png) | Spec Kit `analyze` findings and their status |
| [`05-process-pipeline.png`](docs/screenshots/05-process-pipeline.png) | How the package was made, step by step |
