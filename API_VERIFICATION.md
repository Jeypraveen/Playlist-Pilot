# API Verification Results

**Date:** 2026-12-04  
**Scope:** Real API connectivity and live server smoke tests against `backend/llm.py` and `backend/main.py` before any Stage A4 code fixes. No API keys are stored or printed here.

---

## 1. Environment & Git Safety
- `.env` is listed in `.gitignore` (`git check-ignore -v .env` -> `.gitignore:1:.env`).
- `.env` is **not** tracked by Git (`git ls-files .env` returned empty).
- `python scripts/scan_secrets.py` passed (`No secrets found.`).

---

## 2. Direct Provider Smoke Test (`scripts/verify_api.py`)

| Check | Model | Result | Time | Notes |
|---|---|---|---|---|
| `gemini_chat` | `gemini-3.5-flash-lite` | **PASS** | `2.40s` | Valid JSON response via `GeminiProvider.complete` |
| `gemini_embeddings` | `gemini-embedding-2` | **PASS** | `0.70s` | Returned 1 vector of 768 dimensions via `GeminiEmbedder.embed` |
| `groq_chat` | `openai/gpt-oss-120b` | **PASS** | `1.06s` | Valid JSON response via `GroqProvider.complete` |

---

## 3. Live Server Chat Tests (`uvicorn backend.main:app`)

| Test | Language | Outcome | Steps | Time | Details |
|---|---|---|---|---|---|
| Health & Config | — | **PASS** | — | — | `/api/health` -> `{"status":"ok","songs":100}`; `/api/config` -> `ai_available: true` |
| English chat (`"rainy night drive, sad but not too slow"`) | `en` | **PASS** | 4 | `11.56s` | `type: create`, 10 English songs (`ops: rename, add_songs, adjust_sound`). Note: hit 1 transient Gemini `503` (recovered on retry) and Editor step 3 failed `ops: Field required` before recovering on step 4. |
| Spanish chat (`"hazme una lista de fiesta en español de 6 canciones"`) | `es` | **PASS** | 4 | `10.16s` | `type: create`, 6 Spanish songs (`ops: rename, add_songs, set_length`). Note: Editor step 3 failed `ops: Field required` before recovering on step 4. |
| Tamil chat (`"மழை இரவுக்கு அமைதியான தமிழ் பாடல்கள் 5 வேண்டும்"`) | `ta` | **FAIL** | 4 | `7.62s` | `type: nothing`, 0 songs. Curator found 10 Tamil songs, but Editor step 3 failed `ops: Field required`, repeated the exact invalid call on step 4 (`skipped: identical to an earlier call`), and terminated with `nothing`. |
| Groq fallback (`GEMINI_MODEL=gemini-invalid-model-test` env override; `.env` untouched) | `en` | **PASS** | 3 | `5.10s` | Gemini returned `404 Not Found` (`ClientError`) on both attempts; `FallbackLLM` fell back to `groq` (`openai/gpt-oss-120b`), returning `type: create` with 10 songs in 3 steps. |
| Startup embedding sync (`warm_embeddings`) | — | **PARTIAL FAIL** | — | — | On cold DB (100 unembedded songs), batch 1 (50 songs) returned `200 OK`, batch 2 (50 songs) hit `429 Too Many Requests` (`ClientError`) ~0.5s later; remaining 50 embedded on next startup. |

---

## 4. Stage A5 Re-Verification (After A4 Fixes & `data/embeddings.sql`, 2026-12-09)

### 4.1 Precomputed Embeddings (`data/embeddings.sql`)
- Reset local DB (`scripts/reset_db.py --yes`), ran `python scripts/build_embeddings.py` with batch pacing (`batch_pause=1.0`, `retry_delays=(2.0, 4.0)`):
  - **PASS** — `embedded 100 song(s)` with zero `429` errors; `wrote embeddings.sql (100 rows)`.
- Re-tested fresh DB seed (`scripts/reset_db.py --yes`): `100/100` rows seeded with embeddings; live server startup logged `embedded 0 song(s)` (zero startup embedding API calls) and zero `httpx2` INFO noise.

### 4.2 English & Spanish Live Chat (3 Runs Each, Fresh Session Per Run)

