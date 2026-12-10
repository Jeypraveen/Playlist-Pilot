# Handoff for Claude Opus — Playlist Pilot (Phase B)

- **Repository:** `https://github.com/Jeypraveen/Playlist-Pilot.git` (private)
- **Branch:** `main`
- **Bot Name:** **Mood**
- **Phase A Owner:** Antigravity (Backend, verification, hardening, evaluations, CI, docs — **COMPLETE**)
- **Phase B Owner:** Claude Opus (Deep review, neat simple UI, browser tests, deployment, README polish, case study, demo script)

---

## 1. The Project Story
*(Background from `PROJECT_STORY.txt` — never edit `PROJECT_STORY.txt`.)*

The user built **Playlist Pilot** (**Mood**) as a portfolio project demonstrating multilingual intent handling (English, Spanish, Tamil, and romanised Tanglish), multi-turn stateful playlist editing, agent orchestration, and safe preview/approval workflows. Rather than generating a one-shot list, Mood lets users iteratively refine the same playlist (`"more bass"`, `"remove slow songs"`, `"make it 40 minutes"`, `"add Hukum"`) while seeing a diff preview before anything is saved and protecting user-chosen songs from silent deletion.

**Hard Constraints:**
- **SQLite only.** No CSV. No Spotify, YouTube, or other streaming platform APIs/branding.
- Never commit `.env` or print API keys.
- Never invent evaluation results, songs, or verification status.

---

## 2. Tech Stack & End-to-End Flow
- **Backend:** Python 3.13, FastAPI (`backend/api.py`, `backend/main.py`), Pydantic (`backend/models.py`), SQLite (`backend/db.py`, `backend/repository.py`, `backend/migration_2.sql`).
- **Orchestration:** LangGraph (`backend/agents.py`) — `Supervisor -> Curator -> Editor` sharing a 6-step LLM budget, plus a `single` (`solo`) baseline.
- **Search & Operations:** `backend/search.py` (SQL filters + RapidFuzz typo-tolerant title/artist search + NumPy cosine similarity over precomputed `data/embeddings.sql`) and `backend/operations.py` (typed Pydantic ops, protected-song rules, language guard, count/duration extraction, diff calculation).
- **LLM Layer:** `backend/llm.py` — Google Gemini (`gemini-3.5-flash-lite`, `temperature=0.2`; `gemini-embedding-2` embeddings with `HttpRetryOptions(attempts=1)`) -> retry (skipping permanent 4xx except 408/429) -> automatic Groq fallback (`openai/gpt-oss-120b`), bounded by a configurable 45s per-chat deadline (`CHAT_DEADLINE_SECONDS`).
- **Frontend:** Static HTML/CSS/JS in `frontend/` (`index.html`, `config.js`, `app.js`, `style.css`). API URL was moved into `frontend/config.js` (`DEPLOYED_API_URL: ""` until Render exists).
- **Flow:** Browser sends message + anonymous session token -> FastAPI checks body limit, CORS, per-IP and global daily caps -> `PlaylistService.chat()` checks short commands / draft state -> LangGraph runs up to 6 steps to produce a read-only in-memory proposal -> saved as `draft` with diff -> user explicitly approves (or discards/undoes) -> versioned SQLite commit.

---

## 3. What the Initial Claude Build Completed
- Complete backend architecture (`backend/`), initial 100-song `data/seed.sql` (`verified=0`), 50-case `data/eval_cases.json`, `scripts/evaluate.py`, `scripts/seed_db.py`, `scripts/build_embeddings.py`, `scripts/reset_db.py`, `scripts/scan_secrets.py`, `render.yaml`, minimal `frontend/`, and 60 initial mock-based pytest tests.
- Recorded initial technical findings `F1–F8` in `HANDOFF.md`.

---

## 4. Findings `F1–F8`, Deep Review `R1–R11` & Post-Eval Fixes — Status

