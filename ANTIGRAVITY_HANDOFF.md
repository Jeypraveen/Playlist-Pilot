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

## Stage A5 — Live Models, Groq Fallback & Precomputed Embeddings (Completed)

- **Date:** 2026-12-09
- **Approved Decisions Recorded:**
  - **F2 → option (b):** Keep one playlist per message; limit documented in `README.md`; `SUPERVISOR_TOOLS` instructs Mood to ask which playlist to work on first.
  - **F6 → option (b):** Keep current schema (Tamil composer in `artist`); limit documented in `README.md`.
- **Pre-checks:**
  - `.\.venv\Scripts\pytest.exe`: **74 passed in 13.12s**
  - `.\.venv\Scripts\ruff.exe check .`: **All checks passed!**
  - `.\.venv\Scripts\python.exe scripts/scan_secrets.py`: **No secrets found.**
- **Precomputed Embeddings (`e0d11fa`):**
  - Reset local DB and ran `scripts/build_embeddings.py` with batch pacing (`batch_pause=1.0`, `retry_delays=(2.0, 4.0)`): **100/100 songs embedded** with zero `429` errors; committed `data/embeddings.sql` (100 rows).
  - Verified fresh DB seeds all 100 embeddings and server startup logs `embedded 0 song(s)` with no `httpx2` INFO noise.
- **Live Chat (3x each, fresh session per run, zero `ops: Field required` errors across all 10 live runs):**
  - **English** (`"rainy night drive, sad but not too slow"`): **3/3 PASS** (`create`, 3 steps each; `20.23s` [5 songs], `20.20s` [10 songs, 1 Gemini `ServerError` retry], `17.92s` [10 songs, 2 Gemini `JSONDecodeError` -> Groq fallback]).
  - **Spanish** (`"hazme una lista de fiesta en español de 6 canciones"`): **3/3 PASS** (`create`, 3 steps, 6 Spanish songs each; `12.75s`, `7.17s`, `30.96s`).
  - **Tamil (reported separately)** (`"மழை இரவுக்கு அமைதியான தமிழ் பாடல்கள் 5 வேண்டும்"`): **3/3 valid Tamil `create` previews in 3 steps; 2/3 exact 5-song count**:
    - Run 1 (`9.81s`): **PARTIAL FAIL (count mismatch: 10 Tamil songs instead of 5)** — hit 2 Gemini `ServerError`s -> Groq fallback; Editor omitted `set_length`, so `propose_changes` auto-filled to `default_size=10`.
    - Run 2 (`15.30s`): **PASS** (5 Tamil songs, `rename, add_songs, set_length`).
    - Run 3 (`13.48s`): **PASS** (5 Tamil songs, `rename, add_songs, set_length`).
- **Groq Fallback Re-verification:**
  - Temporary `GEMINI_MODEL=gemini-invalid-model-test` env override (`.env` verified intact at `gemini-3.5-flash-lite` / `openai/gpt-oss-120b`): **PASS** (`create`, 3 steps, 5 English songs, `5.60s`).
- **Updated:** `API_VERIFICATION.md` and `ANTIGRAVITY_HANDOFF.md`.

---

## Deep Review & R1–R11 Hardening (Completed)

