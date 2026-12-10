# Feature Specification: Virtual Cards

**Feature Branch**: `homework-3-submission`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "Virtual Cards for retail customers: issue (max 5 active), view
masked, reveal via processor-hosted view, freeze/unfreeze, per-transaction/daily/monthly limits,
transactions, close. Real-time authorization by the card processor, fail closed. Support agent:
masked read-only search. Compliance officer: hold with four-eyes release, audit trail and
export. Velocity flags. Out of scope: physical cards, PIN, KYC, disputes, FX."

## Clarifications

### Session 2026-12-10

Decisions delegated to the agent; each takes the recommended option.

- Q: What request rate limits apply to customers? → A: Per customer: 30 changes/min,
  120 reads/min, 5 card reveals/hour; excess gets "too many requests, retry in N s".
- Q: What availability and recovery targets apply? → A: Authorization 99.95% monthly;
  customer and ops screens 99.9%; no loss of committed data; recovery within 15 min.
- Q: What volume should the system handle? → A: 1 M customers, 2 M non-closed cards,
  peak 300 authorizations/s, 50 M transactions/year.
- Q: What if the processor does not confirm a new card? → A: After 10 s the card is marked
  Failed, hidden from the customer, and does not count toward the 5-card limit; a check every
  5 min cleans up mismatches with the processor.
- Q: How fast must a new transaction appear in the list? → A: Within 5 s of the processor
  event for 95% of events.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Issue and view a virtual card (Priority: P1)

A verified customer opens the app, creates a virtual card with a nickname, and sees it in the
card list with its last 4 digits and status. When they need to pay online, they reveal the full
card details in a secure view for a short time.

**Why this priority**: Without a card nothing else exists. This alone is a usable MVP.

**Independent Test**: Create a card for a test customer, list cards, open the reveal view.

**Acceptance Scenarios**:

1. **Given** a verified customer with 0–4 active cards, **When** they issue a card,
   **Then** a new card with status Active appears in their list with last 4 digits and nickname.
2. **Given** a customer with 5 active cards, **When** they issue a card, **Then** the request is
   rejected with "card limit reached" and no card is created.
3. **Given** an active card, **When** the cardholder asks to reveal details, **Then** the full
   number, expiry, and CVV are shown only inside the processor's secure view, and the reveal
   link stops working after one use or 60 seconds.
4. **Given** the app retried the issue request with the same request key, **When** the retry
   arrives, **Then** the customer still has exactly one new card.

---

### User Story 2 - Freeze and unfreeze a card (Priority: P1)

A customer suspects their card details leaked. They freeze the card in one tap; all new
purchases are declined at once. Later they unfreeze it.

**Why this priority**: The main safety control for the customer; it reduces fraud loss.

**Independent Test**: Freeze a card, send a test authorization, expect decline; unfreeze,
expect approval.

**Acceptance Scenarios**:

1. **Given** an active card, **When** the cardholder freezes it, **Then** status is Frozen and
   the next authorization (arriving 1 second or later after the confirmation) is declined
   with reason `card_frozen`.
2. **Given** a frozen card without a compliance hold, **When** the cardholder unfreezes it,
   **Then** status is Active and purchases are approved again (subject to limits).
3. **Given** a card under compliance hold, **When** the cardholder tries to unfreeze it,
   **Then** the request is rejected with "card is under review, contact support" and the card
   stays blocked.
4. **Given** a frozen card, **When** the cardholder freezes it again, **Then** the request
   succeeds with no change and no duplicate audit record.

---

### User Story 3 - Set spending limits (Priority: P2)

A customer sets a per-purchase limit, a daily limit, and a monthly limit on a card used for
subscriptions. Purchases over any limit are declined.

**Why this priority**: Gives control over spend; second most requested card feature.

**Independent Test**: Set limits, send authorizations below, at, and above each limit.

**Acceptance Scenarios**:

1. **Given** a daily limit of 1 000.00 UAH and 900.00 UAH spent today, **When** a 150.00 UAH
   purchase arrives, **Then** it is declined with reason `daily_limit_exceeded`.
2. **Given** the same card, **When** a 100.00 UAH purchase arrives, **Then** it is approved
   (exactly at the limit is allowed).
3. **Given** a customer enters a daily limit larger than the monthly limit, **When** they save,
   **Then** the request is rejected with a message naming both values.
4. **Given** a customer lowers a limit below the amount already spent in the window,
   **When** they save, **Then** the limit is saved and further purchases in that window are
   declined.
5. **Given** a purchase at 23:59:59 Kyiv time, **When** the next purchase arrives at 00:00:01,
   **Then** the daily counter has reset and only the new day's spend counts.

---

### User Story 4 - View transactions (Priority: P2)

