# Architecture

Audience: technical leads. Scope: Homework 2, a single-process ticket system with no external services.

## High-level view
```mermaid
flowchart TB
    subgraph Browser
        UI[Web UI - index.html, app.js, styles.css]
    end
    subgraph FastAPI process
        R[Routes and error handlers - main.py]
        M[Pydantic models - models.py]
        IM[Importers - importers.py]
        CL[Classifier - classifier.py]
        ST[(TicketStore - store.py, in-memory dict + Lock)]
        SF[StaticFiles mount at /]
    end
    UI -- JSON and multipart over HTTP --> R
    SF -- serves --> UI
    R --> M
    R --> IM
    IM -- raw dicts --> M
    R --> CL
    R --> ST
    CL -. log .-> LOG[[logger support.classifier]]
```

## Components
| Module | Responsibility |
|---|---|
| `main.py` | Contains `create_app()`. It defines the routes for CRUD, import and auto-classify, maps validation errors to `400 {"error","details"}` and `HTTPException` to the same shape, enforces the 5 MB upload limit, maintains `resolved_at`, and sets the manual-override flag. Static UI is mounted last so API routes take priority. |
| `models.py` | Enums (category, priority, status, source, device type), `TicketCreate` / `TicketUpdate` / `Ticket` / `Classification`. Field constraints live in the schema: email, length limits, enums, and `extra="forbid"`. |
| `importers.py` | Detects the format from the file extension or content type. Parses CSV (`csv.DictReader`, strict), JSON (an array or `{"tickets": [...]}`) and XML (`defusedxml`, root `<tickets>`). Returns raw dicts. Raises `ImportFormatError` only when the whole file cannot be parsed. |
| `classifier.py` | Keyword rules. Patterns are whole-word, case-insensitive and treat a curly apostrophe like a straight one. Precompiled patterns are cached. Returns category, priority, confidence, reasoning and keywords, and logs every decision. |
| `store.py` | `TicketStore`: a dict keyed by UUID, guarded by `threading.Lock`. |
| `static/` | Plain JS UI with no build step. All data comes from the API, and `esc()` HTML-escapes user text. |

## Data flows
### Bulk import with auto-classification
```mermaid
sequenceDiagram
    actor Agent
    participant UI as Web UI
    participant API as POST /tickets/import
    participant IMP as importers
    participant MOD as TicketCreate
    participant CLS as classifier
    participant ST as TicketStore
    Agent->>UI: choose file, tick auto-classify
    UI->>API: multipart file, ?auto_classify=true
    API->>API: size check, 413 if over 5 MB
    API->>IMP: detect_format + parse
    alt file unparseable
        IMP-->>API: ImportFormatError
        API-->>UI: 400 error message
    else parsed
        IMP-->>API: list of raw records
        loop each record
            API->>MOD: model_validate
            alt invalid
                MOD-->>API: ValidationError, add to failed list with record number
            else valid
                API->>CLS: classify subject + description
                CLS-->>API: Classification
                API->>ST: save
            end
        end
        API-->>UI: 201 summary - or 400 if nothing was created
    end
    UI-->>Agent: totals + per-record errors
```

### Create, then manual override
```mermaid
sequenceDiagram
    participant C as Client
    participant API as FastAPI
    participant CLS as classifier
    participant ST as TicketStore
    C->>API: POST /tickets?auto_classify=true
    API->>CLS: classify
    CLS-->>API: category, priority, confidence
    API->>ST: save ticket with classification
    API-->>C: 201 ticket
    C->>API: PUT /tickets/id with category
    API->>ST: get
    API->>API: merge changes, set classification.manual_override = true
    API->>ST: save new Ticket instance
    API-->>C: 200 updated ticket
```

## Classification rules
- **Category**: the classifier counts keyword hits for each category. The category with the most hits wins. Ties go to the more specific category, in this order: bug_report > account_access > billing_question > feature_request > technical_issue. With no hits the result is `other`.
- **Priority**: the first matching tier wins, checked in the order urgent → high → low. The default is `medium`. The keywords are the ones from TASKS.md: urgent = can't access, critical, production down, security; high = important, blocking, asap; low = minor, cosmetic, suggestion.
- **Confidence**: `min(1, share × (0.5 + 0.2 × hits))`. `share` is the fraction of all category hits that went to the winning category. Mixed signals therefore lower confidence, and more agreeing evidence raises it. With no hits confidence is fixed at 0.3.

## Design decisions and trade-offs
| Decision | Why | Cost |
|---|---|---|
| In-memory store with a lock | Matches the scope: no DB is required, setup is instant, and tests are isolated because each `create_app()` gets a fresh store | Data is lost on restart and the app runs as a single process only |
| Rule-based classifier, not an LLM | Deterministic, testable, free, and fast (~0.25 ms per ticket); the rules come straight from the assignment | Keyword lists miss synonyms and context. A weak keyword (`request`) caused a false hit during manual testing and was removed. |
| Per-record import validation | One bad row should not reject the whole file; the summary reports the record number, field and message | Partial imports are possible, which the response makes explicit |
| `400` instead of FastAPI's default `422` | The assignment lists 201 / 400 / 404 | Non-standard compared with FastAPI conventions |
| Immutable updates (`model_copy`, building a new `Ticket` on PUT) | No hidden mutation, and the full model is re-validated on every update | Small allocation overhead |
| UI served by the same app | No CORS and one command to run | The UI and API can't be deployed separately without adding CORS |
| No-build plain JS UI | Nothing to install for the front end | No component reuse or type checking |

## Security considerations
- XML is parsed with `defusedxml`, which rejects XXE and entity-expansion attacks (covered by a test).
- Uploads are limited to 5 MB (`413`). Files must be UTF-8.
- `extra="forbid"` rejects unknown fields, and enums and lengths are validated server-side as well as in the browser.
- The UI escapes all user-provided text before inserting it as HTML.
- **No authentication or authorization.** This was out of scope for the homework, so the app must not be exposed publicly as-is.

## Performance considerations
Filtering is O(n) over memory, which is fine at the homework's scale. Measured on a laptop:

| Operation | Result |
|---|---|
| Create 100 tickets via API | ≈ 0.54 s |
| Import 50 CSV tickets with classification | ≈ 57 ms |
| Classify 1000 texts | ≈ 0.25 s |
| Filtered list over 1000 tickets | ≈ 12 ms |
| 50 concurrent creates | ≈ 0.16–0.25 s |

Scaling further would need a database with indexes on category, priority and status, plus pagination on `GET /tickets`.