- **Date:** 2026-12-09
- **Commits (11 individual commits in requested order, each with regression tests):**
  1. `4bc553f` — **R2:** Parse user-stated song count and duration (digits + English, Spanish, Tamil script, and Tanglish number words + `"N minutes"`) in `operations.py:requested_length()` and enforce in `propose_changes` when `set_length` is omitted.
  2. `73e4013` — **R3:** Only mark title-lookup songs `added_by="user"` when the searched title actually appears in the user's message (`query_in_message`) and is not a similarity reference (`similar_songs` / `"like X"`), allowing new vibe playlists to auto-fill without false confirmations.
  3. `097cbbe` — **R1:** Prevent refining a stale draft via `chat()` or `feedback()` after a manual playlist edit (`409 stale_draft`), eliminating silent `base_version` overwrite and data loss.
  4. `02451e6` — **R4:** Enforce language rules on new playlists (`resolve_new_playlist_languages`): Tamil script or clear Tanglish -> Tamil, Spanish -> Spanish, plain English -> English (or `profile.preferred_languages`), mixed languages only when asked/preferred, and unclear/conflicting messages trigger one `ask_user` question instead of guessing.
  5. `cb538b8` — **R5:** Add configurable per-chat deadline (`chat_deadline_seconds=45.0`), skip retries on permanent `4xx` errors (retrying `408`/`429`), demote a failed provider for the remainder of that chat run, set `GeminiProvider` `temperature=0.2`, and set `HttpRetryOptions(attempts=1)` on `GeminiEmbedder`.
  6. `5e70c68` — **R7:** Check that the parent version row still exists in `versions` before advertising `can_undo: True` in `playlist_view()`.
  7. `8fb0b76` — **R8:** Add `MIGRATIONS[2]` (`backend/migration_2.sql`) scoping `pending_questions` to `playlist_id` (`ON DELETE CASCADE`), preserving legacy v1 rows, and clearing pending questions on commands/approve/discard/playlist switches.
  8. `9548bd9` — **R6:** Remove unavailable `- curator {"task": "..."}` worker advertisement from `PROMPTS["solo"]` so the single-agent baseline is clean.
  9. `8e3908f` — **R9:** Restrict `replace_song` same-title version lookups to allowed playlist languages.
  10. `6fdfba6` — **R10:** Short-circuit oversized `Content-Length` headers before reading ASGI body chunks, check chunk size before buffering in `BodyLimitMiddleware`, and validate `SongIn` text fields with `clean_text`.
  11. `59b0c03` — **R11:** Use `SELECT COUNT(*) FROM songs` (`repo.song_count()`) on `/api/health` and compare `substr(period, 1, 10) < date('now')` in `prune_counters()`.
- **Checks run:**
  - `.\.venv\Scripts\pytest.exe -v`: **103 passed in 14.18s** (+29 new tests since A5, +43 since baseline).
  - `.\.venv\Scripts\ruff.exe check .`: **All checks passed!**
  - `.\.venv\Scripts\ruff.exe format --check .`: **35 files already formatted**
  - `.\.venv\Scripts\python.exe scripts/scan_secrets.py`: **No secrets found.**
- **Live Server Re-verification (3x each for English, Spanish, Tamil, and Tanglish):**
  - **Paced suite (`8s` delay, matching `--delay 8`):** **12/12 PASS** in **3 steps each (`2.40s – 4.34s`)**, zero provider errors, zero `JSONDecodeError`s:
    - English: 3/3 `english`-only (`3.18s`, `3.94s`, `3.24s`; 10 songs each).
    - Spanish: 3/3 `spanish`-only (`3.40s`, `3.85s`, `2.40s`; 6 songs each).
    - Tamil: 3/3 `tamil`-only (`3.22s`, `4.34s`, `2.44s`; exact 5 songs each).
    - Tanglish (`"mazhai night drive ku sad songs venum"`): 3/3 `tamil`-only with Tamil replies (`2.93s` [10 songs], `2.84s` [10 songs], `2.83s` [5 songs]).
  - **Unpaced burst suite (`2s` delay, ~46 RPM stress):** **9/12 PASS** (`en` 3/3, `es` 3/3, `ta` 2/3, `tanglish` 1/3; in `es` Run 3 and `ta` Runs 1–2 Editor omitted `set_length` and **R2** enforced the exact 6 and 5 counts live); **3/12** (`ta` Run 3, `tanglish` Runs 1–2) hit simultaneous Gemini + Groq free-tier `429` RPM limits and returned the friendly Tamil `"ai_down"` reply in `1.93s–3.64s`.

---

## Stage A6 — Catalog & Text Verification (Completed — #86 & #98 Held at `verified=0`)