### Original Findings (`F1–F8`)
- **F1 (Confirm phrases):** **FIXED** (`a00b740`) — en/es/ta confirm phrases (`save`, `yes`, `guardar`, `சேமி`, etc.) approve matching non-destructive drafts model-free when no pending question is active.
- **F2 (Two playlists in one message):** **DECIDED (Option b)** — Keep one playlist per message; documented in `README.md`; `SUPERVISOR_TOOLS` instructs Mood to ask which playlist first.
- **F3 (Cross-playlist draft overwrite):** **FIXED** (`a00b740`) — Pending drafts are protected across `chat()`, `_command()`, and `feedback()` (`409 pending_draft_exists`).
- **F4 (Hardcoded frontend API URL):** **FIXED** (`a00b740`) — Extracted to `frontend/config.js` (`DEPLOYED_API_URL: ""`).
- **F5 (Missing story songs "The Nights" & "Hukum"):** **FIXED** (`5e162b2`) — Verified with sources and added as `#101 The Nights` (Avicii) and `#102 Hukum` (Anirudh Ravichander), `verified=1`.
- **F6 (Tamil composer vs singer in `artist`):** **REVERSED & FIXED in Stage R Phase 2 (`d48ec7c`)** — Added dedicated `singers`, `composer`, `film`, `year`, `era`, `title_latin`, `artist_latin`, `source`, `estimated` columns (`MIGRATIONS[3]`); playback singer and film search/blocking now work across all Tamil film songs while keeping `artist` as display string.
- **F7 (Unverified catalog):** **MOSTLY DONE** — **101 of 102 songs** verified via web sources (`Wikipedia`/`MusicBrainz`) and marked `verified=1`; `#98 The Life of Ram` remains `verified=0` (Tamil *96* original duration not yet confirmed).
- **F8 (Formatting):** **FIXED** (`1b1cfe1`) — `ruff format .` applied and enforced in CI.

### Audit Findings (`A3-1..A3-6`) & Deep Review (`R1–R11`) — All Fixed
- `a00b740`: Flattened tool-call args normalization (`A3-1`), batch-paced `sync_embeddings` (`A3-2`), cross-playlist command guard (`A3-3`), editor->curator one-time handoff (`A3-4`), `mood_tags()` normalization (`A3-5`), `httpx2` logger silencing (`A3-6`).
- `4bc553f` (**R2**): Enforce explicit song count / duration (digits + en/es/ta/Tanglish words + minutes) when `set_length` omitted.
- `73e4013` (**R3**): Only mark title lookups `added_by="user"` when user typed the title and not a similarity reference.
- `097cbbe` (**R1**): Block refining stale draft via `chat()` / `feedback()` (`409 stale_draft`).
- `02451e6` (**R4**): Strict language rules (Tamil/Tanglish -> Tamil, Spanish -> Spanish, plain English -> English/preferred; unclear -> `ask_user`).
- `cb538b8` (**R5**): 45s per-chat deadline, no retry on permanent 4xx (except 408/429), per-chat provider demotion, Gemini `temperature=0.2`, `HttpRetryOptions(attempts=1)`.
- `5e70c68` (**R7**): Verify parent version exists before advertising `can_undo: True`.
- `8fb0b76` (**R8**): `MIGRATIONS[2]` (`backend/migration_2.sql`) scoping `pending_questions` to `playlist_id` (`ON DELETE CASCADE`).
- `9548bd9` (**R6**): Removed unavailable `curator` line from `PROMPTS["solo"]`.
- `8e3908f` (**R9**): Restricted `replace_song` same-title lookups to allowed playlist languages.
- `6fdfba6` (**R10**): Upfront `Content-Length` + pre-concat chunk check in `BodyLimitMiddleware`; `clean_text` on `SongIn`.
- `59b0c03` (**R11**): `SELECT COUNT(*)` (`repo.song_count()`) on `/api/health`; `substr(period, 1, 10) < date('now')` in `prune_counters()`.

### Stage A7c & A8 Fixes
- `52b9efa`: Forbid `supervisor`/`solo` from calling `refuse` on unsupported-language music requests (e.g., Hindi Devanagari).
- `63c8112`: Tighten `detect_language()` (French/German/Devanagari -> `"en"`, remove bare `[áéíóú]`) and gate `reply_lang` in `services.py` so unsupported languages always reply in English.
- `5d5e196`: Reject self-cancelling `propose_changes` calls (same `song_id` added and removed in one call) with a retry hint.

