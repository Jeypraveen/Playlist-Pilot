# Handoff to Antigravity
 
You are taking over **Playlist Pilot**. The chat bot is called **Mood** (config value `BOT_NAME`
in `backend/config.py`). Read this whole file, then `README.md`, before changing anything.
 
## 1. My story and why I am building this
As a music listener I hit the same friction often. I want songs for a real moment or a sound:
"jolly tracks like Avicii's The Nights and Anirudh's Hukum", "deep bass and crisp vocals for a
home theater", "rainy night drive, sad but not too slow". Search pushes me into rigid filters. If
I ask an outside AI, I get a list that I have to copy across by hand, and I want to keep chatting
to refine that same saved playlist: "more bass", "remove the slow ones", "undo that".
 
Some streaming apps already offer AI playlists and chat, so I am not claiming a new category. I
am building this to show, with working code and honest test results, that I can handle
multilingual intent, multi-turn playlist editing, agent orchestration and safe changes. It is a
portfolio project for applying to US-focused AI/ML and Applied AI roles. I have 1 to 2 weeks,
counted from 3 December 2026.
 
The idea began with Indian languages and real streaming accounts. I narrowed it on purpose to
English, Spanish and Tamil, my own catalog and in-app playlists. The app plays no music.
 
## 2. Features and fixed constraints
- Create a playlist from chat in English, Spanish or Tamil, including typos and mixed typing
- Multi-turn edits: add, remove, more bass, remove slow songs, change language, reorder, rename,
  set length by count or minutes, remove duplicates; several tasks in one message
- Preview before applying; undo with version history
- Never remove user-added songs without confirmation; confirm destructive actions
- A short reason per song; feedback: like, skip, wrong one, never this artist
- One question only when unclear; refuse non-music tasks; never print lyrics
- UI shows chat, playlists, preview, history, profile and how it changes picks, agent steps
 
Constraints that must stay: SQLite only; own catalog only (no Spotify, YouTube or other music
platform API, SDK, login, data or branding); no CSV files, import or export; no local ML models
(512 MB host); keys only in `.env` and Render settings.
 
## Overview: tech stack and who does what
 
| Layer | Tool | What it does |
|---|---|---|
| UI | HTML, CSS, JavaScript (minimal now; GitHub Pages planned) | Chat, preview, playlists, profile, agent steps |
| API | Python 3.13, FastAPI, Uvicorn (Render planned) | Receives requests, checks them, returns JSON |
| Agent flow | LangGraph | Moves work between Supervisor, Curator and Editor |
| Main model | Gemini | Understands messages and chooses tools |
| Backup model | Groq | Used when Gemini fails |
| Meaning search | Gemini embeddings, NumPy | Matches a described vibe to song descriptions |
| Name search | RapidFuzz | Handles typos in titles and artists |
| Database | SQLite | Songs, playlists, versions, drafts, profile, chat, logs |
| Validation | Pydantic | Rejects badly formed requests and operations |
| Quality | pytest, ruff | Tests and lint |
 
| Part | Does | Does not |
|---|---|---|
| Supervisor | Picks Curator, Editor, a question, refusal or undo preview | Search or change songs |
| Curator | Calls `search_catalog` and `similar_songs` | Change playlists |
| Editor | Proposes typed changes | Save anything |
| Python (`operations.py`) | Applies changes in memory, enforces rules | Trust unknown song ids |
| `services.py` | Saves on approve, undo or a manual click | Let a model save |
| `repository.py` | Runs all SQL | Hold business rules |
 
```
UI -> FastAPI (limits, session) -> services.py
   -> Supervisor -> Curator -> search.py -> SQLite
                 -> Editor  -> operations.py -> draft (preview)
   -> you approve -> new playlist version in SQLite
```
The Curator hands over to the Editor. Section 3 gives the steps and section 4 the files.
 
## 3. End-to-end flow
1. The page loads `/api/config`, gets an anonymous session token, and loads draft and playlists.
2. I send a message with the open `playlist_id` (or null).
3. The backend checks token, size and rate limits. Exact short commands (approve, undo, cancel
   and their listed Spanish and Tamil forms) skip the model.
4. Otherwise the Supervisor picks one: Curator, Editor, ask a question, refuse, or undo preview.
5. ReAct loop: the model picks a tool, Python runs it, the result is observed. Six model steps
   at most per message, shared by all agents.
6. Curator searches the catalog (SQL filters, RapidFuzz names, embeddings, profile ranking).
7. Editor proposes typed operations. Python applies them in memory and enforces catalog ids,
   language permission, blocked artists and protected songs.
8. The result is saved as a draft (preview). The playlist is unchanged.
9. Further messages refine the draft. Approve writes a new version; undo moves back one version.
10. Feedback updates the profile, which changes later ranking. "Wrong one" and "never this
    artist" create a preview, not a direct change.