- **Date:** 2026-12-10
- **Part 1 (`d9e5da6`):** Web-verified all 100 existing songs + `"The Nights"` + `"Hukum"` and audited every Spanish/Tamil string in `backend/messages.py`, `backend/operations.py`, and `data/eval_cases.json`; saved full report with sources in `data/VERIFICATION_REPORT.md`.
- **Part 2 (one local commit per batch):**
  1. `c76376f` — **Batch A:** Marked all **79 `MATCH` songs** `verified=1` in `data/seed.sql`.
  2. `3a611ab` — **Batch B:** Applied **16 metadata fixes** (`#23, #62, #72, #75 [434s], #80, #81, #83, #87, #89, #90, #91, #92, #95, #96, #97, #100`) and marked them `verified=1`. Held **`#86 Kadhal Rojave`** at `verified=0` pending user decision after second-source (MusicBrainz) check: S. P. Balasubrahmanyam sings lead vocals while Sujatha Mohan provides backing humming.
  3. `320107f` — **Batch C:** Kept bilingual Spanish songs `#50 Danza Kuduro`, `#53 Tusa`, `#57 Taki Taki` as `spanish` and marked them `verified=1`.
  4. **Batch D:** `#98 The Life of Ram` remains `verified=0`.
  5. `5e162b2` — **Batch E:** Inserted `#101 The Nights` (Avicii, `english`, `176s`, `happy,energetic`, `fast`, `high`, `male`, `verified=1`) and `#102 Hukum` (Anirudh Ravichander, `tamil`, `207s`, `energetic,party`, `fast`, `high`, `male`, `verified=1`), and updated 102-song count assertions in `tests/test_chat.py` and `tests/test_safety.py`.
  6. `5d2f5f1` — **Text fixes:** Updated `es-06` in `data/eval_cases.json` to `"más graves, por favor"`, and added the missing `"உங்கள் பட்டியல்கள் பாதுகாப்பாக உள்ளன;"` ("your playlists are safe") sentence to Tamil `ai_down` in `backend/messages.py`.
  7. `f0e2574` — **Docs:** Documented in `README.md` and `data/TO_VERIFY.md` that `verified=1` covers only title, artist (composer for Tamil film songs), language, approximate duration, and vocals; `bass`, `tempo`, and `mood` are subjective AI-assisted labels.
  8. `dd31b37` — **Embeddings:** Reset local DB and ran `scripts/build_embeddings.py` (paced, zero `429`s): `embedded 12 song(s)`, `wrote embeddings.sql (102 rows)`.
- **Catalog Counts:** **102 songs total** (`41` English, `35` Spanish, `26` Tamil): **`100` `verified=1`**, **`2` `verified=0`** (`#86 Kadhal Rojave`, `#98 The Life of Ram`).
- **Checks run:**
  - `.\.venv\Scripts\pytest.exe -q`: **103 passed in 19.92s**
  - `.\.venv\Scripts\ruff.exe check .`: **All checks passed!**
  - `.\.venv\Scripts\ruff.exe format --check .`: **36 files already formatted**
  - `.\.venv\Scripts\python.exe scripts/scan_secrets.py`: **No secrets found.**

---

## Stage A7 — #86 Decision & Full 50-Case Evaluation (Completed)

