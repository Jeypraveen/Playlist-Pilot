# Stage R Redesign Evaluation Results (Phase 4)

- **Date (UTC):** `2026-12-10`
- **Branch:** `redesign`
- **Models:** `gemini-3.5-flash-lite` (primary), `openai/gpt-oss-120b` (Groq fallback), `gemini-embedding-2:768` (compact base64 `float32`), plus live MusicBrainz (`/ws/2/recording/`, <= 1 req/s, SQLite-cached).
- **Default Decision:** **`RESOLVER_MODE=catalog_only` stays the default.** Both modes achieved **0 fake songs** and **0 unapproved changes**, and `hybrid` achieved **12/12 (100%)** on Tamil, but `hybrid` scored lower overall completion (`40/50 = 80%`) than `catalog_only` (`48/50 = 96%`) due to upstream Gemini `503 ServerError` bursts triggering Groq `BadRequestError`/`RateLimitError` on larger 15–20 candidate prompts plus intermittent MusicBrainz `503` responses.

---

## 1. 10-Message Live Hybrid Check (`RESOLVER_MODE=hybrid`, `multi`)
Calls: `28` Gemini, `2` Groq. **Fake songs: 0 | Unapproved changes: 0.**

| ID | Lang | Message | Type | Songs | Exact | MB | Sub | Drop | Sec | Notes |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `h-01` | en | `rainy night drive, sad but not too slow, 6 songs` | `question` | 0 | 0 | 0 | 0 | 0 | 7.01s | Asked language preference after Gemini retries |
| `h-02` | en | `high energy English workout mix with heavy bass, 6 songs` | `create` | 6 | 0 | 6 | 0 | 0 | 23.28s | 6 new songs verified live on MB (`Stronger`, `Power`, `Turn Down for What`, `Level Up`, `Beast Mode`, `Animals`) |
| `h-03` | en | `add Purple Elephant Sunrise by The Zorblats` | `nothing` | 0 | 0 | 0 | 0 | 1 | 3.99s | Dropped unknown user-named song; 0 fake songs |
| `h-04` | es | `hazme una lista de fiesta en español de 6 canciones` | `error` | 0 | 0 | 0 | 0 | 0 | 7.32s | Upstream Gemini `ServerError` x2 + Groq `BadRequestError` |
| `h-05` | es | `add Hukum` *(open Spanish playlist)* | `edit` | 9 | 1 | 0 | 0 | 0 | 19.51s | **Phase 2 title-lookup fix verified:** added `Hukum` to Spanish playlist (`exact=1`) |
| `h-06` | es | `canciones románticas lentas en español, 5 canciones` | `create` | 5 | 1 | 0 | 5 | 0 | 10.93s | MB returned 503 -> degraded cleanly to catalog substitutions (reported in reply) |
| `h-07` | ta | `songs sung by Sid Sriram, 5 songs` | `create` | 5 | 1 | 0 | 4 | 0 | 8.04s | Matched `Kannaana Kanney` + `Kadhaippoma` via `singers` field; MB 503 degraded cleanly |
| `h-08` | ta | `songs sung by Bombay Jayashri in Tamil` | `create` | 10 | 0 | 0 | 0 | 0 | 3.18s | Used `search_catalog` -> found `Vaseegara` first via `singers` field |
| `h-09` | ta | `mazhai night drive ku sad songs venum, 5 songs` | `error` | 0 | 0 | 0 | 0 | 0 | 19.11s | Upstream Gemini `ServerError` x2 + Groq `BadRequestError` |
| `h-10` | ta | `மழை இரவுக்கு அமைதியான தமிழ் பாடல்கள் 5 வேண்டும்` | `create` | 5 | 1 | 2 | 2 | 0 | 16.84s | Verified 2 new Tamil songs live on MB (`Anbil Avan`, `Mun Paniya`) + `Nenjukkul Peidhidum` + 2 subs |

- **Tamil resolve rate (`live10`, `h-07` + `h-10`):** `exact=2`, `musicbrainz=2`, `substituted=6`, `dropped=0` (`4/10 = 40%` direct DB+MB before MB 503 degradation; `0` fake songs).

---

## 2. 50-Case Development Set (`multi`, `--delay 8`): Baseline vs `catalog_only` vs `hybrid`

| Metric | Phase 0 Baseline (`main`) | Redesign `catalog_only` (default) | Redesign `hybrid` (opt-in) |
| --- | --- | --- | --- |
| **Routing (all)** | 50/50 (100%) | **50/50 (100%)** | 41/50 (82%) |
| **Completion (all)** | 50/50 (100%) | **48/50 (96%)** | 40/50 (80%) |
| **English completion** | 20/20 (100%) | 19/20 (95%) | 16/20 (80%) |
| **Spanish completion** | 18/18 (100%) | 17/18 (94%) | 12/18 (67%) |
| **Tamil completion** | 12/12 (100%) | **12/12 (100%)** | **12/12 (100%)** |
| **Multi-task completion** | 8/8 (100%) | **8/8 (100%)** | **8/8 (100%)** |
| **Fake / unknown songs added** | 0 | **0** | **0** |
| **Unapproved changes** | 0 | **0** | **0** |
| **AI errors** | 0 | **0** | 7 |
| **Model calls** | 111 Gemini, 1 Groq | 114 Gemini, 3 Groq | 101 Gemini, 18 Groq |
| **Latency (med / p95 / avg)** | 1.82s / 4.03s / 2.07s | 3.92s / 14.76s / 5.63s | 4.02s / 25.30s / 7.69s |

- **`catalog_only` failures (2):** `en-04` (`wrong count`), `es-09` (`missing set_length` after Gemini `ServerError` x2 -> Groq fallback).
- **`hybrid` failures (10):** 7 upstream AI errors (`en-02`, `en-04`, `en-05`, `es-01`, `es-02`, `es-03`, `es-05` — Gemini `ServerError` x2 + Groq `BadRequestError`/`RateLimitError`), 2 `step_limit` (`en-03`, `es-16`), 1 `wrong count` (`es-09`).
- **50-case `hybrid` resolution totals:** `exact=14`, `musicbrainz=6`, `substituted=41`, `dropped=4`.
- **50-case `hybrid` Tamil resolve rate (reported separately):** `exact=5`, `musicbrainz=3`, `substituted=11`, `dropped=2` (`8/21 = 38%` direct DB+MB hits; **12/12 [100%]** Tamil completion).
