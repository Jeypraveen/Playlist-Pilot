# Dead Code & Cleanup Audit Report — Stage R, Phase 1

- **Date:** 2026-12-10
- **Branch:** `redesign`
- **Method:** Python AST symbol/reference scan across `backend/`, `scripts/`, `tests/`, `frontend/`, `.github/workflows/`, and `*.sql`, combined with `ruff check --select F401,F841,F811,ARG,PIE,ERA .` and targeted grep checks across all `Settings` fields, `messages.TEXT` keys, `Repository` methods, SQL tables, and `conftest.py` fixtures.

---

## 1. Clearly Dead Items Removed (Zero Behavior Change)

| Location | Symbol / Code | Evidence | Action |
| --- | --- | --- | --- |
| `backend/config.py:11` | `LANGUAGES = ("english", "spanish", "tamil")` | Only 1 occurrence in the entire repo (its own definition). Never imported or referenced by any backend module, script, test, or CI workflow (`backend/models.py` defines `Language` directly). | **Removed** (1 line) |
| `backend/services.py:350, 353` | Unused parameter `draft: dict \| None` on `PlaylistService._finish_chat(...)` | Flagged by `ruff ARG002` (`backend/services.py:353:72`). `_finish_chat` is a private helper called only at `backend/services.py:350` (not an API route, script, or test target), and `draft` is never read in its body. | **Removed parameter & call arg** |
| `backend/agents.py:126, 374–375` | `Run.reply_language: str \| None = None` and assignment in `step()` | Since Stage A7c (`63c8112`), `backend/services.py:349` computes `reply_lang` deterministically from `messages.detect_language(message)`. `run.reply_language` had 0 readers anywhere in `backend/`, `scripts/`, or `tests/`. | **Removed** (3 lines) |

**Total removed:** 5 lines across 3 files (`backend/config.py`, `backend/services.py`, `backend/agents.py`), 0 files deleted.

---

## 2. Audited Items Intentionally Kept (Uncertain, Dispatch Contracts, or Standalone Utilities)

| Location | Item | Why Kept |
| --- | --- | --- |
| `scripts/package.py` | Standalone zip packager (`playlist-pilot.zip`; includes `"PLAN.md"` in `INCLUDE` list) | Not referenced by `backend/`, `tests/`, `README.md`, or CI, but kept as a standalone developer utility and per project rule never to delete files without explicit user approval. |
| `backend/agents.py:61–62, 358–359` | `"reply_language"` instruction in `SUPERVISOR_TOOLS` and `PROMPTS["solo"]` | Even though `Run.reply_language` is no longer read, editing prompt wording could alter live LLM token distributions (violating Phase 1's strict "NO behavior change" rule), and `tests/test_chat.py` asserts on that prompt rule. |
| `backend/agents.py:243, 318, 324` & `backend/operations.py:640, 678` | Unused parameters on `get_playlist(run, args)`, `undo_preview(run, args)`, `refuse(run, args)`, `rename(state, op, ctx)`, `remove_duplicates(state, op, ctx)` (`ruff ARG001`) | Required to match uniform dispatch table signatures (`TOOLS: dict[str, Callable[[Run, dict], ...]]` and `HANDLERS`). |
| `backend/api.py` (`/draft`, `/songs`, `/profile`, `/admin/songs/*`), `backend/main.py` (`app_error`, `safety_net`), `backend/models.py` (`@field_validator` methods) | Functions with 1 Python AST name occurrence | Active FastAPI HTTP endpoints, middleware/exception handlers, and Pydantic validators registered via decorators and exercised by HTTP tests / `frontend/app.js`. |
| `backend/config.py` (`Settings`), `backend/messages.py` (`TEXT`), `backend/schema.sql` + `backend/migration_2.sql`, `backend/repository.py`, `tests/conftest.py` | All 26 settings, 17 message templates, 11 SQLite tables, repository methods, and test fixtures | Verified active callers across runtime code and/or test suites. |