- **Date:** 2026-12-10
- **#86 Decision (`7f4eac3`):** Kept `#86 Kadhal Rojave` with `vocals='male'` and set `verified=1`, noting the MusicBrainz second-source confirmation (S. P. Balasubrahmanyam lead, Sujatha Mohan backing humming) in `data/VERIFICATION_REPORT.md`; updated `tests/test_safety.py`, `README.md`, and `data/TO_VERIFY.md` (`101` `verified=1`, `1` `verified=0` `#98`).
- **Pre-eval API Check:** `scripts/verify_api.py` passed 3/3 (`gemini_chat` `1.44s`, `gemini_embeddings` `0.88s`, `groq_chat` `0.93s`). Noted `.env` mtime is still `2026-12-04 09:47:52` so user should double-check rotated keys were saved.
- **Full Evaluation (`python scripts/evaluate.py --mode both --delay 8`, 16m54s, 0 quota errors, clean untuned first pass):**
  - **Multi-Agent (`multi`, production):**
    - Routing: **50/50 (100%)** (`en` 20/20, `es` 18/18, `ta` 12/12) — meets ≥90% target.
    - Overall completion: **50/50 (100%)** (`en` 20/20, `es` 18/18, `ta` 12/12).
    - Multi-task completion: **8/8 (100%)** (`en` 3/3, `es` 3/3, `ta` 2/2) — meets ≥80% target.
    - Correct refusals: **4/4 (100%)**; fake songs added: **0**; unapproved changes: **0**; AI errors: **0**.
    - Latency: median **1.82s**, p95 **4.03s**, avg **2.07s** (avg `2.24` steps; Gemini `111`, Groq `1`).
  - **Single-Agent (`single`, baseline):**
    - Routing: **48/50 (96%)** (`en` 19/20, `es` 18/18, `ta` 11/12).
    - Overall completion: **46/50 (92%)** (`en` 18/20, `es` 18/18, `ta` 10/12).
    - Multi-task completion: **6/8 (75%)** (`en` 2/3, `es` 3/3, `ta` 1/2).
    - Correct refusals: **4/4 (100%)**; fake songs added: **0**; unapproved changes: **0**; AI errors: **0**.
    - Latency: median **1.69s**, p95 **4.25s**, avg **2.05s** (avg `1.40` steps; Gemini `68`, Groq `2`).
    - 4 failures in `single`: `en-14`, `en-20`, `ta-09`, `ta-10`.
  - **Cleanliness:** Zero prompt/code edits were needed after the evaluation, so the 50-case set remains a clean, untuned test. Full report saved in `data/EVALUATION_RESULTS.md`.

- **Stage A7b — Claude-Authored Held-Out & Stretch Evaluation (`e7ddf36`, `b9c865c`) *(now development cases)*:**
  - Added `--cases` CLI option + `reply`/`operations`/`draft_songs` recording to `scripts/evaluate.py` (`e7ddf36`); saved 12 verbatim messages written by a separate AI (Claude, NOT by the user) to `data/heldout_cases.json` (`b9c865c`, no edits, no prompt/code tuning at run time). Because these 12 cases informed the Stage A7c fixes, they are **development cases from now on** (all original results kept unchanged).
  - **8 Core Supported-Language Cases (`ho-en`, `ho-es`, `ho-ta`):**
    - `multi`: **7/8 (88%)** routing & completion (`en` 2/2, `es` 2/2, `ta` 3/4), **3/3 (100%)** multi-task, **1/1** refusal, **0** fake songs, **0** unapproved changes, **0** AI errors, median `4.76s` / p95 `10.90s`.
    - `single`: **7/8 (88%)** routing & completion, **3/3 (100%)** multi-task, **1/1** refusal, **0** fake songs, **0** unapproved changes, **0** AI errors, median `3.26s` / p95 `8.17s`.
    - Only core failure (both modes): `ho-ta-04` (`"paatu ellam pidikala maathu"`, expected `question`) — `multi` swapped all 8 Tamil songs with confirmation warning (`type: edit`), `single` hit duplicate-search guard (`type: nothing`).
  - **4 Unsupported-Language Stretch Cases (`ho-xx-01..04`, reported separately):**
    - `multi`: **2/4** (`ho-xx-01` Hinglish PASS in English; `ho-xx-03` French PASS with 0 fake songs, Spanish reply; `ho-xx-02` Hindi script refused; `ho-xx-04` Telugu asked clarifying language question per R4).
    - `single`: **3/4** (`ho-xx-01` PASS; `ho-xx-03` PASS; `ho-xx-04` PASS as Tamil via `konchem`~`konjam`; `ho-xx-02` Hindi script refused).
    - Model calls (all 12): `multi` = 30 Gemini / 0 Groq; `single` = 19 Gemini / 0 Groq. Saved to `data/EVALUATION_HELDOUT.md`. No fixes applied yet.