| Language | Run | Outcome | Steps | Time | Songs / Languages | Notes |
|---|---|---|---|---|---|---|
| English (`"rainy night drive, sad but not too slow"`) | 1 | **PASS** | 3 | `20.23s` | 5 (`en/es/ta`) | `create`, `ops: rename, add_songs, set_length`, loosened mood |
| English (`"rainy night drive, sad but not too slow"`) | 2 | **PASS** | 3 | `20.20s` | 10 (`en/es/ta`) | `create`, `ops: rename, add_songs`, loosened mood; recovered from 1 transient Gemini `ServerError` |
| English (`"rainy night drive, sad but not too slow"`) | 3 | **PASS** | 3 | `17.92s` | 10 (`en/es/ta`) | `create`, `ops: rename, add_songs`, loosened mood; 2 Gemini `JSONDecodeError`s fell back transparently to Groq |
| Spanish (`"hazme una lista de fiesta en español de 6 canciones"`) | 1 | **PASS** | 3 | `12.75s` | 6 (`spanish`) | `create`, `ops: rename, add_songs, set_length` |
| Spanish (`"hazme una lista de fiesta en español de 6 canciones"`) | 2 | **PASS** | 3 | `7.17s` | 6 (`spanish`) | `create`, `ops: rename, add_songs, set_length` |
| Spanish (`"hazme una lista de fiesta en español de 6 canciones"`) | 3 | **PASS** | 3 | `30.96s` | 6 (`spanish`) | `create`, `ops: rename, add_songs, set_length` |

### 4.3 Tamil Live Chat — Separate Report (3 Runs, Fresh Session Per Run)
Prompt: `"மழை இரவுக்கு அமைதியான தமிழ் பாடல்கள் 5 வேண்டும்"` (5 calm Tamil songs for a rainy night).
Previously (pre-A4), Tamil failed (`type: nothing`, 0 songs) due to `ops: Field required`.

| Run | Outcome | Steps | Time | Songs / Languages | Failure / Notes |
|---|---|---|---|---|---|
| 1 | **PARTIAL FAIL (count mismatch)** | 3 | `9.81s` | **10** (`tamil`) instead of 5 | `create` succeeded in Tamil with zero `ops` errors, but hit 2 Gemini `ServerError`s -> Groq fallback; Editor omitted `set_length`, so `propose_changes` auto-filled from 5 to `default_size=10`. |
| 2 | **PASS** | 3 | `15.30s` | **5** (`tamil`) | `create`, `ops: rename, add_songs, set_length`, loosened mood |
| 3 | **PASS** | 3 | `13.48s` | **5** (`tamil`) | `create`, `ops: rename, add_songs, set_length`, loosened mood |

- **Tamil Summary:** **3/3** created valid Tamil previews in **3 steps** (0 `ops: Field required` errors, 0 `type: nothing` failures); **2/3** matched the requested exact count of 5 songs (Run 1 returned 10 songs when `set_length` was omitted).

### 4.4 Groq Fallback Re-Verification
- Started server with temporary env override `GEMINI_MODEL=gemini-invalid-model-test` (`.env` kept intact at `GEMINI_MODEL=gemini-3.5-flash-lite`, verified via `get_settings()`).
- Prompt: `"make a 5 song upbeat english playlist"`.
- **PASS** — `type: create`, **3 steps**, **5 English songs** (`ops: rename, add_songs, set_length`), **`5.60s`**. Logs confirmed Gemini failed twice (`ClientError`) on all 3 steps and `FallbackLLM` fell back cleanly to Groq (`openai/gpt-oss-120b`).

---

## 5. Deep Review Fixes (R1–R11) Live Re-Verification (2026-12-09)

After fixing R1–R11 (`4bc553f`..`59b0c03` — `temperature=0.2` on Gemini, 45s per-chat deadline, no permanent-4xx retries, R2 message count/duration enforcement, R3 user-added song accuracy, R4 language defaults + Tanglish + unclear-language prompt, R8 `MIGRATIONS[2]`):

### 5.1 Paced Suite (`8s` Delay Between Runs — Matching `--delay 8` Free-Tier Pacing)
All **12/12 runs passed** in **3 steps** (`2.40s – 4.34s`), with **zero** provider errors, **zero** `JSONDecodeError`s, and **zero** cross-language pollution:

| Language / Script | Prompt | Run | Outcome | Steps | Time | Songs & Language | Notes |
|---|---|---|---|---|---|---|---|
| English | `"rainy night drive, sad but not too slow"` | 1 | **PASS** | 3 | `3.18s` | 10 (`english`) | R4 fixed earlier `en/es/ta` mixing |
| English | `"rainy night drive, sad but not too slow"` | 2 | **PASS** | 3 | `3.94s` | 10 (`english`) | `english` only, loosened mood |
| English | `"rainy night drive, sad but not too slow"` | 3 | **PASS** | 3 | `3.24s` | 10 (`english`) | `english` only, loosened mood |
| Spanish | `"hazme una lista de fiesta en español de 6 canciones"` | 1 | **PASS** | 3 | `3.40s` | 6 (`spanish`) | Exact 6 Spanish songs |
| Spanish | `"hazme una lista de fiesta en español de 6 canciones"` | 2 | **PASS** | 3 | `3.85s` | 6 (`spanish`) | Exact 6 Spanish songs |
| Spanish | `"hazme una lista de fiesta en español de 6 canciones"` | 3 | **PASS** | 3 | `2.40s` | 6 (`spanish`) | Exact 6 Spanish songs |
| Tamil | `"மழை இரவுக்கு அமைதியான தமிழ் பாடல்கள் 5 வேண்டும்"` | 1 | **PASS** | 3 | `3.22s` | 5 (`tamil`) | Exact 5 Tamil songs |
| Tamil | `"மழை இரவுக்கு அமைதியான தமிழ் பாடல்கள் 5 வேண்டும்"` | 2 | **PASS** | 3 | `4.34s` | 5 (`tamil`) | Exact 5 Tamil songs |
| Tamil | `"மழை இரவுக்கு அமைதியான தமிழ் பாடல்கள் 5 வேண்டும்"` | 3 | **PASS** | 3 | `2.44s` | 5 (`tamil`) | Exact 5 Tamil songs |
| Tanglish | `"mazhai night drive ku sad songs venum"` | 1 | **PASS** | 3 | `2.93s` | 10 (`tamil`) | Detected Tanglish -> Tamil songs & Tamil reply |
| Tanglish | `"mazhai night drive ku sad songs venum"` | 2 | **PASS** | 3 | `2.84s` | 10 (`tamil`) | Detected Tanglish -> Tamil songs & Tamil reply |
| Tanglish | `"mazhai night drive ku sad songs venum"` | 3 | **PASS** | 3 | `2.83s` | 5 (`tamil`) | Detected Tanglish -> Tamil songs & Tamil reply |

### 5.2 Unpaced Burst Run (`2s` Delay Between Runs — Free-Tier Rate-Limit Stress)
Before increasing inter-run sleep from `2s` to `8s`, firing 12 consecutive 3-step chats (~46 RPM) produced **9/12 `create` passes** and **3 simultaneous dual-provider `429` rate-limit errors**:
- **Passed (9/12):**
  - English Runs 1–3: **PASS** (`english` only; 3, 10, and 4 songs in `3.94s`, `3.79s`, `3.21s`).
  - Spanish Runs 1–3: **PASS** (6 `spanish` songs each in `3.92s`, `3.27s`, `3.34s`; in Run 3 Editor omitted `set_length` and **R2** enforced 6).
  - Tamil Runs 1–2: **PASS** (5 `tamil` songs each in `4.99s`, `5.90s`; in both runs Editor omitted `set_length` and **R2** enforced 5 instead of 10).
  - Tanglish Run 3: **PASS** (10 `tamil` songs in `4.49s` once the 1-minute RPM window rolled over).
- **Rate-limit failures (3/12):**
  - Tamil Run 3 (`3.64s`), Tanglish Run 1 (`1.93s`), Tanglish Run 2 (`2.00s`): Gemini hit `429 ClientError` and Groq simultaneously hit `429 RateLimitError`; `FallbackLLM` failed gracefully in `1.93s–3.64s` with the Tamil `"ai_down"` message and left playlists untouched.

---

## 6. Not Tested Yet
- Full 50-message evaluation (`scripts/evaluate.py --mode both --delay 8`) — scheduled for Stage A7.
- Song catalog accuracy and Spanish/Tamil wording verification — scheduled for Stage A6.
- Multi-turn edits, approve/undo flows against live LLM, and `frontend/app.js` in browser.

---

## 7. Historical Pre-A4 Failure Notes (Resolved in A4 & Deep Review)
1. **Tamil chat failure & Editor step-3 failures (`ops: Field required`):** Fixed in A4 (`a00b740`) by clarifying `EDITOR_TOOLS` and normalizing flattened tool-call arguments; zero `ops: Field required` errors occurred across all 10 Stage A5 live runs.
2. **Cold-start `warm_embeddings` 429:** Fixed in A4 (`a00b740`) with batch pacing + backoff retry and resolved in A5 (`e0d11fa`) by precomputing `data/embeddings.sql`.