### Stage R Redesign (Completed & Merged)
- **Phase 0 (`1060b94`):** Added `RESOLVER_MODE=catalog_only|hybrid` (default `catalog_only`) and baseline record.
- **Phase 1 (`ba39e13`):** Dead-code audit (`data/CLEANUP_REPORT.md`); removed 5 clearly dead lines across 3 files, 0 behavior change.
- **Phase 2 (`d48ec7c`):** `MIGRATIONS[3]` (`singers`, `composer`, `film`, `year`, `era`, `title_latin`, `artist_latin`, `source`, `estimated`, 7 catalog languages), single language registry + stdlib transliteration (`backend/languages.py`), enriched all 102 seed rows, compact base64 `float32` `embeddings.sql`, deterministic fix for cross-language explicit title lookups (`ho2-04`/`en-14`), dynamic counts in all tests.
- **Phase 3 (`d91aec4`):** `MIGRATIONS[4]` (`song_index` + `musicbrainz_cache`), rate-limited MusicBrainz client & `CandidateResolver` (`backend/resolver.py`), `propose_candidates` hybrid flow (mocked in tests/CI), offline resumable `scripts/grow_catalog.py`.
- **Phase 4 (`data/EVALUATION_REDESIGN.md`):** 10-msg live hybrid check + 50-case `catalog_only` (`48/50`, `0` fake/unapproved) & `hybrid` (`40/50`, `12/12` Tamil, `0` fake/unapproved); kept `RESOLVER_MODE=catalog_only` as default honestly.

---

## 5. What Antigravity Completed (Phase A Summary)
- **Catalog (`data/seed.sql`, `data/embeddings.sql`, `data/VERIFICATION_REPORT.md`, `data/TO_VERIFY.md`):** Verified 100 existing songs + added `#101 The Nights` & `#102 Hukum` (102 songs: `41` en, `35` es, `26` ta; `101` `verified=1`, `1` `verified=0` `#98`); rebuilt `data/embeddings.sql` (102 rows, zero 429s).
- **Text fixes (`5d2f5f1`):** Updated `es-06` to `"más graves, por favor"` and added `"உங்கள் பட்டியல்கள் பாதுகாப்பாக உள்ளன;"` to Tamil `ai_down`.
- **Evaluations:** Ran full 50-case dev set (`data/EVALUATION_RESULTS.md`), 12-case Claude-authored dev set (`data/EVALUATION_HELDOUT.md`), 6-case fresh held-out set (`data/EVALUATION_HELDOUT2.md`), and 50-case `multi` regression re-run (`50/50`, `0` changed).
- **CI & Docs:** Added mock-only GitHub Actions workflow (`.github/workflows/ci.yml`), rewrote `README.md`, verified `.env` untracked and 0 secrets across the entire Git history.

---

## 6. Real Test & Evaluation Results
- **Automated Tests:** `pytest -q` -> **114 passed** (mock LLM & mock MusicBrainz, no network calls).
- **Lint / Format / Secrets:** `ruff check .` passed, `ruff format --check .` passed, `scripts/scan_secrets.py` clean, full `git log --all -p` secret scan clean (0 hits).
- **Live API Verification (`API_VERIFICATION.md`):** `gemini_chat` (`1.44s`), `gemini_embeddings` (`0.88s`), `groq_chat` (`0.93s`) PASS; paced 3x en/es/ta/Tanglish live server suite `12/12 PASS`; forced Groq fallback PASS.
- **Evaluations (`gemini-3.5-flash-lite` + `openai/gpt-oss-120b` + `gemini-embedding-2:768`, `--delay 8`):**
  - **50-message dev set (`data/eval_cases.json`):** `multi` **50/50 (100%)** routing/completion, **8/8 (100%)** multi-task (`111` Gemini, `1` Groq; `1.82s` med / `4.03s` p95); `single` **48/50 (96%)** routing, **46/50 (92%)** completion, **6/8 (75%)** multi-task (`68` Gemini, `2` Groq; `1.69s` med / `4.25s` p95). Post-fix `multi` regression check: **50/50 (100%)**, `0` cases changed.
  - **12-message Claude-authored dev set (`data/heldout_cases.json`, 8 core + 4 stretch):** `multi` 7/8 core, 2/4 stretch (`30` Gemini; `4.16s` med / `10.90s` p95); `single` 7/8 core, 3/4 stretch (`19` Gemini; `3.26s` med / `8.56s` p95).
  - **6-message fresh held-out set (`data/heldout2_cases.json`, `ho2-04` later moved to dev):** `multi` 2/6 strict (2/3 supported; 3/3 unsupported asked English clarifying question with 0 refusals and 0 Spanish replies; `16` Gemini; `3.46s` med / `7.95s` p95); `single` 3/6 strict (3/3 supported; 3/3 unsupported asked English clarifying question; `11` Gemini; `5.06s` med / `7.14s` p95).
  - **Safety across all sets:** **0** fake songs added, **0** unapproved changes, **0** AI errors.

---