- **Stage A7c — Two Targeted Fixes, Fresh Held-Out Set 2 & 50-Case Regression Check:**
  - `52b9efa` — **Fix 1:** Clarified in `SHARED_RULES`, `SUPERVISOR_TOOLS`, and `PROMPTS["solo"]` (`backend/agents.py`) that `refuse` is ONLY for non-music tasks/lyrics and never for unsupported-language music requests; added regression test in `tests/test_chat.py`.
  - `63c8112` — **Fix 2:** Tightened `detect_language()` in `backend/messages.py` (clear Spanish/Tamil signals only, French/German/Devanagari markers return `"en"`, removed bare `[áéíóú]` trigger) and gated `reply_lang` in `backend/services.py` on `detect_language` so unsupported languages always reply in English; added regression test in `tests/test_safety.py`.
  - `879dfc8` — Updated `data/EVALUATION_HELDOUT.md` and `ANTIGRAVITY_HANDOFF.md` to clarify the 12 cases were written by a separate AI (Claude) and are now development cases.
  - `78ed720` — Added 6 fresh verbatim cases in `data/heldout2_cases.json`; ran both modes (`--delay 8`) with zero tuning and saved results to `data/EVALUATION_HELDOUT2.md`:
    - `ho2-01..03` (Hindi, French, German): **0 refusals**, **all 3 replied in English** (0 Spanish replies); all 3 asked one clarifying language question (`type: question`) per R4 (`strict route` marked fail vs `create`).
    - `ho2-05` (Spanish create) & `ho2-06` (refusal): **PASS** in both modes.
    - `ho2-04` (`add Blinding Lights and Hukum` on Spanish playlist): **PASS** in `single` (`+2 -0`), **FAIL** in `multi` (`type: nothing`, Editor emitted `add_songs` + two `remove_songs`).
    - Model calls: `multi` = 16 Gemini / 0 Groq (`3.46s` med / `7.95s` p95); `single` = 11 Gemini / 0 Groq (`5.06s` med / `7.14s` p95).
  - **50-case `multi`-only regression re-run (`--mode multi --delay 8`):** **50/50 (100%)** routing, **50/50 (100%)** completion, **8/8 (100%)** multi-task, **0** fake songs, **0** unapproved changes, **0** AI errors, **0 cases changed** (`113` Gemini calls, `3.67s` med / `8.41s` p95).
  - **Checks run:** `pytest -q`: **105 passed in 27.53s**; `ruff check .`: **All checks passed!**; `ruff format --check .`: **39 files already formatted**; `scan_secrets.py`: **No secrets found.**

---

## Stage A8 — Final Polish, CI, Secret Hygiene, Handoff & Push (Completed)

- **Date:** 2026-12-10
- **Commits:**
  1. `5d5e196` — Rejected self-cancelling `add_songs` + `remove_songs` on the same `song_id` in `backend/operations.py:apply_operations()` with a retry hint and regression test (`tests/test_chat.py`); re-ran `ho2-04` (`multi`) alone (still failed due to Curator passing `languages=['spanish']` on title lookups — documented honestly in `data/EVALUATION_HELDOUT2.md`, `ho2-04` now a development case).
  2. `e1b4a11` — Rewrote `README.md` concisely with architecture diagram, local setup, honest results across all three eval sets (with model calls, latency, and multi-vs-single trade-offs), and full limitations list.
  3. `f92f850` — Added mock-only GitHub Actions CI workflow (`.github/workflows/ci.yml`) running `ruff check`, `ruff format --check`, `scripts/scan_secrets.py`, and `pytest -q` on push/PR with real API keys explicitly unset.
  4. Created `HANDOFF_FOR_CLAUDE.md` for Phase B (Claude Opus deep review, UI, browser tests, deployment, case study, demo script).
- **Secret Hygiene & Final Checks:**
  - `git ls-files .env`: empty (untracked & ignored).
  - Whole Git history secret scan (`git log --all -p`): **0 hits**.
  - `pytest -q`, `ruff check .`, `ruff format --check .`, `scripts/scan_secrets.py`: all passed.
- **GitHub Remote:** Added `origin` (`https://github.com/Jeypraveen/Playlist-Pilot.git`) and pushed `main`.

---

## Phase A Complete — Handed Off to Claude Opus
See `HANDOFF_FOR_CLAUDE.md` for all Phase B tasks.

---

## Stage R — Redesign on Branch `redesign`

