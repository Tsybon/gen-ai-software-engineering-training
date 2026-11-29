# AI usage log

How AI tools were used to build this homework, following the Context-Model-Prompt idea:
- **Context**: what the agent was given.
- **Model**: which model did the work.
- **Prompt**: what it was asked to do.

## Session 1 — 2026-11-29 (Claude Code, main model Claude Opus 5.5)

| Step | Context given | Model | Prompt / outcome |
|---|---|---|---|
| Requirements | The assignment text and links pasted by the student. The agent fetched `homework-2/TASKS.md` and the repo README itself (`gh api`) and checked issue #2, which is closed with no stack decision. | Opus 5.5 | "Read the original HW2 and tell me what needs to be done", then a plain-language explanation for a non-programmer |
| Plan | TASKS.md | Opus 5.5 | "Make the plan and do it" → `PLAN.md` with a checklist of every grading item |
| Backend | The plan; ticket model from TASKS.md | Opus 5.5 | FastAPI app, Pydantic validation, CSV/JSON/XML importers, keyword classifier |
| Sample data | Ticket model | Opus 5.5 | `scripts/gen_samples.py`: deterministic 50/20/30 tickets plus invalid and malformed files |
| Tests | Source code | Opus 5.5 | 8 test modules (96 tests). The first run found 1 real bug: a non-object JSON record produced a confusing error message. The bug was fixed. |
| UI | API contract | Opus 5.5 | Plain HTML/CSS/JS. Checked in a real browser with Playwright: list, details, validation, import, mobile at 390px. |
| Tuning | Live UI showed "Production down … every request" counted a `request` keyword hit for feature_request | Opus 5.5 | Removed the weak keyword. Also precompiled the regexes, because the classify benchmark was close to its limit. |
| API_REFERENCE.md | Source files + demo data | **Sonnet 5.5** (sub-agent) | Write the API reference for API consumers, with cURL for every endpoint |
| ARCHITECTURE.md | Source files + measured benchmarks | **Opus 5.5** | First attempt was delegated to a Fable 5.2 sub-agent, which stopped immediately (that model needs usage credits) and wrote nothing. Rewritten by the main Opus agent. |
| TESTING_GUIDE.md | Tests, fixtures, coverage report | **Haiku 5.5** (sub-agent) | QA guide with a test pyramid, manual checklist and benchmark table |
| README.md | Everything above | Opus 5.5 | Developer README |

Why different models: the assignment asks for it (Task 4). It also matched the effort each document needed. The API reference is mechanical, the architecture document needs trade-off reasoning, and the testing guide is mostly checklists and tables.
