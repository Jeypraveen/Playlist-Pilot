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

## Next Stage
- **Wait for user approval** on Stage A3 findings and decisions on **F2** (multi-playlist support vs documented limit) and **F6** (adding `singers` column vs documented limit), then proceed to **Stage A4** fixes with tests.
