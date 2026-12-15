# 🎧 Homework 2: Intelligent Customer Support System

> **Student Name**: Serhii Tsybulnik (GitHub: Tsybon)
>
> **AI Tools Used**: Claude Code (Claude Opus 5.5 as the main agent; Sonnet 5.5 and Haiku 5.5 as sub-agents for documentation), claude-mem (memory plugin)

A customer-support ticket system. It imports tickets from CSV, JSON and XML files, assigns a category and priority automatically using keyword rules, and comes with a responsive web UI for support agents.

## Features
- **REST API**: ticket CRUD, bulk import (CSV / JSON / XML) returning a per-record error summary, and filtering by category, priority, status, assignee, customer and tag.
- **Validation**: email format, subject 1–200 and description 10–2000 characters, enums, and rejection of unknown fields. A malformed file returns `400` with a readable message.
- **Auto-classification**: 6 categories and 4 priority levels. Each result includes confidence (0–1), reasoning and the keywords found. It can run automatically on create or import (`?auto_classify=true`), a manual override is marked with `manual_override`, and every decision is logged.
- **Web UI** (plain HTML/CSS/JS):
  - list with filters
  - create and edit forms with client-side validation
  - details view with the classification result
  - file import with a summary
  - auto-classify button
  - success and error toasts
  - mobile layout
- **Tests**: 96 tests, **99.5% coverage**, including integration and performance tests.

## Architecture
```mermaid
flowchart LR
    UI[Web UI<br/>static HTML/CSS/JS] -->|fetch JSON / multipart| API[FastAPI routes<br/>main.py]
    API --> V[Pydantic models<br/>models.py]
    API --> I[Importers<br/>CSV / JSON / XML]
    API --> C[Classifier<br/>keyword rules]
    API --> S[(TicketStore<br/>in-memory)]
    I --> V
```
Details are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Tech stack
| Layer | Choice |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2, defusedxml |
| Frontend | Plain HTML / CSS / JavaScript, served by the same FastAPI app |
| Storage | In-memory, thread-safe (data resets on restart) |
| Tests | pytest, pytest-cov, httpx |

## Installation and run
Requires [uv](https://docs.astral.sh/uv/) (or Python 3.12 + pip).
```bash
cd homework-2
uv venv -p 3.12 .venv
uv pip install -p .venv -r requirements.txt
.venv/bin/uvicorn app.main:app --app-dir src --port 8000
```
- UI: http://localhost:8000
- Interactive API docs: http://localhost:8000/docs

To load sample data, use **Import file** in the UI and pick a file from `demo/`, or run:
```bash
curl -F "file=@demo/sample_tickets.csv" "http://localhost:8000/tickets/import?auto_classify=true"
```

## Running tests
```bash
.venv/bin/pytest                                   # all tests
.venv/bin/pytest --cov --cov-report=term-missing   # with coverage (fails under 85%)
.venv/bin/pytest -m performance                    # benchmarks only
```
The latest report is in [docs/coverage_report.txt](docs/coverage_report.txt), and the HTML version is generated in `docs/coverage/`.

## Project structure
```
homework-2/
├── src/app/
│   ├── main.py          # FastAPI app, routes, error handling
│   ├── models.py        # Ticket schema + validation
│   ├── importers.py     # CSV / JSON / XML parsers
│   ├── classifier.py    # category / priority rules
│   ├── store.py         # in-memory repository
│   └── static/          # web UI
├── tests/               # 8 test modules + fixtures/
├── demo/                # sample_tickets.{csv,json,xml} + invalid/malformed files
├── scripts/gen_samples.py
├── docs/                # API_REFERENCE, ARCHITECTURE, TESTING_GUIDE, memory-setup, AI_USAGE, screenshots/
├── PLAN.md              # plan + requirements checklist
└── requirements.txt
```

## Documentation
| File | Audience | Written by |
|---|---|---|
| README.md | Developers | Claude Opus 5.5 |
| [docs/API_REFERENCE.md](docs/API_REFERENCE.md) | API consumers | Claude Sonnet 5.5 |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Technical leads | Claude Opus 5.5 |
| [docs/TESTING_GUIDE.md](docs/TESTING_GUIDE.md) | QA engineers | Claude Haiku 5.5 |

## Screenshots
| | |
|---|---|
| Ticket list | ![UI](docs/screenshots/ui.png) |
| Details + classification | ![Details](docs/screenshots/ui_details.png) |
| Form validation | ![Form](docs/screenshots/ui_form_validation.png) |
| Import summary | ![Import](docs/screenshots/ui_import.png) |
| Mobile | ![Mobile](docs/screenshots/ui_mobile.png) |
| Coverage | ![Coverage](docs/screenshots/test_coverage.png) |

## Memory plugin
[claude-mem](https://github.com/thedotmack/claude-mem) 17.0.2 gives Claude Code persistent memory across sessions. It is a development tool only, not part of the app.

- Installed locally with the Claude provider: no extra account, no API key, cloud sync off.
- It stores observations and explicit notes about this homework (stack choice, classifier rules, import contract, test numbers, doc authorship, setup pitfalls) in `~/.claude-mem/`, outside the repo.
- A new session in the project folder gets a compact index of these records injected at start; details are fetched with `/mem-search`.

Setup, stored records, recall evidence and privacy notes: [docs/memory-setup.md](docs/memory-setup.md).

| | |
|---|---|
| Plugin active | ![Active](docs/screenshots/memory_plugin_active.png) |
| Stored records | ![Records](docs/screenshots/memory_observations.png) |
| Recall in a new session | ![Recall](docs/screenshots/memory_recall.png) |
