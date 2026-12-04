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

## 4. Not Tested Here
- Full 50-message evaluation (`scripts/evaluate.py --mode both --delay 8`) — scheduled for Stage A7.
- Building and committing `data/embeddings.sql` — scheduled for Stage A5.
- Song catalog accuracy and Spanish/Tamil wording verification — scheduled for Stage A6.
- Multi-turn edits, approve/undo flows against live LLM, and `frontend/app.js` in browser.

---

## 5. Failure Explanations (No Code Changed Yet)
1. **Tamil chat failure & Editor step-3 failures (`ops: Field required`):** `gemini-3.5-flash-lite` sometimes calls `propose_changes` without `args.ops` (e.g., flattening fields onto the call object or omitting `ops`), and `backend/agents.py` records failed calls in `run.seen_calls`, causing a repeated invalid call to skip and immediately terminate with `nothing`.
2. **Cold-start `warm_embeddings` 429:** `backend/search.py:sync_embeddings` sends back-to-back 50-song `batchEmbedContents` requests with no pacing or `429` retry/backoff.
