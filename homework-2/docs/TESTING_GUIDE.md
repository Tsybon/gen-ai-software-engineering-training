# Testing Guide: Support Ticket System

Audience: QA engineers. Covers the automated test suite (`homework-2/tests/`), sample data, the manual web UI checklist, and performance thresholds.

## 1. Test Pyramid

```mermaid
flowchart TB
    PERF["Performance tests: 5 tests, benchmarks with thresholds"]
    INT["Integration tests: 26 tests, API endpoints and workflows"]
    UNIT["Unit tests: 65 tests, model validation, categorization, CSV, JSON and XML parsers"]
    PERF ~~~ INT ~~~ UNIT
```

Counts include every parametrized case (see section 4).

## 2. Setup and Running Tests

Setup (run once, from `homework-2/`):

```bash
cd homework-2
uv venv -p 3.12 .venv
uv pip install -p .venv -r requirements.txt
```

Commands:

| Goal | Command |
|------|---------|
| Full suite | `cd homework-2 && .venv/bin/pytest` |
| Coverage with terminal and HTML report | `.venv/bin/pytest --cov --cov-report=term-missing --cov-report=html:docs/coverage` |
| Single file | `.venv/bin/pytest tests/test_import_csv.py` |
| Single test | `.venv/bin/pytest tests/test_ticket_api.py::test_delete_ticket_then_404` |
| Performance tests only | `.venv/bin/pytest -m performance` |
| Everything except performance | `.venv/bin/pytest -m "not performance"` |

Coverage settings come from `pyproject.toml`: source `src/app`, branch coverage on, `fail_under = 85`.

## 3. Test Files

| File | Tests | Level | What it covers |
|------|------:|-------|----------------|
| `test_ticket_model.py` | 20 | Unit | Pydantic validation of `TicketCreate`/`Ticket`/`TicketUpdate`: email, subject and description length, enums, metadata, unknown fields, tag trimming |
| `test_categorization.py` | 23 | Unit | Classifier rules: categories, priorities, urgent-wins rule, confidence, keywords, whole-word matching, logging |
| `test_import_csv.py` | 8 | Unit (parser) | CSV import: sample file, row-level errors, tag and metadata column mapping, malformed CSV, bad header, column overflow, empty, non-UTF-8, header-only |
| `test_import_json.py` | 8 | Unit (parser) | JSON import: sample file, wrapped object, invalid records, malformed JSON with line number, non-array input, non-object records, empty array |
| `test_import_xml.py` | 6 | Unit (parser) | XML import: sample file, nested tags and metadata, invalid records, malformed XML, wrong root element, entity-expansion attack |
| `test_ticket_api.py` | 20 | Integration | REST endpoints: create (201/400), list and filters, get (404, malformed id), update, resolved_at logic, delete, auto-classify, manual override, import errors (400, 413), UI served at `/` |
| `test_integration.py` | 6 | Integration (workflows) | Full ticket lifecycle, bulk CSV import with classification, concurrent requests, combined filters, tag/assignee/customer filters, manual override surviving re-classify and mixed import |
| `test_performance.py` | 5 | Performance | Timing thresholds for create, import, classify, filtered list, concurrent creates (section 6) |
| `conftest.py` | n/a | Shared | Fixtures: `app`, `client` (FastAPI TestClient), `payload`, and the `upload()` helper that reads files from `tests/fixtures/` |

Total: 96 collected test items.

Counting note: parametrized tests count once per case. In `test_ticket_model.py`, the 20 items are: email (4), subject (3), description (2), enum fields (3), metadata (3), plus 5 single tests. In `test_categorization.py`, the 23 items are: categories (6), priorities (9), plus 8 single tests.

Counts come from `.venv/bin/pytest --collect-only -q`.

## 4. Sample Test Data

Sample and invalid data is stored in two identical locations, `demo/` and `tests/fixtures/` (verified byte-identical). Tests read from `tests/fixtures/`; `demo/` is for manual testing.

| File pattern | Records | Purpose |
|--------------|--------:|---------|
| `sample_tickets.csv` | 50 | Valid bulk import |
| `sample_tickets.json` | 20 | Valid bulk import |
| `sample_tickets.xml` | 30 | Valid bulk import |
| `invalid_tickets.csv` | 6 rows (3 valid, 3 invalid) | Row-level validation errors |
| `invalid_tickets.json` | 6 records (1 valid, 5 invalid) | Record-level validation errors |
| `invalid_tickets.xml` | 6 tickets (1 valid, 5 invalid) | Record-level validation errors |
| `malformed.csv`, `malformed.json`, `malformed.xml` | n/a | Unparseable files (expect HTTP 400) |