11. Gemini failure: retry, then Groq. Both fail: friendly error, playlists untouched.
 
## 4. What is built
 
### Files
| File | Contents |
|---|---|
| `backend/config.py` | All settings, from environment or `.env` |
| `backend/schema.sql` | Schema version 1: keys, constraints, indexes |
| `backend/db.py` | Connections, transactions, migrations, seeding |
| `backend/repository.py` | All SQL, parameterised |
| `backend/models.py` | Typed operations, tool arguments, request bodies |
| `backend/operations.py` | Applies operations in memory; language guard; diff and protected songs |
| `backend/search.py` | SQL filters, RapidFuzz names, embeddings, soft-filter relaxing, profile ranking |
| `backend/llm.py` | Gemini and Groq providers, retry and fallback, embedder |
| `backend/agents.py` | LangGraph Supervisor, Curator, Editor; single-agent baseline; step budget |
| `backend/services.py` | Chat flow, approve, undo, manual CRUD, profile, feedback |
| `backend/messages.py` | en/es/ta reply templates, LLM-free commands |
| `backend/security.py` | Rate limits, body limit, admin key |
| `backend/api.py`, `backend/main.py` | Routes, app factory, error handling, CORS |
| `frontend/index.html`, `app.js`, `style.css` | Minimal UI to exercise the API |
| `data/seed.sql` | 100 songs (40 en, 35 es, 25 ta), all unverified |
| `data/TO_VERIFY.md` | Songs for me to check |
| `data/eval_cases.json` | 50 labelled messages |
| `scripts/` | seed_db, reset_db, build_embeddings, evaluate, scan_secrets, package |
| `tests/` | pytest with a fake model |
| `render.yaml`, `requirements*.txt`, `.env.example`, `.gitignore`, `pyproject.toml`, `.python-version` | Project setup |
| `PLAN.md` | Original plan and endpoint list |
 
Not created: `data/embeddings.sql` (needs a Gemini key), Git repository, CI, Pages workflow.
 
### Design decisions
- Agents answer with JSON `{"calls":[{"tool","args"}]}` instead of provider function calling, so
  a mid-run Gemini to Groq fallback needs no history translation.
- Each LLM decision is one of 6 steps, shared by all agents. The usual create takes 3, an edit 2.
- Curator hands straight to Editor to save a call.
- One pending preview per session. Later messages refine it.
- Undo moves a version pointer back, so repeated undo keeps going back.
 
### API contract
JSON everywhere. Header `X-Session-Token` on all routes except health, config and session.
Errors: `{"error":{"code","message","details?"}}`.
 
| Method and path | Body | Returns |
|---|---|---|
| GET `/api/health` | | `{status, songs}` |
| GET `/api/config` | | `{bot_name, greeting, max_message_chars, ai_available, notices[]}` |
| POST `/api/session` | | 201 `{token}` |
| POST `/api/chat` | `{message, playlist_id?}` | `ChatResult` |
| GET `/api/draft` | | `{draft: Draft or null}` |
| POST `/api/draft/approve` | `{confirm_destructive}` | `Playlist` |
| DELETE `/api/draft` | | 204 |
| GET `/api/playlists` | | `[{id,name,current_version,updated_at,song_count}]` |
| POST `/api/playlists` | `{name}` | 201 `Playlist` |
| GET `/api/playlists/{id}` | | `Playlist` |
| PATCH `/api/playlists/{id}` | `{name}` | `Playlist` |
| DELETE `/api/playlists/{id}?confirm=true` | | 204 |
| POST `/api/playlists/{id}/items` | `{song_id, position?}` | 201 `Playlist` |
| PATCH `/api/playlists/{id}/items/{item_id}` | `{position}` (from 1) | `Playlist` |
| DELETE `/api/playlists/{id}/items/{item_id}?confirm=true` | | `Playlist` |
| GET `/api/playlists/{id}/versions` | | `[{version_no,parent_no,summary,created_at,current}]` |
| POST `/api/playlists/{id}/undo` | `{confirm_destructive}` optional | `Playlist` |
| GET `/api/songs?q=` | | up to 30 songs |
| GET `/api/profile` | | `Profile` |
| PUT `/api/profile` | `{preferred_languages[]}` | `Profile` |
| DELETE `/api/profile?confirm=true` | | `Profile` |
| POST `/api/feedback` | `{kind, song_id, playlist_id?}`; kind: like, skip, wrong_song, block_artist | 201 `{profile, draft}` |
| DELETE `/api/feedback/{id}` | | `Profile` |
| GET `/api/logs` | | last 20 `[{created_at, entries[]}]` |
| Admin, `X-Admin-Key`; 404 when unset | | |
| GET `/api/admin/songs?q=`, POST `/api/admin/songs` | song fields | list / 201 song |
| PUT `/api/admin/songs/{id}`, DELETE `...?confirm=true` | song fields | song / 204 |
 
