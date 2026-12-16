# Grill-me log

Questions asked one at a time, each with a recommended answer. Q1–Q2 were answered by the
student. From Q3 on the student delegated: the agent took its own recommendation.

| # | Question | Decision | Why |
|---|----------|----------|-----|
| 1 | Which finance product? | Virtual cards | Brief's example; rich edge cases. (student) |
| 2 | Retail or corporate users? | Retail customers | Fewer roles, clearer story. (student) |
| 3 | Max active cards per customer? | 5 | Limits abuse and fraud surface; common in neobanks. |
| 4 | Card types? | Standard (multi-use) only | Single-use cards add a state machine branch with little extra learning. |
| 5 | Which limits? | Per-transaction, daily, monthly; all optional | Covers the brief; daily/monthly windows give real edge cases. |
| 6 | Limit time zone? | Europe/Kyiv calendar day and month | Customer-facing windows must match the customer's calendar. |
| 7 | Currency and money format? | One currency per card (UAH, ISO 4217), integer minor units | No floats; no FX in scope. |
| 8 | Who may unfreeze? | Cardholder for own freeze; compliance hold only by a second compliance officer | Four-eyes control on risk decisions. |
| 9 | Does a compliance hold block the cardholder's unfreeze? | Yes; hold wins over any customer action | Regulator expectation: ops decision cannot be undone by the subject. |
| 10 | Is close reversible? | No; terminal state | Simple, auditable; customer issues a new card. |
| 11 | Duplicate requests? | `Idempotency-Key` required on all writes, kept 24 h | Mobile retries must not create two cards. |
| 12 | Concurrent writes on one card? | Row lock + version check; loser gets 409 | Deterministic outcome, no lost update. |
| 13 | Authorization timeout behaviour? | Processor declines (fail closed) | Safer for money than approve-on-timeout. |
| 14 | Audit storage? | Append-only table with hash chain, 7-year retention (assumed) | Tamper evidence; typical banking retention. |
| 15 | What may support agents see? | Masked data only (last 4, status, limits); no reveal | Least privilege. |
| 16 | Personal data in logs? | Never PAN/CVV; customer IDs only, no names/phones | GDPR / Ukrainian personal data law; PCI DSS. |
| 17 | Velocity/fraud signals? | Flag ≥ 3 card issues in 24 h or ≥ 10 freeze toggles in 1 h for compliance review | Simple, explainable rules in scope; ML scoring out of scope. |
| 18 | Stack? | Python 3.12, FastAPI, PostgreSQL 16, outbox | Same as Homework 2; agent knows it. |
| 19 | Authorization latency budget? | p99 ≤ 150 ms (assumed) | Card schemes give the issuer a few seconds total; processor needs headroom. |
| 20 | Pagination? | Cursor, 50 default, 100 max | Offsets break on live transaction feeds. |
