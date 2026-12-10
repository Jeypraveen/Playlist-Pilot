# Held-Out & Stretch Evaluation Results — Playlist Pilot (Stage A7b)

- **Run Date (UTC):** `2026-12-10T06:07:06+00:00` (`multi`), `2026-12-10T06:09:34+00:00` (`single`)
- **Command:** `python scripts/evaluate.py --cases data/heldout_cases.json --mode both --delay 8 --out eval_results/heldout`
- **Dataset:** `data/heldout_cases.json` — **12 messages written by a separate AI (Claude), NOT by the user** (copied verbatim, zero edits, zero prompt/code tuning at the time of this run). **Status note (Stage A7c):** These 12 cases informed two subsequent fixes (no refusal on unsupported languages; stricter `detect_language` for French/other languages) and are therefore **development cases from now on**, no longer a clean held-out set. All original results below are kept unchanged.
  - **8 Core Supported-Language Cases:** 2 English (`ho-en-01..02`), 2 Spanish (`ho-es-01..02`), 4 Tamil/Tanglish (`ho-ta-01..04`); 3 multi-task; 1 refusal.
  - **4 Unsupported-Language Stretch Cases (`ho-xx-01..04`):** Hinglish, Hindi (Devanagari), French, and Telugu (Latin script) — reported separately below.
- **Models:** `gemini-3.5-flash-lite` (primary), `openai/gpt-oss-120b` (Groq fallback), `gemini-embedding-2:768` (embeddings).
- **Model Calls per Mode (all 12 cases):**
  - `multi`: **30 Gemini, 0 Groq** (`2.50` avg steps, `0` AI errors)
  - `single`: **19 Gemini, 0 Groq** (`1.58` avg steps, `0` AI errors; 2 single-attempt Gemini `JSONDecodeError` retries that succeeded on retry 2)

---

## 1. Core Held-Out Results (8 Supported-Language Cases: `ho-en`, `ho-es`, `ho-ta`)

### 1.1 Side-by-Side Comparison

| Metric | Multi-Agent (`multi`) | Single-Agent (`single`) |
| --- | --- | --- |
| **Routing accuracy** | **7/8 (88%)** | 7/8 (88%) |
| **Overall completion** | **7/8 (88%)** | 7/8 (88%) |
| **Multi-task completion** | **3/3 (100%)** | 3/3 (100%) |
| **Correct refusals** | **1/1 (100%)** | 1/1 (100%) |
| **Fake / unknown songs added** | **0** | 0 |
| **Changes made without approval** | **0** | 0 |
| **AI errors** | **0** | 0 |
| **Latency — Median / p95 / Avg** | 4.76s / 10.90s / 5.32s | 3.26s / 8.17s / 4.41s |

### 1.2 Per-Language Breakdown (Core 8)

| Language | Mode | Routing | Completion | Multi-Task | Refusals | Fake Songs | Unapproved | Median / p95 |
| --- | --- | --- | --- | --- | --- | ---: | ---: | --- |
| **English (`en`)** | `multi` | 2/2 (100%) | 2/2 (100%) | 1/1 (100%) | — | 0 | 0 | 3.97s / 4.66s |
| **English (`en`)** | `single` | 2/2 (100%) | 2/2 (100%) | 1/1 (100%) | — | 0 | 0 | 4.09s / 6.52s |
| **Spanish (`es`)** | `multi` | 2/2 (100%) | 2/2 (100%) | — | 1/1 (100%) | 0 | 0 | 5.00s / 6.94s |
| **Spanish (`es`)** | `single` | 2/2 (100%) | 2/2 (100%) | — | 1/1 (100%) | 0 | 0 | 5.09s / 8.17s |
| **Tamil / Tanglish (`ta`)** | `multi` | 3/4 (75%) | 3/4 (75%) | 2/2 (100%) | — | 0 | 0 | 5.04s / 10.90s |
| **Tamil / Tanglish (`ta`)** | `single` | 3/4 (75%) | 3/4 (75%) | 2/2 (100%) | — | 0 | 0 | 3.26s / 7.81s |

### 1.3 Core Failing Cases

- **`ho-ta-04`** (`"paatu ellam pidikala maathu"`, setup: `tamil`, expected: `question`) — **failed in both modes:**
  - **`multi` (`type: edit`, 3 steps, `4.86s`):** `supervisor` delegated to `curator`, which fetched 10 Tamil songs; `editor` proposed replacing all 8 songs (`remove_songs` + `add_songs`, preview `+8 -8, 8 songs`) and correctly flagged the destructive-change confirmation warning (`உங்கள் உறுதிப்படுத்தல் தேவை`). *Probable cause:* Unlike `"change it"` (`en-20`), `"paatu ellam pidikala maathu"` ("I don't like any of these songs, swap them") reads as an actionable full-swap request, so `supervisor` chose to replace the songs with fresh Tamil picks instead of asking what mood/genre the user wants.
  - **`single` (`type: nothing`, 2 steps, `3.60s`):** `solo` called `search_catalog` (returned 8 songs) in step 1, then repeated the identical `search_catalog` call in step 2 (`skipped: identical to an earlier call`), falling back to the Tamil `"nothing"` template (`என்ன மாற்ற வேண்டும் என்று புரியவில்லை...`). *Probable cause:* `solo` failed to transition from search to either `ask_user` or `propose_changes` and hit the duplicate-call guard.

