# Playlist Pilot

A chat playlist builder and editor. The bot is called **Mood**. You describe a moment or a sound
in English, Spanish or Tamil, get a preview, and keep refining the same playlist.

AI playlists and chat already exist in some streaming apps. This is a portfolio project showing
multilingual intent handling, multi-turn editing, agent orchestration and safe changes.

**Status:** the backend, precomputed catalog embeddings (`data/embeddings.sql`), and a minimal UI
work locally (103 automated tests passing). Live Gemini (`gemini-3.5-flash-lite`,
`gemini-embedding-2`) and Groq (`openai/gpt-oss-120b`) calls—including English, Spanish, Tamil,
Tanglish, and Groq fallback—have been verified (`API_VERIFICATION.md`). The 50-message evaluation
(`scripts/evaluate.py`) has **not** been run yet, and nothing is deployed.

## Problem
A list of songs is not enough. People want to adjust it ("more bass", "remove slow songs",
"make it 40 minutes") without starting over, and without an assistant silently deleting the songs
they chose.

## Architecture
```
Browser (GitHub Pages: index.html, app.js, style.css)
   | JSON + anonymous session token
FastAPI (Render) ---- limits: body size, per IP, global AI cap, CORS
   |
services.py ---- only approve / undo / clicks write playlists
   |
LangGraph:  Supervisor --> Curator --> Editor        (6 LLM steps per message, shared)
             ask_user      search_catalog            get_playlist
             refuse        similar_songs             propose_changes
             undo_preview                            undo_preview, ask_user
                              |                           |
                        search.py                   operations.py (typed Pydantic ops,
                   SQL filters, RapidFuzz,          protected songs, language guard,
                   embeddings with NumPy            diff for the preview)
                              \___________  ______________/
                                          \/
                                repository.py --> SQLite

LLM: Gemini, retry, then Groq
```

## Safety rules enforced in Python
- Songs are added only by catalog ids that a search returned.
- A preview saves nothing to a playlist. Approve, undo and manual clicks are the only writes, and
  stale previews cannot overwrite newer manual edits (`409 stale_draft`).
- Removing a song you added, or more than half a playlist, needs explicit confirmation.
- Explicit song counts and durations in the message (digits or en/es/ta/Tanglish number words) are
  enforced even if the model omits `set_length`.
- New playlists default to your preferred languages, or else the message's language (Tamil for
  Tamil script/Tanglish, Spanish for Spanish, English for plain English); mixed languages are
  returned only when asked or preferred, and unclear languages trigger one clarifying question.
- Each chat request has a configurable wall-clock deadline (`CHAT_DEADLINE_SECONDS=45`), skips
  retrying permanent `4xx` errors (except `408`/`429`), and falls back from Gemini to Groq.
- Blocked artists and songs marked wrong are never picked.
- Chat replies are fixed templates. Model text is limited to song reasons (120 characters),
  one question (200) and playlist names (80).

## Setup
Python 3.13.
```bash
python -m venv .venv
. .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env            # add your keys; never commit this file
python scripts/seed_db.py       # safe to rerun
python scripts/build_embeddings.py   # needs the Gemini key
uvicorn backend.main:app --port 8000
python -m http.server 5500 -d frontend    # second terminal, open http://localhost:5500
```
Reset the database: `python scripts/reset_db.py`.

## Tests and evaluation
```bash
pytest                                        # fake model, no keys needed
ruff check .
python scripts/evaluate.py --mode both --delay 8    # real models, uses your quota
```
`data/eval_cases.json` holds 50 labelled messages (20 English, 18 Spanish, 12 Tamil), 8 of them
multi-task. Targets: routing 90%+, multi-task completion 80%+, unknown songs added 0,
unapproved changes 0. **No results yet.**

## Admin API
Disabled unless `ADMIN_API_KEY` is set. Send it as `X-Admin-Key`.
`GET/POST /api/admin/songs`, `PUT /api/admin/songs/{id}`,
`DELETE /api/admin/songs/{id}?confirm=true`. Changed song text gets a new embedding, or the old
one is removed if that fails.

## Deployment
**Backend (Render):** push to GitHub, create a Blueprint from `render.yaml`, and set
`GEMINI_API_KEY`, `GROQ_API_KEY`, `ALLOWED_ORIGINS` (for example `https://yourname.github.io`,
with no path) and optionally `ADMIN_API_KEY` in the dashboard.

**Frontend (GitHub Pages):** set your Render URL (`DEPLOYED_API_URL`) in `frontend/config.js`
only after your Render service exists, then publish the `frontend/` folder with a Pages GitHub
Actions workflow (not written yet).

## Privacy
Messages are sent to Google Gemini and Groq. The UI tells visitors not to enter personal
information. The browser stores only a random session token.

## Limitations
- **Free hosting loses data.** Render free services sleep after 15 idle minutes (about a minute
  to wake) and lose local files on sleep, restart or redeploy
  ([Render docs](https://render.com/docs/free)). The catalog is reseeded on startup; playlists,
  profiles, usage counters and admin edits are lost. The daily AI cap therefore resets too, so
  also set limits in your provider accounts.
- **Catalog verification scope:** 100 of 102 songs are marked `verified=1` (2 remain `verified=0`:
  `#86 Kadhal Rojave` and `#98 The Life of Ram`). `verified=1` covers **only** title, artist
  (composer for Tamil film songs), language, approximate duration and vocals; `bass`, `tempo` and
  `mood` are subjective AI-assisted labels, not audio measurements. See `data/TO_VERIFY.md` and
  `data/VERIFICATION_REPORT.md`.
- Spanish and Tamil reply templates need a native-speaker check. Some notes, tag-based reasons
  and profile text are English only.
- Without embeddings, descriptive search matches English keywords only.
- "No lyrics" and "do not substitute a missing song" rely on prompts. Free-text fields are short,
  but not filtered. Any substitute is still visible in the preview.
- Language detection is a word list with typo tolerance, and can miss unusual spellings.
- Per-IP limits depend on `TRUSTED_PROXY_HOPS` matching the host; verify after deploying.
- No login: losing the session token loses access to its playlists.
- **One playlist per message (F2):** Mood can handle multiple tasks on one playlist per message,
  but cannot edit two different playlists or open a saved playlist by name in one message.
- **Tamil film songs list composer as artist (F6):** playback singers are not stored separately,
  so searching for or blocking a Tamil playback singer by name is not supported yet.
