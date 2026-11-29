# HW2 — план і чекліст

Джерело: https://github.com/Alexey-Popov/gen-ai-software-engineering-training/blob/main/homework-2/TASKS.md
Issue #2 (стек) — закрите без уточнень → вільний вибір зі списку.

## Стек
- Backend: Python 3.12 + FastAPI + Pydantic (in-memory сховище)
- Frontend: plain HTML/CSS/JS, віддається тим самим FastAPI (`/` → `static/`)
- Тести: pytest + pytest-cov + httpx TestClient
- Пам'ять ШІ: claude-mem (тільки для Claude Code, не в застосунку)

## Структура
```
homework-2/
  src/app/          main.py, models.py, store.py, importers.py, classifier.py, static/
  tests/            test_*.py + fixtures/
  docs/             API_REFERENCE.md, ARCHITECTURE.md, TESTING_GUIDE.md, memory-setup.md, screenshots/
  demo/             sample_tickets.{csv,json,xml} + invalid_*
  README.md
```

## Етапи
1. Каркас, модель, валідація, CRUD
2. Імпорт CSV/JSON/XML + підсумок
3. Класифікатор + `/auto-classify` + лог + override
4. Тести (кількість ≥ вимог) + покриття >85%
5. UI
6. Sample data
7. Документація (4 файли, ≥3 Mermaid)
8. Claude-mem: встановлення, ≥5 записів, нова сесія, скриншоти
9. Скриншоти coverage/UI, фінальна звірка

## Чекліст критеріїв
### Task 1 — API
- [x] POST /tickets (201)
- [x] POST /tickets/import (CSV/JSON/XML)
- [x] GET /tickets з фільтрами
- [x] GET/PUT/DELETE /tickets/:id (404 якщо нема)
- [x] Модель: усі поля, UUID, дати, metadata, tags
- [x] Валідація: email, довжини subject 1–200 / description 10–2000, enum-и
- [x] Підсумок імпорту: total / successful / failed + помилки по рядках
- [x] Битий файл → 400 зі зрозумілим повідомленням
### Task 2 — класифікація
- [x] 6 категорій за ключовими словами
- [x] Пріоритети urgent/high/medium/low за правилами
- [x] POST /tickets/:id/auto-classify → category, priority, confidence, reasoning, keywords
- [x] Опційний авто-запуск при створенні (`?auto_classify=true`)
- [x] Зберігається confidence
- [x] Ручний override (PUT category/priority)
- [x] Лог кожного рішення
### Task 3 — тести
- [x] test_ticket_api ≥11, test_ticket_model ≥9, test_import_csv ≥6, test_import_json ≥5,
      test_import_xml ≥5, test_categorization ≥10, test_integration ≥5, test_performance ≥5
- [x] tests/fixtures/
- [x] Покриття >85%
### Task 4 — документація
- [x] README.md (огляд, Mermaid, встановлення, тести, структура)
- [x] API_REFERENCE.md (усі ендпоінти, схеми, помилки, cURL)
- [x] ARCHITECTURE.md (Mermaid архітектура + sequence, рішення, безпека/швидкодія)
- [x] TESTING_GUIDE.md (Mermaid піраміда, запуск, дані, ручний чекліст, бенчмарки)
- [x] ≥3 Mermaid (є 5); різні моделі: Opus — README/ARCHITECTURE, Sonnet — API_REFERENCE, Haiku — TESTING_GUIDE
### Task 5 — UI
- [x] Список + фільтри category/priority/status
- [x] Створення/редагування з клієнтською валідацією
- [x] Деталі (класифікація, metadata)
- [x] Імпорт файлів
- [x] Auto-classify з результатом
- [x] Повідомлення успіх/помилка; адаптивність; дані лише з API
### Task 6 — інтеграційні
- [x] Повний життєвий цикл
- [x] Імпорт + перевірка авто-класифікації
- [x] 20+ паралельних запитів
- [x] Комбінований фільтр category+priority
### Task 7 — claude-mem
- [x] Встановлено й активне (скриншот memory_plugin_active.png)
- [x] ≥5 записів про ДЗ (16; скриншот memory_observations.png)
- [x] Нова сесія відновлює контекст (сесія b60cd208, 2026-11-29; recall через MCP, бо SessionStart-хук пропущено)
- [x] Скриншот docs/screenshots/memory_recall.png (відрендерено з транскрипту сесії)
- [x] docs/memory-setup.md + секція README «Memory plugin»
- [x] Без секретів і абсолютних шляхів (перевірено grep 2026-11-29)
### Deliverables
- [x] docs/screenshots/test_coverage.png, ui.png memory_plugin_active.png, memory_observations.png, memory_recall.png
- [x] demo/sample_tickets.csv (50), .json (20), .xml (30), invalid файли
- [ ] Коміт/публікація — тільки за окремою командою

## Поза обсягом (не робимо)
БД, автентифікація, SLA, AI-копілот, observability, платні API.