Regeneration: `.venv/bin/python scripts/gen_samples.py` (deterministic; writes both `demo/` and `tests/fixtures/`). Do not edit the sample files by hand; change the generator instead.

## 5. Manual Testing Checklist (Web UI)

Start the server:

```bash
cd homework-2
.venv/bin/uvicorn app.main:app --app-dir src --port 8000
```

Open http://localhost:8000. Use files from `demo/` for import steps.

- [ ] **List:** the ticket table loads; the count label shows the number of tickets.
- [ ] **Filters:** choose a Category, Priority and Status in turn; the table narrows each time. Combine two filters. Reset clears them all.
- [ ] **Empty state:** a filter with no matches shows "No tickets match. Create one or import a file."
- [ ] **Create, validation:** click "New ticket" and Save with empty fields. Each required field shows an error. Enter an invalid email and a description under 10 characters; both are rejected.
- [ ] **Create, valid:** fill all required fields, keep "Auto-classify on create" checked, Save. The new ticket appears with a category and priority.
- [ ] **Edit:** open a ticket, click Edit, change Status or Assigned to, Save. The change shows in the table and the details view.
- [ ] **Details and classification:** open a ticket. Description, fields and the Classification section are shown.
- [ ] **Auto-classify button:** in details, click Auto-classify. The Classification section fills in and the category updates.
- [ ] **Manual override:** change Category or Priority by hand. The classification is marked as a manual override.
- [ ] **Import, valid:** Import file, pick `demo/sample_tickets.csv`, keep auto-classify checked, Upload. The result reports 50 successful, 0 failed. Repeat with the `.json` (20) and `.xml` (30) files.
- [ ] **Import, invalid:** upload `demo/invalid_tickets.csv`. The result lists failed records with row numbers and field names.
- [ ] **Import, malformed:** upload `demo/malformed.json` and `demo/malformed.xml`. The result shows a parse error (the JSON error includes a line number). No tickets are created.
- [ ] **Delete (two-click confirm):** open a ticket and click Delete. The button changes to "Click again to delete" and the ticket is not yet removed. Click again. The toast "Ticket deleted" appears and the ticket is gone from the list.
- [ ] **Mobile width 390px:** in browser DevTools, set the viewport to 390px wide. Check that the filters, table, and dialogs are usable, with no horizontal page scroll (the stylesheet has a breakpoint at 720px).

## 6. Performance Benchmarks

Thresholds are asserted in `tests/test_performance.py`. Measured values are the ranges observed in repeated runs on the development machine; re-measure on your own hardware.

| Test | Threshold | Measured |
|------|-----------|----------|
| `test_create_100_tickets_under_2s`: 100 sequential POST `/tickets` | < 2.0 s | 0.54 to 0.71 s |
| `test_import_50_csv_with_classification_under_1s`: import of `sample_tickets.csv` with auto-classify | < 1.0 s | 57 to 80 ms |
| `test_classify_1000_texts_under_2s`: 1000 classify calls | < 2.0 s | 0.25 s without log capture; 0.60 s under pytest log capture |
| `test_filtered_list_over_1000_tickets_under_500ms`: filtered GET over 1000 tickets | < 500 ms | about 12 ms |
| `test_50_concurrent_requests_under_3s`: 50 concurrent POST `/tickets` | < 3.0 s | 0.16 to 0.25 s |

Note: the classify benchmark is slower under pytest because the classifier logs every decision at INFO level. A slowdown there under pytest is expected, not a regression.

## 7. Current Results

- Last run: **96 passed**, 1 warning (a Starlette `TestClient` DeprecationWarning about `anyio.abc.BlockingPortal`, from the third-party library, not the application).
- Coverage: **99.51% total** (branch coverage on `src/app`), from `docs/coverage_report.txt`.
  - `classifier.py` 100%, `models.py` 100%, `store.py` 100%.
  - `importers.py` 99%: one partial branch, line 67 to 69.
  - `main.py` 99%: one partial branch, line 175 to 177.
- Threshold: `fail_under = 85`. The run passes it with margin.