```
ChatResult = {reply, type, draft, log:[{step,agent,action,result}], steps, operations[], playlist_id?}
  type: create | edit | question | refusal | undo | approved | discarded | nothing | step_limit | error
Draft = {playlist_id|null, kind: change|undo, name, items[], notes[],
         diff:{added[],removed[],protected_removals[], reordered, renamed|null,
               count:[before,after], seconds:[before,after], needs_confirmation, changed}}
Playlist = {id, name, version, can_undo, total_seconds, items[]}
item = {item_id|null, song_id, title, artist, language, duration_sec, mood, tempo, bass,
        added_by: user|mood, reason, verified}
Profile = {preferred_languages[], feedback:[{id,kind,song_id,artist,title,created_at}], effects[]}
```
Client rules:
- While a draft has `playlist_id: null`, send `playlist_id: null` to keep refining it.
- On 409 `confirmation_required`, ask the user, then retry with the confirm flag.
- On 409 `stale_draft`, discard the preview and ask again.
- On 401 `invalid_session` (server was reset), create a new session and tell the user.
 
## 5. What was tested, and what was not
 
### Real output (clean virtualenv, from the packaged files)
```
Environment: Linux, Python 3.13.18, 4 December 2026. No API keys.
 
$ pytest
collected 60 items
 
tests/test_chat.py ............................                          [ 46%]
tests/test_evaluate.py ..                                                [ 50%]
tests/test_safety.py .............................                       [ 98%]
tests/test_scan.py .                                                     [100%]
 
============================== 60 passed in 4.17s ==============================
 
$ ruff check .
All checks passed!
 
$ python scripts/seed_db.py        (run twice: 100 songs both times)
$ python scripts/reset_db.py --yes
Database recreated.
$ python scripts/scan_secrets.py
No secrets found.
 
$ curl /api/health
{"status":"ok","songs":100}
$ curl /api/config
ai_available: False
$ POST /api/chat
My AI service is unavailable right now. Your playlists are safe; please try again in a minute.
 
Server memory: 115 MB idle without keys; 141 MB peak after loading the app with both SDK
clients (dummy keys).
```
The tests use a scripted fake model. They check the Python rules and wiring, **not** how well a
real model understands messages. Spanish and Tamil create tests only prove the pipeline handles
those inputs, because the model's choices are scripted.
 
Also checked by hand during the build:
- Headless Chromium against a local server with a scripted stand-in model: create, approve,
  manual add, like, wrong one, chat edit, undo, refusal, confirm dialog for a user-added song,
  HTML in a playlist name shown as text, no console errors, no horizontal scroll at 375 px.
- Gemini generate, Gemini batch embedding and Groq chat requests against a local stand-in HTTP
  server: request paths and bodies looked right. This does not prove the real APIs accept them.
 
### Not tested
- Any call to real Gemini or Groq; model names were taken from the providers' documentation
- The 50-message evaluation and single-agent comparison (no results exist)
- Semantic search quality with real embeddings
- Render and GitHub Pages deployment, real CORS, `TRUSTED_PROXY_HOPS`
- Concurrent load; other browsers; real phones; screen readers
- Memory under load (only the idle figure above)
- Catalog accuracy; Spanish and Tamil wording
 
## 6. Independent review (4 December 2026, no API keys)
Reproduced on a fresh install: 60 tests passed, `ruff check` passed, secret scan clean.
`ruff format --check` fails: 25 files would be reformatted. This was a targeted review of the
core, not a full audit. Recheck each item yourself.
 
