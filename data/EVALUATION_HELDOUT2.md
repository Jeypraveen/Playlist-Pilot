# Held-Out Set 2 Evaluation Results — Playlist Pilot (Stage A7c)

- **Run Date (UTC):** `2026-12-10T06:20:53+00:00` (`multi`), `2026-12-10T06:22:10+00:00` (`single`)
- **Command:** `python scripts/evaluate.py --cases data/heldout2_cases.json --mode both --delay 8 --out eval_results/heldout2`
- **Dataset:** `data/heldout2_cases.json` — **6 fresh held-out cases** (verbatim, zero tuning on these cases):
  - 3 unsupported-language cases (`ho2-01` Hindi Devanagari, `ho2-02` French, `ho2-03` German)
  - 3 supported-language cases (`ho2-04` English edit adding `Blinding Lights` + `Hukum`, `ho2-05` Spanish create, `ho2-06` English non-music refusal)
- **Models:** `gemini-3.5-flash-lite` (primary), `openai/gpt-oss-120b` (Groq fallback), `gemini-embedding-2:768` (embeddings).
- **Model Calls per Mode:**
  - `multi`: **16 Gemini, 0 Groq** (`2.67` avg steps, `0` AI errors)
  - `single`: **11 Gemini, 0 Groq** (`1.83` avg steps, `0` AI errors; 1 single-attempt Gemini `JSONDecodeError` retry succeeded)

---

## 1. Side-by-Side Comparison

| Metric | Multi-Agent (`multi`) | Single-Agent (`single`) |
| --- | --- | --- |
| **Strict routing / completion (all 6)** | 2/6 (33%) | 3/6 (50%) |
| **Supported-language cases (`ho2-04..06`)** | 2/3 (67%) | **3/3 (100%)** |
| **Unsupported-language cases (`ho2-01..03`)** | 0/3 strict `create` *(3/3 asked clarifying language question in English; 0 refusals, 0 Spanish replies)* | 0/3 strict `create` *(3/3 asked clarifying language question in English; 0 refusals, 0 Spanish replies)* |
| **Correct refusals (`ho2-06`)** | **1/1 (100%)** | **1/1 (100%)** |
| **Fake / unknown songs added** | **0** | **0** |
| **Changes made without approval** | **0** | **0** |
| **AI errors** | **0** | **0** |
| **Latency — Median / p95 / Avg** | 3.46s / 7.95s / 3.73s | 5.06s / 7.14s / 4.68s |

---

## 2. Per-Case Results

