# Antigravity Progress Record — Playlist Pilot

Bot name: **Mood**
Scope: **Phase A only (backend only, plus moving the API URL in `frontend/app.js` to a single config file for F4).**

---

## Stage A1 — Baseline Setup & First Commit (Completed)

- **Date:** 2026-12-04
- **Environment:** Windows, Python 3.13.2 (`py -3.13`), `.venv` created and `requirements-dev.txt` installed.
- **Checks run:**
  - `.\.venv\Scripts\pytest.exe`: **60 passed in 5.87s** (`test_chat.py`: 28, `test_evaluate.py`: 2, `test_safety.py`: 29, `test_scan.py`: 1). Note: on Windows, `TestClient` requires running outside the restricted terminal sandbox because of AnyIO/Starlette's local socketpair.
  - `.\.venv\Scripts\ruff.exe check .`: **All checks passed!**
  - `.\.venv\Scripts\ruff.exe format --check .`: **25 files would be reformatted, 7 files already formatted** (expected; will be fixed in Stage A2).
  - `.\.venv\Scripts\python.exe scripts/scan_secrets.py`: **No secrets found.**
- **Git & `.env` status:**
  - `.env` and `.env.*` (except `!.env.example`) are confirmed in `.gitignore`.
  - `.env` does not exist on disk and is not tracked by Git.
  - Initialised Git repository (`main` branch) and made the initial baseline commit.
- **Security notice:** User pasted API keys into chat during setup; advised user to revoke and replace both Gemini and Groq keys and put new keys directly into `.env` themselves.

---

## Stage A2 — Code Formatting (Completed)

- **Date:** 2026-12-04
- **Changes:** Ran `ruff format .` across the repo (`25 files reformatted, 8 files left unchanged`) and committed in its own formatting commit.
- **Checks run:**
  - `.\.venv\Scripts\ruff.exe format --check .`: **33 files already formatted**
  - `.\.venv\Scripts\ruff.exe check .`: **All checks passed!**
  - `.\.venv\Scripts\pytest.exe`: **60 passed in 6.34s**
  - `.\.venv\Scripts\python.exe scripts/scan_secrets.py`: **No secrets found.**

---

## Stage A3 & Live API Verification — Audit Completed (Awaiting Approval)

- **Date:** 2026-12-04
- **Official Docs Checked:** Confirmed `gemini-3.5-flash-lite`, `gemini-embedding-2`, and `openai/gpt-oss-120b` match current Google GenAI and Groq documentation and SDK signatures.
- **API Verification (`scripts/verify_api.py` & `API_VERIFICATION.md`):**
  - `.env` confirmed ignored by `.gitignore` and untracked by Git.
  - Direct checks: `gemini_chat` PASS (`2.40s`), `gemini_embeddings` PASS (`0.70s`), `groq_chat` PASS (`1.06s`).
  - Live server chat: English PASS (`4` steps, `10` songs), Spanish PASS (`4` steps, `6` songs), Tamil FAIL (`type: nothing` due to `ops: Field required` + `seen_calls` termination), Groq fallback PASS (`3` steps, `10` songs).
  - Startup `warm_embeddings`: hit `429 Too Many Requests` on batch 2 of 50 songs on cold DB.
- **Audit Summary (Stopped for User Approval before A4):**
  - Confirmed F1–F8 (F8 resolved in A2).
  - Identified additional findings from code audit and live runs: Editor `ops: Field required` + `seen_calls` poisoning on failed calls (High), `sync_embeddings` back-to-back 429 on cold start (High), `_command` cross-playlist draft mismatch (High), Editor trapped when Supervisor misroutes search tasks (Medium), `httpx2` logger not suppressed in `main.py` (Low), `mood.split(",")` whitespace sensitivity and `named_in_message` partial-title protection gap (Medium/Low).

---

## Stage A4 — Fixes & Regression Tests (Completed)

- **Date:** 2026-12-09
- **Fixed findings (each with automated test):**
  - **F1:** Added en/es/ta confirm phrases (`save`, `yes`, `ok save it`, `guardar`, `சேமி`, etc.) as model-free approval **only** when a matching draft exists and no `pending_question` is active; destructive drafts still require explicit confirmation; updated `/api/chat` quota skip to match (`backend/messages.py`, `backend/services.py`, `backend/api.py`).
  - **F3 & A3-3:** Protected pending drafts from silent cross-playlist overwrites in `chat()`, `_command()`, and `feedback()` (`wrong_song` / `block_artist` returns `409 pending_draft_exists`); short commands (`approve`, `save`, `undo`, `cancel`) no longer act on a different playlist's draft (`backend/services.py`, `backend/messages.py`).
  - **F4:** Moved frontend API URL into `frontend/config.js` (`DEPLOYED_API_URL: ""` by default, no guessed Render address), loaded `config.js` in `frontend/index.html`, and updated `frontend/app.js` to raise a clear error when unset (`frontend/config.js`, `frontend/index.html`, `frontend/app.js`).
  - **A3-1:** Normalized flattened tool-call arguments in `step()` (when the model puts parameters at the call top level instead of inside `"args"`), clarified the wrapper format in `EDITOR_TOOLS`, and added a clearer hint on `ValidationError` (`backend/agents.py`).
  - **A3-2:** Added batch pacing (`batch_pause=1.0`) and transient-error retry backoff (`retry_delays=(2.0, 4.0)`) to `sync_embeddings` while letting `LimitError` propagate immediately (`backend/search.py`).
  - **A3-4:** Allowed `editor` to hand off to `curator` once if `supervisor` misroutes a search request, with a loop guard preventing repeat curator delegation (`backend/agents.py`).
  - **A3-5:** Normalized comma-separated moods with `mood_tags()` across `search.py` and `operations.py`, and protected title-looked-up songs (`looked_up`) as `added_by="user"` on new playlists as well (`backend/search.py`, `backend/operations.py`).
  - **A3-6:** Silenced `httpx2` and `httpcore2` loggers used by `google-genai==3.7.0` (`backend/main.py`).
  - **F2 & F6 (Decisions still open):** Kept the existing architecture and documented both limits in `README.md`; added a `SUPERVISOR_TOOLS` prompt rule to use `ask_user` if a user asks to edit two playlists at once.
- **Checks run:**
  - `.\.venv\Scripts\pytest.exe -v`: **74 passed in 10.04s** (+14 new tests).
  - `.\.venv\Scripts\ruff.exe check .`: **All checks passed!**
  - `.\.venv\Scripts\ruff.exe format --check .`: **35 files already formatted**
  - `.\.venv\Scripts\python.exe scripts/scan_secrets.py`: **No secrets found.**

---

## Next Stage
- **A5:** Re-test live en/es/ta chat (especially Tamil after A3-1 fix) and Groq fallback, and build `data/embeddings.sql`. Also confirm user's final decisions on **F2** (two playlists) and **F6** (Tamil singers).
