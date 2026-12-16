# Specification Analysis Report: Virtual Cards

**Run**: 2026-12-10 · **Artifacts**: spec.md, plan.md (+ research, data-model, contracts),
tasks.md, constitution v1.0.0 · **Mode**: read-only analysis, then remediation of
CRITICAL/HIGH/MEDIUM items (the student delegated the approval).

## Findings

| ID | Category | Severity | Location(s) | Summary | Recommendation | Status |
|----|----------|----------|-------------|---------|----------------|--------|
| D1 | Constitution | CRITICAL | data-model.md "Status transitions"; tasks T052 | Constitution VI says a hold MUST override every cardholder action, but data-model allowed close and limit changes during a hold. | During a hold reject every cardholder change (423) except freeze (no-op). Update spec FR-020, data-model, T049, T052. | Fixed |
| C1 | Coverage / Security | HIGH | spec E16, FR-023; tasks T025 | Cross-customer access must be audited, but T025 checked only the 404. | Add audit assertion to T025 Done-when. | Fixed |
| F1 | Inconsistency | MEDIUM | spec FR-018 vs data-model | Spec allowed holds on any non-Closed card (incl. Pending, Failed); data-model only Active/Frozen. | Spec: hold on Active or Frozen card; other statuses → 409. | Fixed |
| C2 | Coverage | MEDIUM | spec FR-011; tasks T029 | Reason `currency_not_supported` had no test. | Add to T029. | Fixed |
| C3 | Constitution gate | MEDIUM | constitution "Quality Gates"; tasks T002 | Second reviewer for authorization/limits/holds/audit changes not enforced by any task. | Add CODEOWNERS rule to T002. | Fixed |
| B1 | Ambiguity | LOW | spec FR-024 | "nobody MUST be able to edit" is awkward and reads as a double negative. | Reword: "No one can edit or delete them." | Fixed |
| C4 | Coverage | LOW | spec SC-001 | No task measures issue-to-list time (30 s). | Add timing assertion to e2e US1 in T070 (quickstart run). | Fixed |
| F2 | Terminology | LOW | spec "request key" vs plan "Idempotency-Key" | Business term in spec, header name in plan. | Keep; plan states the mapping. | Accepted |
| A1 | Constitution | LOW | constitution II vs research R5 | Authorization decisions are stored in `authorization_decisions`, not the audit chain. Constitution II lists card, limit, hold, role actions only, so this is consistent; noted for reviewers. | None. | Accepted |

## Coverage summary

| Requirement | Has task? | Task IDs |
|-------------|-----------|----------|
| FR-001–003 | Yes | T021, T023, T025 |
| FR-004 | Yes | T026 |
| FR-005–007 | Yes | T028, T031, T033 |
| FR-008–010 | Yes | T007, T008, T036, T039, T040 |
| FR-011–014 | Yes | T029, T032, T034, T037, T041 |
| FR-015–016 | Yes | T043–T046 |
| FR-017 | Yes | T014, T055, T056 |
| FR-018–020 | Yes | T049–T051 |
| FR-021 | Yes | T035, T059 |
| FR-022 | Yes | T055, T057, T058 |
| FR-023–024 | Yes | T010, T011, T060, T063 |
| FR-025 | Yes | T016, T065 |
| FR-026 | Yes | T014, T025 |
| FR-027 | Yes | T012, T013, T062 |
| FR-028 | Yes | T030, T033, T040 |
| FR-029 | Yes | T026, T064 |
| FR-030 | Yes | T022, T024 |
| FR-031 | Yes | T047 |
| SC-002–008, SC-010–012 | Yes | T030, T061–T068 |
| SC-001 | Yes (after C4) | T070 |
| SC-009 | n/a | post-launch outcome metric |

**Unmapped tasks**: none. Setup tasks T001–T004 support all stories.

## Metrics

- Functional requirements: 31 · Success criteria: 12 · Edge cases: 27
- Tasks: 70
- Coverage: 100% of FRs have ≥ 1 task
- Ambiguities: 1 · Duplications: 0 · Critical issues: 1 (fixed)

## Next actions

- All CRITICAL/HIGH/MEDIUM findings fixed. The package is ready for `/speckit-implement`,
  which this homework does not run (documents only).