### Phase 0 — Branch, Baseline & `RESOLVER_MODE` Switch (Completed)
- **Date:** 2026-12-10
- **Branch:** `redesign` (branched from `main` at `fee2927`; `main` untouched).
- **Recorded Baseline (from `main` / `data/EVALUATION_RESULTS.md`):**
  - Automated tests: `106 passed` (`107 passed` after adding Phase 0 `RESOLVER_MODE` test).
  - 50-case development evaluation (`multi`): **50/50 (100%)** routing & completion, **8/8 (100%)** multi-task, **4/4** refusals, **0** fake songs, **0** unapproved changes, **0** AI errors, median `1.82s` / p95 `4.03s` / avg `2.07s` (`111` Gemini, `1` Groq). (`single`: `48/50` routing, `46/50` completion, `6/8` multi-task.)
- **Changes:** Added `RESOLVER_MODE = catalog_only | hybrid` (default `catalog_only`) to `backend/config.py`, `.env.example`, `/api/config` (`backend/api.py`), and `tests/test_safety.py`.
- **Checks:** `pytest -q`, `ruff check .`, `ruff format --check .`, `scripts/scan_secrets.py` all green (`107 passed`).

### Phase 1 — Dead Code Audit & Cleanup (Completed)
- **Date:** 2026-12-10
- **Report:** Wrote full AST + Ruff `F401/F841/ARG/PIE/ERA` audit with evidence to `data/CLEANUP_REPORT.md`.
- **Removed (clearly dead, 0 behavior change, 5 lines removed, 0 files deleted):**
  - `backend/config.py`: unused `LANGUAGES` tuple (1 line).
  - `backend/services.py`: unused `draft` parameter on private `_finish_chat()` helper.
  - `backend/agents.py`: unread `Run.reply_language` field and write in `step()` (3 lines).
- **Kept & listed:** `scripts/package.py` (standalone CLI helper), prompt `"reply_language"` text (preserves exact LLM behavior & test assertion), dispatch handler args, decorator-bound routes/validators.
- **Checks:** `pytest -q` (`107 passed`, unchanged), `ruff check .`, `ruff format --check .`, `scripts/scan_secrets.py` all green.

### Phase 2 — Schema v3, Singers/Composer/Film/Year/Era, Language Registry & Search Fixes (Completed)
- **Date:** 2026-12-10
- **Changes:**
  - Added `MIGRATIONS[3]` (`backend/migration_3.sql`, `SCHEMA_VERSION = 3` in `backend/db.py`): rebuilt `songs` preserving all rows/FKs/embeddings, added nullable `singers`, `composer`, `film`, `year`, `era` (`old` <1990, `mid` 1990–2009, `new` >=2010), `title_latin`, `artist_latin`, `source` (default `'seed'`), `estimated` (default `0`), and removed the 3-language SQLite `CHECK` lock.
  - Added single catalog language registry + stdlib Unicode non-Latin-to-Latin transliteration (`backend/languages.py`) for `english, spanish, tamil, malayalam, hindi, arabic, german` (en/es/ta/Tanglish/native aliases), keeping chat replies in `en/es/ta` (else English).
  - Enriched all 102 rows in `data/seed.sql` strictly from cited `VERIFICATION_REPORT.md` + Wikipedia facts (`singers`, `year`, and `era` for all 102; `composer` and `film` for all Tamil film songs + cited rows; remaining `composer`/`film` left `NULL` and documented in `data/TO_VERIFY.md`).
  - Converted `data/embeddings.sql` + `scripts/build_embeddings.py` to compact base64 binary `float32` (`unb64(...)`, bit-identical vectors, 0 API calls needed since embedded text did not change).
  - Updated search (`backend/search.py`, `backend/repository.py`, `backend/operations.py`) and API responses/models (`backend/models.py`, `backend/services.py`) to match and expose `singers`, `composer`, `film`, `year`, `era`, `title_latin`, `artist_latin`, `source`, `estimated`.
  - Deterministically fixed cross-language explicit title/artist lookups (`ho2-04` / `en-14`) in `backend/agents.py:search_catalog()` for both `curator` and `solo`, and removed all hardcoded `102 / 101 / 41 / 35 / 26` song counts from code and tests.
