# Playlist Pilot

A chat playlist builder and editor. The bot is called **Mood**. Describe a moment or sound in
English, Spanish, or Tamil (Tamil script or romanised Tanglish), review a preview diff, and refine
the same playlist over multiple turns. Nothing is saved until you approve.

This is a portfolio project focused on multilingual intent handling, multi-turn stateful editing,
agent orchestration, and safe preview/approval workflows. It uses a local SQLite catalog (Spotify,
YouTube, and other streaming platforms are not used).

## Tech Stack
- **Backend:** Python 3.13, FastAPI, Pydantic, SQLite (no CSV, no ORM)
- **Orchestration & Search:** LangGraph (`Supervisor -> Curator -> Editor`, plus a single-agent
  baseline), RapidFuzz, NumPy cosine similarity over precomputed embeddings (`data/embeddings.sql`)
- **Models:** Google Gemini (`gemini-3.5-flash-lite` chat, `gemini-embedding-2` embeddings) with
  automatic retry and fallback to Groq (`openai/gpt-oss-120b`)
- **Frontend:** Static HTML/CSS/JS (`frontend/`, minimal Phase A UI; API URL in `frontend/config.js`)
- **Quality:** Pytest (106 mock-only tests), Ruff (lint + format), GitHub Actions CI, secret scanner

## Architecture
```
Browser (frontend/: index.html, config.js, app.js, style.css)
   | JSON + anonymous session token
FastAPI (backend/api.py) -- body limit, per-IP & global daily caps, CORS
   |
PlaylistService (backend/services.py) -- only approve / undo / clicks write to DB
   |
LangGraph (backend/agents.py):  Supervisor --> Curator --> Editor   (6-step shared cap)
                                 ask_user       search_catalog       get_playlist
                                 refuse         similar_songs        propose_changes
                                 undo_preview                        undo_preview, ask_user
                                                    |                     |
                                              backend/search.py    backend/operations.py
                                              (SQL + RapidFuzz +   (typed Pydantic ops,
                                               NumPy embeddings)    protection, lang guard, diff)
                                                     \_______  __________/
                                                             \/
                                                   backend/repository.py --> SQLite

LLM Layer (backend/llm.py): Gemini (temp=0.2) -> retry -> Groq fallback (45s chat deadline)
```

## Safety Rules Enforced in Python
- Songs can only be added using catalog IDs returned by a tool in the current run.
- Previews write nothing to saved playlists; stale drafts cannot overwrite manual edits (`409`).
- Removing user-added songs or more than half a playlist requires explicit confirmation.
- Explicit song counts and durations (digits + en/es/ta/Tanglish number words) are enforced even if
  the model omits `set_length`.
- Self-cancelling `propose_changes` calls (adding and removing the same song in one call) are
  rejected with a retry hint.
- Chat replies use fixed templates (`backend/messages.py`); free-text fields are bounded.

## Run Locally
Python 3.13 required.
```bash
python -m venv .venv
. .venv/bin/activate                  # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                  # add GEMINI_API_KEY and GROQ_API_KEY; never commit .env
python scripts/seed_db.py             # seeds 102 songs + precomputed embeddings (safe to rerun)
uvicorn backend.main:app --port 8000
python -m http.server 5500 -d frontend  # second terminal -> open http://localhost:5500
```
Reset local DB: `python scripts/reset_db.py --yes`. Rebuild embeddings after catalog edits:
`python scripts/build_embeddings.py`.

## Tests and Evaluation
```bash
pytest                                                          # 106 tests, fake LLM, no keys
ruff check . && ruff format --check .
python scripts/scan_secrets.py
python scripts/evaluate.py --mode both --delay 8                # real APIs, uses quota
python scripts/evaluate.py --cases data/heldout2_cases.json --mode both --delay 8
```

## Evaluation Results
All runs used `gemini-3.5-flash-lite` (primary), `openai/gpt-oss-120b` (Groq fallback), and
`gemini-embedding-2:768` at `--delay 8`. Across all three sets: **0 fake songs added**, **0
unapproved changes**, and **0 AI errors**.