| # | Severity | Finding | Evidence | Fix |
|---|---|---|---|---|
| F1 | High | Typing "save", "yes", "ok save it" or "guardar" does not save. They go to the model, which has no approve tool. | Run with a fake model returning no calls: all four ended in `step_limit` after 6 calls; "approve" saved with 0 calls. | Add common confirm phrases in en/es/ta as model-free commands, only when a draft exists. Destructive drafts still need the explicit button. |
| F2 | High | One message cannot work on two playlists ("make a gym list and remove slow songs from my road trip one"). Nor can it find a playlist by name or "last week's one". | Code reading: the agent sees only the open playlist, `propose_changes` ends the run, one draft per session. | Decide with me. Either (a) add list/open playlist tools and multiple drafts with one combined preview, or (b) document the limit and have Mood say so. Do not claim it until tested. |
| F3 | High | A pending preview for playlist A is replaced without warning by a chat on playlist B. | Reproduced with a fake model. Feedback previews use the same single draft slot. | Warn and ask, or keep one draft per playlist. |
| F4 | High | `frontend/app.js` hardcodes `https://playlist-pilot.onrender.com`. I may not own that address, so a published page could send messages and tokens to someone else's server. | Code reading. | Put the URL in one frontend config file, set it only after my Render service exists, and show an error if unset. |
| F5 | Medium | My own story examples are not covered: no Avicii "The Nights" and no "Hukum" in `data/seed.sql`. | Text search of the seed file. | Add them after I verify the details. Use them in the demo only once they work. |
| F6 | Medium | Tamil film songs list the composer as artist, so asking for or blocking a singer will not work. | `data/TO_VERIFY.md`. | Add a singers field with a migration, or document the limit. |
| F7 | Medium | Without `data/embeddings.sql`, a fresh server must call the embedding API for the catalog again. | `warm_embeddings` in `backend/main.py`. | Build and commit the file. |
| F8 | Low | Formatting has not been applied. | `ruff format --check`. | Format in its own commit. |
 
Also not checked by me: whether the configured model names work, and catalog accuracy.
 
## 7. Plan, in order
Nothing has been run in Antigravity yet. Do only the phase assigned to you.
Work stage by stage. After each, report what changed, the real command output, and what failed.
Do not change the architecture unless a test or finding shows a need. Ask before deleting files
or changing scope. If a stage needs my keys, login or decision, tell me and continue only with
work that does not depend on it.
 
### Phase A: Antigravity, backend only (no UI work)
| Stage | Work | Done when |
|---|---|---|
| A1. Baseline | Python 3.13, install, `pytest`, `ruff check .`, secret scan, `git init`, first local commit. | Results match section 5, or differences are explained. |
| A2. Format | `ruff format .` in its own commit. | Format check passes, tests green. |
| A3. Analyse | Confirm F1 to F8 and look for logic bugs, security gaps, data loss and weak error handling. | Findings with severity and reproduction; I approve before fixes. |
| A4. Fix | Fix F1, F3 and other approved findings; ask me about F2 and F6. F4: move the API URL to one config file with no guessed address. Add a test per bug. Production style. | All tests pass; remaining limits are in the README. |
| A5. Real models | I add keys to `.env`. Check model names and SDK calls in official docs. One chat per language, forced Groq fallback, build `data/embeddings.sql`. | Each language gives a preview, fallback works, 100 embeddings saved. |
| A6. Catalog | Verify songs with me, handle F5, check Spanish and Tamil text. | Only songs I actually checked are `verified=1`. |
| A7. Evaluate | Check quotas, then `python scripts/evaluate.py --mode both --delay 8`. Fix failures; add held-out messages if prompts were tuned. | Real results by language, multi vs single, with failures, summarised in the README. |
| A8. Push | Update README and this file, secret scan, add GitHub Actions for tests and lint, push to a private repo. | I approve the push; CI is green; `.env` is not tracked. |
 
### Phase B: Claude high-capability model, from the GitHub repo
| Stage | Work | Done when |
|---|---|---|
| B1. Review | Run the tests yourself; trace every flow; do not trust earlier claims. | Findings reported before any change. |
| B2. Polish | Fix approved findings on a new branch, with tests. | All tests pass; evaluation rerun if prompts or backend logic changed (needs my keys; otherwise mark pending). |
| B3. UI | Neat, calm, simple, responsive UI on the existing API: chat, playlists, reasons, preview diff, approve and discard, confirm dialogs, undo, history, feedback, profile, quick-start buttons, agent steps, loading and wake-up states, AI and data-reset notices. Escape all text. No flashy effects. | Tested in a browser at desktop and phone widths, with screenshots. |
| B4. Handover | Update README and this file, list deleted or renamed files and what was not tested, push the branch. | I review and approve the merge. |
 
### Phase C: finish (either tool, with my logins)
| Stage | Work | Done when |
|---|---|---|
| C1. Deploy | Render backend, GitHub Pages frontend with its workflow, API URL, `ALLOWED_ORIGINS`, `TRUSTED_PROXY_HOPS`. | Live create, edit, approve and undo pass; forged `X-Forwarded-For` does not evade limits. |
| C2. Package | README with screenshots, link and real results, architecture, limitations, case study, 2-minute demo script, resume bullet, LinkedIn post, outreach message. | Every claim is backed by evidence; I approve. |
| C3. Final check | Fresh clone runs; final secret scan; checklist. | All boxes ticked. I record the video and apply myself. |
 
## 8. Rules that always apply
- Never commit or print keys. Run the secret scan before every push. If a key leaks, tell me to
  revoke and replace it.
- Never invent test results, songs or verification status.
- Explain the main files and decisions to me in plain language, so I can defend them in interviews.
 