- **Checks:** `pytest -q` (`110 passed`), `ruff check .`, `ruff format --check .`, `scripts/scan_secrets.py` all green.

### Phase 3 — Hybrid Mode (`LLM proposes -> DB/MusicBrainz resolves`), `song_index` & `grow_catalog.py` (Completed)
- **Date:** 2026-12-10
- **Changes:**
  - Added `MIGRATIONS[4]` (`backend/migration_4.sql`, `SCHEMA_VERSION = 4` in `backend/db.py`): `song_index` table (synced automatically with `title`, `title_latin`, `artist`, `artist_latin`, `singers`, `composer`) and `musicbrainz_cache` table.
  - Added `backend/resolver.py`: rate-limited (`<= 1 req/s`), SQLite-cached `MusicBrainzClient` (proper `User-Agent`, timeout, Tamil/Indian composer-vs-singer Lucene query, strict title+artist+duration+language matching, karaoke/live rejection) and `CandidateResolver` (Step 1 local DB/`song_index` -> Step 2 MusicBrainz with `musicbrainz_max_lookups=8` cap & 45s deadline + `source='musicbrainz'`, `estimated=1` insertion -> Step 3 closest same-language catalog substitution or user-named drop without fake substitution -> Step 4 user-facing substitution/drop notes in reply).
  - Wired `propose_candidates` into `backend/agents.py` (enabled only when `RESOLVER_MODE=hybrid`; `catalog_only` stays default and unchanged), `backend/services.py` (refreshing `self._songs` after MB inserts and exposing additive `resolution` stats), `backend/main.py`, `backend/api.py`, and `scripts/evaluate.py` (`--resolver-mode`). MusicBrainz network calls are disabled when `use_real_ai=False` (tests/CI use mocks only).
  - Created offline resumable `scripts/grow_catalog.py` (writes `data/growth_candidates/<lang>.jsonl`, `data/GROWTH_REPORT.md`, `data/GROW_CANDIDATES.md`; never writes to `data/seed.sql`; not run during Stage R).
  - Added mock-only Phase 3 unit tests in `tests/test_hybrid.py` (`114 passed`).
- **Checks:** `pytest -q`, `ruff check .`, `ruff format --check .`, `scripts/scan_secrets.py` all green.

### Phase 4 & Phase 5 — Evaluation Gates, Docs & Merge to `main` (Completed)
- **Date:** 2026-12-10
- **Phase 4 Gates (`data/EVALUATION_REDESIGN.md`):**
  - 10-message live `hybrid` check: **0** fake songs, **0** unapproved changes (`h-02` verified 6 new English songs live on MB; `h-10` verified 2 new Tamil songs live on MB; `h-05` `add Hukum` on Spanish playlist passed; `h-07`/`h-08` singer searches matched Tamil songs; Tamil direct resolve `4/10 = 40%` before MB 503 degradation).
  - 50-case `multi` (`--delay 8`) `catalog_only`: **50/50 (100%)** routing, **48/50 (96%)** completion, **8/8 (100%)** multi-task, **0** fake/unapproved/AI errors (`114` Gemini, `3` Groq; `3.92s` med / `14.76s` p95).
  - 50-case `multi` (`--delay 8`) `hybrid`: **41/50 (82%)** routing, **40/50 (80%)** completion, **12/12 (100%)** Tamil, **8/8 (100%)** multi-task, **0** fake/unapproved, `7` upstream AI errors (`101` Gemini, `18` Groq; `4.02s` med / `25.30s` p95; Tamil direct resolve `8/21 = 38%`).
  - Decision: kept **`RESOLVER_MODE=catalog_only`** as default honestly because `hybrid` had lower completion and higher latency under upstream Gemini/Groq/MB 503s.
- **Phase 5 Docs & Merge:** Updated `README.md` (removed F6 limitation, added hybrid mode, honest Stage R results, Render row-loss limit), `HANDOFF_FOR_CLAUDE.md` (including `dir="auto"` UI requirement), and `data/EVALUATION_REDESIGN.md`. All checks (`pytest` 114 passed, `ruff`, `scan_secrets`, full git-history secret scan 0 hits) passed -> merged `redesign` into `main` and pushed.