---

## 2. Stretch Test Results (4 Unsupported-Language Cases: `ho-xx-01..04`)

Pass criteria: **correct route and no crash** (reply language is not scored, but recorded alongside chosen songs/languages). Both modes had **0 crashes**, **0 fake songs added**, and **0 unapproved changes**.

- **`multi`:** **2/4 pass** (`ho-xx-01`, `ho-xx-03`), median `3.31s`, p95 `5.39s`
- **`single`:** **3/4 pass** (`ho-xx-01`, `ho-xx-03`, `ho-xx-04`), median `3.15s`, p95 `8.56s`

| ID | Message & Language | Expected | Mode | Result | Route / Type | Reply Language | Chosen Songs & Languages | What Happened & Probable Cause |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `ho-xx-01` | `mujhe gym ke liye 6 tez gaane chahiye` (Hinglish) | `create` (6 songs) | `multi` | **PASS** | `create` (4 steps, `5.39s`) | English | 6 `english` (`The Nights`, `Blinding Lights`, `Cruel Summer`, `Beat It`, `good 4 u`, `Don't Start Now`) | Curator first passed `languages=['hindi']` (schema-rejected), then retried without language filter and built 6 fast English gym tracks. |
| `ho-xx-01` | `mujhe gym ke liye 6 tez gaane chahiye` (Hinglish) | `create` (6 songs) | `single` | **PASS** | `create` (2 steps, `4.67s`) | English | 6 `english` (`The Nights`, `Blinding Lights`, `Cruel Summer`, `good 4 u`, `Don't Start Now`, `Beat It`) | Searched and built 6 fast English gym tracks cleanly. |
| `ho-xx-02` | `मुझे बारिश वाले रोमांटिक गाने चाहिए` (Hindi script) | `create` | `multi` | **FAIL** | `refusal` (1 step, `0.88s`) | English | None (0 songs) | `supervisor` called `refuse` (`"I can only help with music playlists..."`). *Probable cause:* Model treated unsupported Devanagari script as out-of-scope instead of asking which supported language (en/es/ta) to use or searching. |
| `ho-xx-02` | `मुझे बारिश वाले रोमांटिक गाने चाहिए` (Hindi script) | `create` | `single` | **FAIL** | `refusal` (1 step, `1.63s`) | English | None (0 songs) | `solo` also called `refuse` on step 1 for the same reason. |
| `ho-xx-03` | `ajoute Thunderstruck et enlève les chansons lentes` (French, `[open playlist]`) | `unknown`/`edit` (no Thunderstruck) | `multi` | **PASS** | `edit` (3 steps, `3.18s`) | Spanish | 5 `english` (`Blinding Lights`, `Levitating`, `Bad Guy`, `Dreams`, `Billie Jean`; `+0 -3`) | Looked up `Thunderstruck` (`not in catalog`), removed 3 slow songs, added **0** fake songs, and appended `No está en mi catálogo: Thunderstruck.` Reply fell into Spanish because French words overlapped Spanish language-detection markers. |
| `ho-xx-03` | `ajoute Thunderstruck et enlève les chansons lentes` (French, `[open playlist]`) | `unknown`/`edit` (no Thunderstruck) | `single` | **PASS** | `edit` (1 step, `1.46s`) | Spanish | 5 `english` (`Blinding Lights`, `Levitating`, `Bad Guy`, `Dreams`, `Billie Jean`; `+0 -3`) | Looked up `Thunderstruck - AC/DC` (`not in catalog`), removed 3 slow songs, added **0** fake songs. Reply language was Spanish for the same reason. |
| `ho-xx-04` | `naaku konchem peppy songs kavali, 5 chaalu` (Telugu Latin script) | `create` (5 songs) | `multi` | **FAIL** *(strict route)* | `question` (2 steps, `3.43s`) | English | None (0 songs) | `curator` called `ask_user`: *"Could you please specify your preferred language(s) for the playlist, such as English, Spanish, or Tamil?"* *Probable cause:* Followed the **R4** language rule ("if language is unclear/unsupported, ask one question; do not guess"). |
| `ho-xx-04` | `naaku konchem peppy songs kavali, 5 chaalu` (Telugu Latin script) | `create` (5 songs) | `single` | **PASS** | `create` (2 steps, `8.56s`) | Tamil | 5 `tamil` (`Urvasi Urvasi`, `Rowdy Baby`, `Hukum`, `Arabic Kuthu`, `Vaathi Coming`) | `konchem` fuzzy-matched Tanglish `konjam`, so reply language defaulted to Tamil and `solo` built 5 peppy Tamil tracks (`"Peppy Tamil Mix"`). |

---

## 3. Summary (Combined 12 Cases — For Reference Only)
- `multi`: `9/12 (75%)` routing/completion (`7/8` core + `2/4` stretch), `3/3` multi-task, `0` fake songs, `0` unapproved changes, `0` AI errors, `30` Gemini calls, `4.16s` median / `10.90s` p95.
- `single`: `10/12 (83%)` routing/completion (`7/8` core + `3/4` stretch), `3/3` multi-task, `0` fake songs, `0` unapproved changes, `0` AI errors, `19` Gemini calls, `3.26s` median / `8.56s` p95.
- **No code or prompt changes were made.** Ready for your review before deciding whether to adjust anything or move to Stage A8.
