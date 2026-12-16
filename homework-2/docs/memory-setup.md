# Memory plugin: claude-mem

## What and why
[claude-mem](https://github.com/thedotmack/claude-mem) is a memory plugin for Claude Code. A background observer turns each session's tool activity into short "observations" and session summaries. These are stored locally in SQLite (`~/.claude-mem/`). The next session in the same project starts with a compact index of them, and the agent can search the details with the `mem-search` skill / MCP tools.

claude-mem is used only as a tool for the AI coding agent. It is **not** part of the customer support app.

## Installation (done 2026-11-29)
```bash
CLAUDE_MEM_ONLINE_OPTIN=false npx -y claude-mem@17.0.2 install --ide claude-code --provider claude
```
- `--provider claude` runs the observer on the existing Claude (Anthropic) plan. No claude-mem account, no paid trial, no API key.
- Installer result: `Version 17.0.2 · Agents: claude-code · Account: Not required (local provider) · Cloud sync: OFF (local)`.
- The worker runs locally at `http://127.0.0.1:37701`, and the viewer is at `/viewer`.
- Claude Code must be restarted afterwards so the plugin hooks load. Memory injection starts with the second session in a project.

Equivalent install from inside Claude Code:
```
/plugin marketplace add thedotmack/claude-mem
/plugin install claude-mem
```

Evidence: [screenshots/memory_plugin_active.png](screenshots/memory_plugin_active.png), showing the viewer running with cloud sync off.

## What was stored
During the HW2 review session (2026-11-29) claude-mem holds 16 records for project `HM2` (claude-mem names projects after the local folder): observations captured automatically by the observer plus explicit notes saved with the `save_memory` MCP tool. The explicit notes:

| # | Title | Why it is worth remembering |
|---|---|---|
| 9 | Stack decision: FastAPI + Pydantic + in-memory store + plain JS UI | Stack issue was closed without guidance; records the choice and the run command |
| 10 | Classifier: keyword rules, 6 categories, 4 priorities, confidence + log | Core Task 2 behaviour and the `manual_override` rule |
| 11 | Import: CSV/JSON/XML with per-record error summary, malformed file → 400 | Import contract and where sample / fixture files live |
| 12 | Tests: 96 tests, 99.5% coverage, gate 85% | Verified numbers and the per-module minimum counts |
| 13 | Docs: 4 files, 5 Mermaid diagrams, written by different models | Which model wrote which doc (a task requirement) |
| 14 | claude-mem gotcha: worker needs Bun; `CAPTURE_BROKEN` is a stale marker | Setup pitfall that would otherwise be re-debugged |

Automatic observations from the same session include the project status check ("Tasks 1–6 done, Task 7 open"), the `rtk find` limitation and the screenshot capture.

Evidence: [screenshots/memory_observations.png](screenshots/memory_observations.png) (viewer timeline, 16 records, cloud sync off).

## Recall in a new session
Checked on 2026-11-29 in a fresh Claude Code session in the project folder. The only prompt was: *"що ти пам'ятаєш про ДЗ2?"* ("what do you remember about HW2?").

- The agent had no chat history. It loaded claude-mem records through the MCP tool `get_observations` (#1, #3, #4, #8, #10, #17, #19) and answered from them without reading project files.
- It correctly restored:
  - the stack (FastAPI + Pydantic, in-memory store, plain JS UI);
  - the import contract (per-record errors, malformed file → 400);
  - the classifier rules (6 categories, 4 priorities, confidence, `manual_override`, decision log);
  - the test numbers (96 tests, 99.5% coverage, 85% gate);
  - who wrote which doc;
  - the exact Task 7 status, including that the recall item was the only one still open.
- Limitation seen: in this environment another plugin's SessionStart hook runs first, so claude-mem's automatic start-of-session index was skipped. The startup banner said "no memory yet". Recall still worked because the agent queried memory through the MCP tools. Without that hook conflict the index is injected automatically.

Evidence: [screenshots/memory_recall.png](screenshots/memory_recall.png). It is rendered from that session's transcript and shows the prompt, the MCP call and the full answer, with no machine paths.

## Privacy and what is committed
- The memory database lives in `~/.claude-mem/` on the developer machine. It is **not** committed, and `.claude-mem/` is in `.gitignore`.
- Only this document and the screenshots are committed. They contain no API keys, emails or absolute machine paths.
- Anything sensitive typed in a prompt can be wrapped in `<private>…</private>`, and claude-mem will not store it.

## How a teammate reproduces it
1. Run the install command above, then restart Claude Code.
2. Open the project folder (`homework-2/` or your local checkout) in Claude Code and work as usual. Observations appear live in the viewer.
3. Start a new session in the same folder. The memory index is injected automatically. Ask the agent about the project, or run `/mem-search <query>`.
