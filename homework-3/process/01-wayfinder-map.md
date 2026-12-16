# Wayfinder map: Homework 3 — Virtual Cards specification

> Tracker: local markdown (no issue tracker configured for this repo). Label: `wayfinder:map`.
> Tickets are listed below as child sections. All tickets were resolved in one session; the
> student delegated decisions to the agent ("the agent answers, invents and does it itself").

## Destination

A specification package in `homework-3/` that an engineering team or an AI agent can build
from without guessing: `specification.md`, `agents.md`, one editor rules file, `README.md`,
plus the Spec Kit artifacts (`.specify/`, `specs/001-virtual-cards/`) and these process notes.
No application code.

## Notes

- Domain: retail FinTech, virtual payment cards, regulated environment.
- Skills used in order: `wayfinder` → `grill-me` → Spec Kit (`constitution`, `specify`,
  `clarify`, `plan`, `tasks`, `analyze`) → `ste80-humanizer`.
- Spec Kit stops before `implement`: the homework forbids code.
- Language of deliverables: English (the homework brief is in English).

## Decisions so far

- [T1 Which product](#t1-which-product-grilling): virtual cards for retail customers.
- [T2 Who are the actors](#t2-who-are-the-actors-grilling): cardholder, support agent, compliance officer, card processor (system).
- [T3 Feature scope](#t3-feature-scope-grilling): issue, view, freeze/unfreeze, limits, transactions, close; compliance hold with four-eyes release; audit export.
- [T4 Card data boundary](#t4-card-data-boundary-research): PAN/CVV never enter our system; processor vault + tokens.
- [T5 Where limits are enforced](#t5-where-limits-are-enforced-grilling): real-time authorization webhook, fail closed.
- [T6 Assumed stack](#t6-assumed-stack-grilling): Python 3.12, FastAPI, PostgreSQL 16, transactional outbox.
- [T7 Performance targets](#t7-performance-targets-grilling): assumed SLOs with rationale (see spec §NFR-PERF).
- [T8 Deliverable layout](#t8-deliverable-layout-task): homework files + Spec Kit tree side by side.

## Not yet specified

Empty: all fog cleared inside the destination.

## Out of scope

- Physical cards, PIN management, card delivery — different risk model, not needed for the brief.
- KYC/onboarding — assumed done before the user reaches the feature.
- Disputes and chargebacks — separate feature with its own scheme rules.
- Multi-currency and FX — one card currency equals the account currency.
- Building the processor itself — treated as an external system with a contract.

---

## T1 Which product (grilling)

**Question:** Which small finance feature do we specify?
**Resolution:** Virtual card lifecycle. It is the brief's own example and has many sharp edge
cases (concurrent freeze/unfreeze, limits at authorization time, closed cards).

## T2 Who are the actors (grilling)

**Question:** Who uses the system?
**Resolution:** Retail cardholder (mobile/web app), support agent (read-only, masked),
compliance officer (holds, audit export), card processor (calls our authorization webhook,
sends transaction events). Corporate cards rejected: extra admin role adds scope, not insight.

## T3 Feature scope (grilling)

**Question:** Which operations are in scope?
**Resolution:** Issue card, list/view card, reveal card details via processor-hosted view,
freeze/unfreeze, set per-transaction/daily/monthly limits, list transactions, close card.
Ops: search cards, place/release compliance hold (release needs a second officer), view and
export audit trail. Max 5 active cards per customer.

## T4 Card data boundary (research)

**Question:** Where may the PAN and CVV live?
**Resolution:** Only in the processor's PCI DSS vault. We store a processor card token and the
last 4 digits. Card details are shown in a processor-hosted iframe/SDK view with a short-lived
reveal token. This keeps our service out of PCI DSS cardholder-data scope (SAQ-A-like posture).

## T5 Where limits are enforced (grilling)

**Question:** Do limits live in our service or the processor?
**Resolution:** In our service. The processor calls our authorization webhook for each
purchase; we approve or decline against card status and limits. If we do not answer in time,
the processor declines (fail closed). Freeze must therefore take effect at the next
authorization, not "eventually".

## T6 Assumed stack (grilling)

**Question:** Which stack do we assume for builders and agents?
**Resolution:** Python 3.12, FastAPI, PostgreSQL 16 (source of truth, row locks, append-only
audit table), transactional outbox for events, OpenTelemetry. Same language as Homework 2.

## T7 Performance targets (grilling)

**Question:** Which numbers do we commit to?
**Resolution:** Assumed targets: authorization decision p99 ≤ 150 ms; app reads p95 ≤ 200 ms;
writes p95 ≤ 400 ms; freeze visible to authorization ≤ 1 s; transaction list cursor pages of
50 (max 100). Rationale recorded in the spec.

## T8 Deliverable layout (task)

**Question:** How do homework files and Spec Kit output live together?
**Resolution:** Spec Kit tree stays as produced. `specification.md` is assembled from
`spec.md` + `plan.md` + `tasks.md` into the homework's layer order. `agents.md` and
`.claude/CLAUDE.md` derive from the constitution.