A customer scrolls through the purchases made with a card, newest first, with merchant,
amount, status, and date.

**Why this priority**: Customers check spend and spot fraud here.

**Independent Test**: Load 120 test transactions, page through them, check order and totals.

**Acceptance Scenarios**:

1. **Given** a card with 120 transactions, **When** the customer opens the list, **Then** they
   see 50 newest items and a way to load more; three pages show all 120 with no duplicates.
2. **Given** a card with no transactions, **When** the customer opens the list, **Then** they
   see an empty state "No transactions yet", not an error.
3. **Given** a new transaction arrives while the customer pages, **When** they load the next
   page, **Then** no item is repeated or skipped.

---

### User Story 5 - Close a card (Priority: P3)

A customer no longer needs a card and closes it. Closing is permanent.

**Why this priority**: Hygiene feature; freezing already covers urgent cases.

**Independent Test**: Close a card, check status, try to unfreeze and authorize.

**Acceptance Scenarios**:

1. **Given** an active or frozen card, **When** the cardholder confirms close, **Then** status
   is Closed, all later authorizations are declined with `card_closed`, and the card no longer
   counts toward the 5-card limit.
2. **Given** a closed card, **When** any change is requested (freeze, limits, unfreeze),
   **Then** it is rejected with "card is closed".
3. **Given** a closed card, **When** a refund for an earlier purchase arrives, **Then** it is
   recorded in the card's history.

---

### User Story 6 - Compliance hold with four-eyes release (Priority: P2)

A compliance officer sees a suspicious pattern and places a hold on a card with a reason.
The card is blocked regardless of what the customer does. A second officer reviews and
releases it.

**Why this priority**: Required control in a regulated environment.

**Independent Test**: Officer A places hold; cardholder unfreeze fails; officer A release
fails; officer B release succeeds.

**Acceptance Scenarios**:

1. **Given** an active card, **When** officer A places a hold with a reason, **Then** all
   authorizations are declined with `compliance_hold` and an audit record names officer A and
   the reason.
2. **Given** a hold placed by officer A, **When** officer A tries to release it, **Then** the
   request is rejected with "release requires a different officer".
3. **Given** a hold placed by officer A, **When** officer B releases it with a reason,
   **Then** the card returns to the state it had before the hold (Active or Frozen).
4. **Given** a hold request without a reason, **When** submitted, **Then** it is rejected.

---

### User Story 7 - Support lookup and audit export (Priority: P3)

A support agent finds a customer's cards to answer a call, seeing masked data only.
A compliance officer exports the audit trail for a date range for an inspection.

**Why this priority**: Operations and regulators need it; customers do not see it directly.

**Independent Test**: Search as support agent, check masking and no write access; export
audit for one day as compliance officer and verify the hash chain.

**Acceptance Scenarios**:

1. **Given** a support agent, **When** they search by customer ID or card last 4 + customer
   ID, **Then** they see status, last 4, nickname, limits, and holds, and never full card data.
2. **Given** a support agent, **When** they try any change or reveal, **Then** it is rejected
   and the attempt is audited.
3. **Given** a compliance officer, **When** they export audit records for a date range of up
   to 31 days, **Then** they receive a CSV or JSON file whose hash chain verifies.
4. **Given** a range over 31 days, **When** requested, **Then** the request is rejected with
   the allowed maximum.

---

### Edge Cases

