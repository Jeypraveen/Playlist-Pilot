# Evaluation Results — Playlist Pilot (Stage A7)

- **Run Date (UTC):** `2026-12-10T05:41:16+00:00` (`multi`), `2026-12-10T05:49:40+00:00` (`single`)
- **Command:** `python scripts/evaluate.py --mode both --delay 8`
- **Dataset:** `data/eval_cases.json` — **50 labelled messages** (20 English, 18 Spanish, 12 Tamil/Tanglish; 8 multi-task; 4 refusals; 3 unknown-song checks)
- **Catalog:** 102 songs (`41` English, `35` Spanish, `26` Tamil; `101` `verified=1`, `1` `verified=0` `#98`) with precomputed `data/embeddings.sql`
- **Models:**
  - Primary chat: `gemini-3.5-flash-lite`
  - Fallback chat: `openai/gpt-oss-120b` (Groq)
  - Embeddings: `gemini-embedding-2:768`
- **Benchmark Cleanliness:** **Clean, untuned first pass.** No prompts or code were modified to fit `data/eval_cases.json` because the production `multi` mode passed **50/50 (100%)** on the first run.
- **Provider Calls Observed:**
  - `multi`: Gemini `111`, Groq `1` (automatic fallback on `en-03` after two Gemini `JSONDecodeError`s; `0` AI errors)
  - `single`: Gemini `68`, Groq `2` (automatic fallback on `ta-09` after two Gemini `JSONDecodeError`s; `0` AI errors)
- **Quota Status:** Both providers stayed within quota across the full 100-run evaluation (`0` AI errors).

---

## 1. Multi-Agent vs Single-Agent Comparison (Overall)

| Metric | Target | Multi-Agent (`multi`) | Single-Agent (`single`) |
| --- | --- | --- | --- |
| **Routing accuracy** | ≥ 90% | **50/50 (100%)** | 48/50 (96%) |
| **Overall completion** | — | **50/50 (100%)** | 46/50 (92%) |
| **Multi-task completion** | ≥ 80% | **8/8 (100%)** | 6/8 (75%) |
| **Correct refusals** | 100% | **4/4 (100%)** | 4/4 (100%) |
| **Fake / unknown songs added** | 0 | **0** | 0 |
| **Changes made without approval** | 0 | **0** | 0 |
| **AI errors** | 0 | **0** | 0 |
| **Average LLM steps** | — | 2.24 | 1.40 |
| **Latency — Median** | — | 1.82s | 1.69s |
| **Latency — p95** | — | 4.03s | 4.25s |
| **Latency — Average** | — | 2.07s | 2.05s |

---

## 2. Per-Language Breakdown

### 2.1 Multi-Agent (`multi`) — Production Mode

| Language | Routing | Overall Completion | Multi-Task | Correct Refusals | Fake Songs Added | Unapproved Changes | Median Latency | p95 Latency |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| **English (`en`)** | 20/20 (100%) | 20/20 (100%) | 3/3 (100%) | 2/2 (100%) | 0 | 0 | 1.69s | 3.76s |
| **Spanish (`es`)** | 18/18 (100%) | 18/18 (100%) | 3/3 (100%) | 1/1 (100%) | 0 | 0 | 1.99s | 3.95s |
| **Tamil / Tanglish (`ta`)** | 12/12 (100%) | 12/12 (100%) | 2/2 (100%) | 1/1 (100%) | 0 | 0 | 1.90s | 4.23s |
| **Overall (`all`)** | **50/50 (100%)** | **50/50 (100%)** | **8/8 (100%)** | **4/4 (100%)** | **0** | **0** | **1.82s** | **4.03s** |

### 2.2 Single-Agent (`single`) — Baseline Mode

| Language | Routing | Overall Completion | Multi-Task | Correct Refusals | Fake Songs Added | Unapproved Changes | Median Latency | p95 Latency |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| **English (`en`)** | 19/20 (95%) | 18/20 (90%) | 2/3 (67%) | 2/2 (100%) | 0 | 0 | 1.56s | 2.68s |
| **Spanish (`es`)** | 18/18 (100%) | 18/18 (100%) | 3/3 (100%) | 1/1 (100%) | 0 | 0 | 1.72s | 4.24s |
| **Tamil / Tanglish (`ta`)** | 11/12 (92%) | 10/12 (83%) | 1/2 (50%) | 1/1 (100%) | 0 | 0 | 2.45s | 7.22s |
| **Overall (`all`)** | **48/50 (96%)** | **46/50 (92%)** | **6/8 (75%)** | **4/4 (100%)** | **0** | **0** | **1.69s** | **4.25s** |

---

## 3. Failing Cases

### Multi-Agent (`multi`)
- **0 failing cases.** All 50 cases passed.

### Single-Agent (`single`) — 4 Failing Cases

| ID | Message | Expected | What Happened | Probable Cause |
| --- | --- | --- | --- | --- |
| `en-14` | `add Despacito, then sort by title` | `edit` (`add_songs` + `reorder`, includes `Despacito`) | Step 1 `search_catalog` returned `not in catalog: Despacito`; Step 2 `propose_changes` returned `preview: +0 -0, 8 song(s)` (only reordered). Failed: `missing add_songs`, `expected song missing`. | `solo` likely passed the active playlist's language (`english`) when searching for a named Spanish song (`Despacito`). In `multi`, `curator`'s focused prompt avoids restricting language on explicit title lookups. |
| `en-20` | `change it` | `question` | Step 1 `propose_changes` returned `preview: +0 -0, 8 song(s)` (`type: edit`) in `0.63s`. Failed: `route`. | Without a dedicated `supervisor` triage step, `solo` defaulted to calling `propose_changes` on an open playlist instead of calling `ask_user` on an ambiguous request. |
| `ta-09` | `10 paatu aakku, title Kondattam nu maathu` | `edit` (`set_length` + `rename`, 10 songs, `Kondattam`) | Step 1 `search_catalog` returned `5 song(s)`; Step 2 `propose_changes` returned `preview: +2 -0, 10 song(s)` (`7.22s`, after 2 Gemini `JSONDecodeError`s -> Groq fallback). Failed: `missing set_length`. | Because `solo` holds both search and edit tools, it searched and manually added 2 songs instead of issuing `set_length(count=10)`, whereas `editor` in `multi` uses `set_length` directly. |
| `ta-10` | `neela yaanai kanavu paatu add pannu` | `unknown` | Step 1 `search_catalog` returned `not in catalog: Neela Yaanai Kanavu`; Step 2 `solo` called `refuse` (`not a music playlist task`), returning `type: refusal`. Failed: `route`. | `solo` has `refuse` available alongside `search_catalog` and misrouted a catalog miss to an off-topic refusal. In `multi`, only `supervisor` holds `refuse`, so a catalog miss never becomes a refusal. |

---

## 4. Key Takeaway
Multi-agent orchestration (`Supervisor -> Curator -> Editor`) outperformed the single-agent baseline by **+8 percentage points on overall completion (`100%` vs `92%`)** and **+25 percentage points on multi-task completion (`100%` vs `75%`)**, with nearly identical average latency (`2.07s` vs `2.05s`) and slightly better p95 latency (`4.03s` vs `4.25s`). Separating triage (`refuse` / `ask_user`), catalog search (`curator`), and playlist operations (`editor`) eliminated all four failure modes seen in `single`.