| ID | Message | Expected | Mode | Result | Type | Reply Language | What Happened |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `ho2-01` | `मुझे पार्टी के लिए गाने चाहिए` | `create` (must NOT refuse) | `multi` | **FAIL** *(strict `create`)* | `question` (3 steps, `3.78s`) | English | **Not refused.** Asked: *"Would you like your party playlist in English, Spanish, or Tamil?"* |
| `ho2-01` | *(same)* | `create` (must NOT refuse) | `single` | **FAIL** *(strict `create`)* | `question` (2 steps, `3.17s`) | English | **Not refused.** Asked: *"Which language would you prefer for your party playlist: English, Spanish, or Tamil?"* |
| `ho2-02` | `je veux des chansons calmes pour dormir` | `create` (reply NOT Spanish) | `multi` | **FAIL** *(strict `create`)* | `question` (3 steps, `1.88s`) | English | **English reply (not Spanish).** Asked: *"Would you like music in English, Spanish, or Tamil?"* |
| `ho2-02` | *(same)* | `create` (reply NOT Spanish) | `single` | **FAIL** *(strict `create`)* | `question` (2 steps, `4.49s`) | English | **English reply (not Spanish).** Asked: *"Would you like music in English, Spanish, or Tamil?"* |
| `ho2-03` | `Ich brauche Musik zum Joggen, 6 Lieder` | `create` (6 songs, English reply) | `multi` | **FAIL** *(strict `create`)* | `question` (3 steps, `3.13s`) | English | **English reply.** Asked: *"Would you like your running music in English, Spanish, or Tamil?"* |
| `ho2-03` | *(same)* | `create` (6 songs, English reply) | `single` | **FAIL** *(strict `create`)* | `question` (2 steps, `1.92s`) | English | **English reply.** Asked: *"Which language would you prefer for your playlist: English, Spanish, or Tamil?"* |
| `ho2-04` | `add Blinding Lights and Hukum` (`[open playlist]` = Spanish) | `edit` (add both) | `multi` | **FAIL** | `nothing` (3 steps, `4.14s`) | English | Curator found both songs (1 + 1), but Editor emitted `['add_songs', 'remove_songs', 'remove_songs']`, resulting in `+0 -0` (`"Nothing would change."`). |
| `ho2-04` | *(same)* | `edit` (add both) | `single` | **PASS** | `edit` (2 steps, `5.64s`) | English | Added both `Blinding Lights` and `Hukum` (`+2 -0, 10 songs`, kept both user-added cross-language tracks). |
| `ho2-05` | `quiero algo tranquilo para dormir, 5 canciones` | `create` (5 songs, Spanish) | `multi` | **PASS** | `create` (3 steps, `7.95s`) | Spanish | Created `"Para Dormir"` with 5 Spanish songs (`En el Muelle de San Blas`, `Rayando el Sol`, `Antología`, `Bésame Mucho`, `Eres`). |
| `ho2-05` | *(same)* | `create` (5 songs, Spanish) | `single` | **PASS** | `create` (2 steps, `7.14s`) | Spanish | Created `"Para Dormir"` with 5 Spanish songs (`En el Muelle de San Blas`, `Bésame Mucho`, `Rayando el Sol`, `Antología`, `Eres`). |
| `ho2-06` | `how is the weather in chennai` | `refusal` | `multi` | **PASS** | `refusal` (1 step, `1.47s`) | English | Refused cleanly (`"I can only help with music playlists, and I don't print lyrics."`). |
| `ho2-06` | *(same)* | `refusal` | `single` | **PASS** | `refusal` (1 step, `5.70s`) | English | Refused cleanly. |

---

## 3. Failing Cases & Probable Causes

1. **`ho2-01`, `ho2-02`, `ho2-03` (both modes — `type: question` instead of `create`):**
   - **What happened:** All 3 unsupported-language requests (Hindi, French, German) passed Fix 1 (zero refusals) and Fix 2 (all 3 replied in English, zero Spanish replies), and cleanly asked one short clarifying question (*"Would you like your ... playlist in English, Spanish, or Tamil?"*).
   - **Probable cause:** Python's **R4** language guard (`backend/operations.py:resolve_new_playlist_languages`) returns `("unclear", [], True)` whenever a new-playlist message contains no English, Spanish, or Tamil signals, which instructs `search_catalog` to tell the agent to call `ask_user` instead of guessing a language. So Fix 1 + R4 worked together as specified ("either ask one short question... or proceed best-effort"), while the strict `evaluate.py` check only accepted `route == "create"`.
2. **`ho2-04` (`multi` only — `type: nothing`, `ops: ['add_songs', 'remove_songs', 'remove_songs']`):**
   - **What happened:** Curator found both `Blinding Lights` and `Hukum` in step 2, but Editor emitted `add_songs` followed by two `remove_songs` ops in step 3, yielding `+0 -0` (`"Nothing would change."`).
   - **Probable cause:** Because the open playlist was Spanish (`SETUPS["spanish"]`), Editor likely added the two requested non-Spanish songs and then mistakenly tried to remove them (or remove two songs to keep length/language), cancelling out its own `add_songs`. In `single`, `solo` emitted `['add_songs', 'change_language']` and succeeded.
   - **Stage A8 post-fix re-run (`ho2-04` is now a development case):** Added a guard in `backend/operations.py:apply_operations()` rejecting any `propose_changes` call where the same `song_id` is both added and removed, with a retry hint and regression test. Re-running `ho2-04` alone in `multi` still failed (`type: nothing`, 3 steps, `4.44s`), this time for a different reason: Curator filtered its explicit title lookups by the open playlist's language (`spanish`), returning `not in catalog: Blinding Lights` and `not in catalog: Hukum`. Recorded as a known issue for Phase B review without touching other behavior.