| # | Situation | Expected behavior | Audit / compliance effect |
|---|-----------|-------------------|---------------------------|
| E1 | Same issue request sent twice (network retry) | One card; second call returns the first result | One `card.issued` record |
| E2 | Same request key, different body | Rejected as a key misuse | Misuse logged with request ID |
| E3 | Freeze and unfreeze sent at the same time | One wins in arrival order; the other gets "card changed, reload" | Only the applied change is audited |
| E4 | Two limit updates race | Second with stale version rejected; no lost update | Only applied update audited |
| E5 | Authorization arrives while freeze is being saved | Decision uses committed state; after freeze confirmation every decision declines | Decision logged with card version used |
| E6 | Card state cannot be read in time during authorization | Decline (fail closed) | Logged as `decision_timeout` |
| E7 | Authorization for unknown card token | Decline | Security event raised |
| E8 | Limit value zero | Allowed: card declines every purchase (acts like freeze for spend) | Normal limit change |
| E9 | Negative, non-integer, or over-maximum limit | Rejected with field error | None (no state change) |
| E10 | Daily limit > monthly limit, or per-transaction > daily | Rejected naming the conflict | None |
| E11 | Limit lowered below today's spend | Saved; next purchases declined | Limit change audited |
| E12 | Purchase crosses Kyiv midnight / month end | Counted in the window of the authorization time | — |
| E13 | Reversal or refund of an earlier purchase | Spend counter reduced for the original window | Event stored |
| E14 | Transaction event arrives twice or out of order | Stored once; final status from the latest event by processor sequence | Duplicate ignored and counted in metrics |
| E15 | Transaction event for a closed card | Stored and shown | — |
| E16 | Cardholder acts on another customer's card | "Not found" (no hint the card exists) | Access attempt audited |
| E17 | Support agent tries to reveal or change | Rejected | Attempt audited |
| E18 | Officer releases own hold | Rejected | Attempt audited |
| E19 | Hold on a closed card | Rejected: nothing to block | — |
| E20 | Reveal link reused or used after 60 s | Processor view refuses; customer asked to retry | Reveal attempts audited |
| E21 | 3+ cards issued in 24 h, or 10+ freeze toggles in 1 h | Action succeeds; customer flagged for review | `velocity.flagged` record, visible to compliance |
| E22 | Customer at 5 active cards closes one | Can issue a new card right after | — |
| E23 | Card list for a customer with no cards | Empty state with "Create card" action | — |
| E24 | Processor unavailable on issue | Customer sees "try again later"; no half-created card visible | Failure logged; pending record cleaned up |
| E25 | Audit export with no records in range | Empty file with header and valid (empty) chain | Export itself audited |
| E26 | Customer exceeds request rate limit | "Too many requests, retry in N s"; nothing changed | Repeated excess (≥ 10 rejections/min) logged as security event |
| E27 | Processor never confirms a new card | After 10 s card is Failed and hidden; customer can retry | `card.issue_failed` record; reconciliation fixes any mismatch |
| E28 | Cardholder unfreezes, edits limits, or closes during a hold | Rejected: "card is under review, contact support" | Attempt audited |

## Requirements *(mandatory)*

### Functional Requirements

**Card lifecycle**

- **FR-001**: Verified customers MUST be able to issue a virtual card with an optional nickname
  (1–30 characters).
- **FR-002**: The system MUST reject issuing when the customer already has 5 cards in status
  Pending, Active, or Frozen.
- **FR-003**: The system MUST show the cardholder their cards with last 4 digits, nickname,
  status, limits, and creation date; never the full card number.
- **FR-004**: Cardholders MUST be able to reveal full card details only through the processor's
  secure view, opened by a single-use link valid for 60 seconds.
- **FR-005**: Cardholders MUST be able to freeze and unfreeze their own card; repeating the
  same action MUST succeed without a second change.
- **FR-006**: Cardholders MUST be able to close a card after an explicit confirmation; Closed
  is final.
- **FR-007**: Card statuses MUST be exactly: Pending (being created), Active, Frozen, Closed,
  Failed (creation not confirmed by the processor within 10 s; hidden from the customer).
  A compliance hold is a separate flag on an Active or Frozen card that blocks spending.

**Limits**

- **FR-008**: Cardholders MUST be able to set, change, or remove a per-transaction, daily, and
  monthly limit, each from 0 to 1 000 000.00 UAH.
- **FR-009**: The system MUST reject limit sets where per-transaction > daily, per-transaction
  > monthly, or daily > monthly (when both are set).
- **FR-010**: Daily and monthly windows MUST follow the Europe/Kyiv calendar.

**Authorization and transactions**

- **FR-011**: The system MUST answer each processor authorization request with approve or
  decline and a reason code: `card_frozen`, `card_closed`, `compliance_hold`,
  `per_transaction_limit_exceeded`, `daily_limit_exceeded`, `monthly_limit_exceeded`,
  `unknown_card`, `currency_not_supported`, `decision_timeout`.
- **FR-012**: A purchase MUST be approved when the amount plus spend in the window is less than
  or equal to the limit.
- **FR-013**: Approved authorizations MUST count toward spend immediately; reversals and refunds
  MUST reduce spend of the original window.
- **FR-014**: When a decision cannot be made in time, the result MUST be decline.
- **FR-015**: The system MUST record processor transaction events (authorized, cleared,
  reversed, refunded) exactly once each, even if delivered more than once.
- **FR-016**: Cardholders MUST be able to list a card's transactions newest first, 50 per page
  by default and at most 100, with stable paging while new items arrive.

**Operations and compliance**

- **FR-017**: Support agents MUST be able to search cards by customer ID, or by customer ID +
  last 4, and see masked data only; they MUST NOT change anything or reveal card details.
- **FR-018**: Compliance officers MUST be able to place a hold on an Active or Frozen card
  with a mandatory reason (10–500 characters); other statuses are rejected.
- **FR-019**: A hold MUST be released only by a compliance officer other than the one who
  placed it, with a mandatory reason; the card then returns to its prior status.
