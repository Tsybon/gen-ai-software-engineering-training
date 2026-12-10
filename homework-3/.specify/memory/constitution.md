<!--
Sync Impact Report
- Version change: template → 1.0.0 (initial ratification)
- Principles defined: I Card Data Boundary; II Audit Everything; III Money Is Exact;
  IV Safe Writes; V Fail Closed; VI Least Privilege and Four Eyes;
  VII Spec-First, Test-First; VIII Measurable Service Levels
- Added sections: Regulatory and Technical Constraints; Development Workflow and Quality Gates
- Removed sections: none
- Templates: plan-template.md ✅ (generic "Constitution Check" gate, no change needed);
  spec-template.md ✅; tasks-template.md ✅ (no principle-specific categories required)
- Deferred TODOs: none
-->

# Virtual Cards Service Constitution

## Core Principles

### I. Card Data Boundary (NON-NEGOTIABLE)

- The service MUST NOT store, log, cache, or transmit a full PAN, CVV/CVC, or expiry date.
- The service MUST store only the processor card token and the last 4 digits.
- Card details MUST be shown to the cardholder only through the processor-hosted view,
  opened with a single-use reveal token that expires in 60 seconds.
- Any field that matches a PAN pattern (13–19 digits passing Luhn) in logs, traces, or errors
  MUST be treated as a P1 incident.

Rationale: keeping cardholder data out of our systems keeps the service out of PCI DSS
cardholder-data scope and removes the largest breach impact.

### II. Audit Everything

- Every state change (card, limit, hold, role action) MUST write exactly one audit record in
  the same database transaction as the change.
- Audit records MUST be append-only and hash-chained (each record stores the SHA-256 of the
  previous record). UPDATE and DELETE on the audit table MUST be denied at database level.
- Each record MUST hold: actor ID, actor role, action, target, before/after state, reason
  (mandatory for ops actions), request ID, timestamp (UTC).
- Retention: 7 years (assumed regulatory baseline).

Rationale: regulators and internal investigations need a complete, tamper-evident history.

### III. Money Is Exact

- Amounts MUST be integers in minor units plus an ISO 4217 currency code.
- Floating-point types MUST NOT be used for money anywhere: code, database, JSON.
- Limit windows MUST use the Europe/Kyiv calendar day and month.

Rationale: rounding errors in limits or balances create customer harm and audit findings.

### IV. Safe Writes

- Every mutating endpoint MUST require an `Idempotency-Key`; a replay within 24 hours MUST
  return the original response without a second side effect.
- The same key with a different request body MUST return 422.
- Writes on one card MUST serialize through a row lock and a version number. A stale version
  MUST return 409 and change nothing.

Rationale: mobile clients retry; duplicate cards or lost limit updates are not acceptable.

### V. Fail Closed

- When card state, limits, or spend counters cannot be read in time, the authorization
  decision MUST be DECLINE.
- An unknown card token MUST be declined and audited.

Rationale: an approved fraudulent payment costs more than a declined honest one.

### VI. Least Privilege and Four Eyes

- Roles: `cardholder`, `support_agent`, `compliance_officer`, `processor` (system).
- Support agents MUST see masked data only and MUST NOT change card state.
- A compliance hold MUST be released only by a compliance officer who did not place it.
- A compliance hold MUST override every cardholder action.

Rationale: separation of duties is a standard banking control.

### VII. Spec-First, Test-First

- Every functional requirement MUST map to at least one test and every task to a requirement.
- Edge cases listed in the specification are requirements, not suggestions.
- Tests MUST be written and seen failing before the implementation.

Rationale: traceability is how reviewers prove the system does what the spec says.

### VIII. Measurable Service Levels

- Authorization decision: p99 ≤ 150 ms. App reads: p95 ≤ 200 ms. App writes: p95 ≤ 400 ms.
- Freeze, close, and hold MUST affect the next authorization (read-your-write, ≤ 1 s).
- Each SLO MUST have a load test and a production metric.

Rationale: authorization runs inside the card scheme's time budget; slow answers become declines.

## Regulatory and Technical Constraints

- Stack: Python 3.12, FastAPI, PostgreSQL 16, transactional outbox for events,
  OpenTelemetry for traces and metrics.
- Standards in view: PCI DSS v4.0 (scope reduction), GDPR and Ukrainian personal data law
  (data minimization), NBU expectations for operational risk and audit.
- Logs MUST contain customer IDs only: no names, phones, emails, or card numbers.
- Secrets MUST come from a secret manager, never from code or config files in Git.

## Development Workflow and Quality Gates

- Order: constitution → spec → clarify → plan → tasks → analyze → implement.
- A pull request MUST pass: unit and integration tests, coverage ≥ 80% on domain code,
  a PAN-pattern scan of logs from the test run, and a migration review if the schema changed.
- Changes to authorization, limits, holds, or audit MUST have a second reviewer.

## Governance

- This constitution overrides other project guidance. `agents.md` and `.claude/CLAUDE.md`
  MUST stay consistent with it.
- Amendments: a pull request that changes this file, states the reason, and updates dependent
  templates and agent rules in the same change.
- Versioning: MAJOR for removed or redefined principles, MINOR for new principles or
  sections, PATCH for wording.
- Every plan MUST pass the Constitution Check gate before tasks are generated.

**Version**: 1.0.0 | **Ratified**: 2026-12-10 | **Last Amended**: 2026-12-10