## 7. Everything NOT TESTED Yet
- **Browser UI & visual layout:** Neither desktop nor mobile widths have been browser-tested.
- **Render deployment:** `render.yaml` has not been deployed; cold-start wake-up behavior (~1 min) and free-tier SQLite wipe/reseed on sleep have not been tested live.
- **GitHub Pages deployment:** Pages workflow is not written yet; `frontend/config.js` `DEPLOYED_API_URL` is still `""`.
- **Native-speaker review:** All 34 AI-written Spanish/Tamil reply templates in `backend/messages.py` and the Spanish/Tamil eval prompts have not been reviewed by native speakers.
- **Live Admin API mutations:** Tested with mocks in `pytest`, not against a deployed server with `ADMIN_API_KEY`.
- **Multi-user / concurrent load & proxy headers (`TRUSTED_PROXY_HOPS`):** Not load-tested behind Render's reverse proxy.

---

## 8. Known Issues, Decisions & Limitations
1. **Resolved in Stage R Phase 2 (`d48ec7c`):** Cross-language explicit title lookup (`ho2-04` / `en-14`) is now deterministically fixed in Python for both `curator` and `solo`, and verified live (`h-05` `"add Hukum"` on a Spanish playlist).
2. **Groq `BadRequestError` on large `hybrid` JSON prompts:** During Gemini `503` bursts in `hybrid` mode, Groq fallback (`openai/gpt-oss-120b` with `response_format={"type": "json_object"}`) occasionally returns `400 BadRequestError` on large 15–20 candidate prompts. Worth investigating in Phase B if switching default to `hybrid`.
3. **`#98 The Life of Ram`:** Remains `verified=0` until the original Tamil *96* track duration is confirmed.
4. **API Key Rotation Reminder:** Local `.env` still has a `2026-12-04` timestamp (the user had pasted keys in chat during initial setup). Remind the user to generate fresh Gemini & Groq keys before setting them in Render.
5. **Render Restart Behavior for Hybrid Rows:** Newly verified `source='musicbrainz'` rows inserted at runtime are lost on Render free-tier sleep/restart (only `data/seed.sql` + `data/embeddings.sql` reseed on boot).
6. **Decisions locked in:** `F2(b)` (one playlist per message), `RESOLVER_MODE=catalog_only` as default, `verified=1` scope (factual fields only; `bass`/`tempo`/`mood` are subjective labels).

---

## 9. How to Run Locally
```bash
python -m venv .venv
. .venv/bin/activate                  # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                  # add GEMINI_API_KEY and GROQ_API_KEY
python scripts/seed_db.py
uvicorn backend.main:app --port 8000
python -m http.server 5500 -d frontend
```
Checks: `pytest -q`, `ruff check .`, `ruff format --check .`, `python scripts/scan_secrets.py`.

---

## 10. Pending Work — Claude Opus Tasks (Phase B)
1. **Deep Code Review:** Audit backend edge cases (including `ho2-04` Curator language filtering on explicit `title` lookups, `TRUSTED_PROXY_HOPS` handling, and error paths). *Done when:* any real bugs found are fixed with regression tests and CI is green.
2. **Neat, Simple Frontend UI (`frontend/`):** Build a clean, accessible UI supporting: chat thread, saved playlists list/switching, clear preview diff (added/removed/renamed/confirmation banner), approve/discard buttons, undo button, version/chat history, loading & Render cold-start wake-up states, **`dir="auto"` on all user/song text** (supporting RTL Arabic alongside Tamil/Hindi/Malayalam/Latin scripts), displaying optional `singers`/`composer`/`film`/`year` metadata cleanly, and **strict text escaping** (never `innerHTML` with untrusted/model text). *Done when:* all flows work cleanly with zero console errors and XSS-safe rendering.
3. **Browser Testing (Desktop & Phone Width):** Test create, multi-turn refine, preview diff, approve, discard, destructive confirmation, undo, manual edits, and error states at both desktop (e.g., 1280px) and phone (e.g., 375px) viewports. *Done when:* all flows pass with no layout overflow or broken interactions.
4. **Deployment (Render + GitHub Pages):** Deploy backend via `render.yaml` Blueprint (with fresh rotated keys, `ALLOWED_ORIGINS`, `TRUSTED_PROXY_HOPS`), set `DEPLOYED_API_URL` in `frontend/config.js`, add GitHub Pages deployment workflow for `frontend/`, and verify end-to-end live chat in production. *Done when:* live public frontend talks cleanly to live Render backend.
5. **README Polish, Case Study & Demo Script:** Polish `README.md` with live links/screenshots, write a concise portfolio case study (architecture, safety guarantees, honest multi-vs-single eval trade-offs), and write a 2–3 minute interview demo script. *Done when:* all docs are accurate, honest, and secret-free.