- **FR-020**: While a hold exists, all authorizations MUST be declined and every cardholder
  change (unfreeze, limits, close) MUST be rejected; freeze succeeds with no change.
- **FR-021**: The system MUST flag a customer for compliance review when they issue 3 or more
  cards within 24 hours or toggle freeze 10 or more times within 1 hour; the flag MUST NOT
  block the action.
- **FR-022**: Compliance officers MUST be able to view and export the audit trail as CSV or JSON
  for a date range of at most 31 days, filtered by customer or card.

**Audit, privacy, security**

- **FR-023**: Every change of card, limit, hold, or flag, and every denied access attempt, MUST
  produce one audit record with actor, role, action, target, before/after, reason, request
  reference, and time.
- **FR-024**: Audit records MUST be tamper-evident (each linked to the previous one) and kept
  7 years. No one can edit or delete them.
- **FR-025**: Full card number, CVV, and expiry MUST never be stored, logged, or shown outside
  the processor's secure view.
- **FR-026**: A cardholder MUST only ever see or act on their own cards; other cards MUST look
  like they do not exist.
- **FR-027**: Every change request MUST carry a unique request key; a repeat within 24 hours
  MUST return the first result without a second change; the same key with different content
  MUST be rejected.
- **FR-028**: Two changes to the same card at the same time MUST NOT both apply on stale data;
  the later one MUST be rejected with "card changed, reload".

**Capacity and resilience**

- **FR-029**: The system MUST limit each customer to 30 changes/min, 120 reads/min, and
  5 reveals/hour, and tell them when they can retry.
- **FR-030**: Pending cards not confirmed by the processor within 10 s MUST become Failed;
  a reconciliation check every 5 min MUST align card statuses with the processor.
- **FR-031**: New transactions MUST appear in the customer's list within 5 s of the processor
  event (95% of events).

### Key Entities

- **Customer**: a verified bank client (identity from the existing bank system); owns cards.
- **Card**: belongs to one customer; processor token, last 4, nickname, status, hold flag,
  version, created/closed time.
- **Card Limits**: per-transaction, daily, monthly values for one card (each optional).
- **Spend Counter**: amount spent on a card in one daily or monthly window.
- **Transaction**: a processor event for a card: type, amount, currency, merchant name and
  category, processor sequence, time, status.
- **Authorization Decision**: the answer to one processor authorization request with reason and
  the card version used.
- **Compliance Hold**: who placed it, reason, time; who released it, reason, time.
- **Velocity Flag**: customer, rule hit, time, review status.
- **Audit Record**: one entry in the tamper-evident trail.
- **Request Key Record**: request key, content fingerprint, stored response, expiry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A customer issues a card and sees it in the list in under 30 seconds end to end.
- **SC-002**: After a freeze confirmation, 100% of authorizations that arrive 1 second or later
  are declined.
- **SC-003**: 99% of authorization answers reach the processor within 150 ms; 0% of timeouts
  become approvals.
- **SC-004**: 95% of screen data loads (card list, card details, transactions page) complete
  within 200 ms on the server side; 95% of changes within 400 ms.
- **SC-005**: 0 occurrences of full card numbers in logs, traces, error reports, or exports,
  checked by automated scan on every release.
- **SC-006**: 0 duplicate cards or duplicate transactions under retry tests of 1 000 repeated
  requests.
- **SC-007**: 100% of state changes in a reconciliation sample have exactly one matching audit
  record; the exported audit chain verifies with no breaks.
- **SC-008**: An audit export for 31 days and up to 1 000 000 records completes within
  5 minutes.
- **SC-010**: Authorization service available 99.95% of each month; customer and ops screens
  99.9%; no committed change is lost after a failure; service back within 15 minutes.
- **SC-011**: The service meets SC-003 and SC-004 at 300 authorizations/s with 2 M cards and
  1 year of transactions loaded.
- **SC-012**: 95% of new transactions are visible to the customer within 5 seconds.
- **SC-009**: Fraud-reported purchases after the customer pressed freeze: 0.

## Assumptions

- Customers are already verified (KYC done) and signed in through the bank's existing login.
- A licensed card processor issues cards, holds card data in its PCI DSS vault, calls our
  authorization endpoint, and sends transaction events; its contract is stable.
- All cards are in UAH; currency conversion is out of scope.
- Spend counters use authorization amounts; later settlement differences adjust counters on
  clearing.
- Audit retention of 7 years is an assumed regulatory baseline.
- Performance numbers are assumed targets, chosen to leave the processor and card scheme
  enough time inside their own authorization timeouts.
- Out of scope: physical cards, PIN, card delivery, KYC, disputes and chargebacks, FX,
  notifications beyond the in-app status.