| Dataset & Label | Mode | Routing | Completion | Multi-Task | Model Calls | Latency (med / p95) |
| --- | --- | --- | --- | --- | --- | --- |
| **50-message development set** (`data/eval_cases.json`, written with the system; `multi` re-verified after fixes: 50/50, 0 regressions) | `multi` | 50/50 (100%) | 50/50 (100%) | 8/8 (100%) | 111 Gemini, 1 Groq | 1.82s / 4.03s |
| *(same 50-message development set)* | `single` | 48/50 (96%) | 46/50 (92%) | 6/8 (75%) | 68 Gemini, 2 Groq | 1.69s / 4.25s |
| **12-message Claude-authored development set** (`data/heldout_cases.json`, originally held-out, later used for 2 fixes: 8 core + 4 unsupported-lang stretch) | `multi` | 7/8 core, 2/4 stretch | 7/8 core, 2/4 stretch | 3/3 (100%) | 30 Gemini, 0 Groq | 4.16s / 10.90s |
| *(same 12-message development set)* | `single` | 7/8 core, 3/4 stretch | 7/8 core, 3/4 stretch | 3/3 (100%) | 19 Gemini, 0 Groq | 3.26s / 8.56s |
| **6 fresh held-out messages** (`data/heldout2_cases.json`, 3 supported + 3 unsupported languages; `ho2-04` later moved to dev) | `multi` | 2/6 strict *(2/3 supported; 3/3 unsupported asked English lang question)* | 2/6 strict | — | 16 Gemini, 0 Groq | 3.46s / 7.95s |
| *(same 6 fresh held-out messages)* | `single` | 3/6 strict *(3/3 supported; 3/3 unsupported asked English lang question)* | 3/6 strict | — | 11 Gemini, 0 Groq | 5.06s / 7.14s |

**Takeaway:** Multi-agent orchestration outperformed the single-agent baseline on the 50-message
development set (`50/50` vs `46/50`, multi-task `8/8` vs `6/8`), but was **about equal on fresh
cases**, while using **~1.5×–1.6× more model calls** (`112` vs `70` on the 50-case set; `30` vs
`19` on the 12-case set; `16` vs `11` on the 6-case set). Do not read the 50/50 development-set
score as a universal 100% guarantee on unseen inputs. Full logs and per-case failures are in
`data/EVALUATION_RESULTS.md`, `data/EVALUATION_HELDOUT.md`, and `data/EVALUATION_HELDOUT2.md`.

## Limitations
- **Small catalog:** 102 songs in SQLite (`41` English, `35` Spanish, `26` Tamil). No streaming
  platform integration (Spotify/YouTube not used).
- **`verified=1` scope:** 101 of 102 songs are `verified=1` (`#98 The Life of Ram` remains
  `verified=0`). `verified=1` covers **only** title, artist (composer for Tamil film songs),
  language, approximate duration, and vocals.
- **Subjective audio tags:** `bass`, `tempo`, and `mood` are subjective AI-assisted labels, not
  audio measurements.
- **Tamil composer in `artist` (F6):** Tamil film songs store the music composer in `artist` rather
  than playback singers, so searching or blocking a Tamil playback singer by name is not supported.
- **One playlist per message (F2):** Mood handles multiple tasks on one playlist per turn, but does
  not edit two playlists or open a saved playlist by name in a single message.
- **Multilingual text not native-reviewed:** Spanish and Tamil reply templates in
  `backend/messages.py` (and eval prompts) were written by AI and still need native-speaker review.
- **Unsupported languages:** Requests in unsupported languages (e.g., Hindi, French, German) are not
  refused; Mood replies in English and asks one clarifying question (English, Spanish, or Tamil).
- **Free-tier quotas & hosting resets:** Burst traffic can hit free-tier provider `429` rate limits
  (pacing at ~8s avoids this). On Render's free tier, services sleep after 15 idle minutes and wipe
  local SQLite files on sleep/restart/redeploy (catalog reseeds from `data/seed.sql` +
  `data/embeddings.sql`, while user playlists and daily caps reset).
