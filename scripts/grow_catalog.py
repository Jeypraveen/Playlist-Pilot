"""Offline catalog growth pipeline: Gemini proposes -> MusicBrainz verifies -> batch tag estimate.

Writes reviewable candidates to data/growth_candidates/<lang>.jsonl, data/GROWTH_REPORT.md, and
data/GROW_CANDIDATES.md. NEVER modifies data/seed.sql automatically.
Resumable and checkpointed; paced for Gemini free-tier limits and MusicBrainz <= 1 req/s.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import _common

from backend import db
from backend.config import get_settings
from backend.languages import CatalogLanguage, era_for_year, has_non_ascii_letters, to_latin
from backend.llm import FallbackLLM, build_providers
from backend.repository import Repository
from backend.resolver import MusicBrainzClient
from backend.search import base_title, primary_artist

DEFAULT_TARGETS: dict[CatalogLanguage, int] = {
    "english": 400,
    "tamil": 350,
    "hindi": 300,
    "spanish": 300,
    "malayalam": 200,
    "arabic": 150,
    "german": 150,
}
ERA_WEIGHTS: dict[str, float] = {"old": 0.25, "mid": 0.35, "new": 0.40}
ERA_RANGES: dict[str, str] = {
    "old": "before 1990 (1960-1989)",
    "mid": "1990-2009",
    "new": "2010-2025",
}
MOOD_BUCKETS: tuple[str, ...] = (
    "happy,energetic",
    "sad,nostalgic",
    "romantic,dreamy",
    "chill",
    "party,energetic",
)
VALID_MOODS = {
    "happy",
    "sad",
    "chill",
    "energetic",
    "romantic",
    "angry",
    "nostalgic",
    "dreamy",
    "party",
}
VALID_TEMPOS = {"slow", "medium", "fast"}
VALID_BASS = {"low", "medium", "high"}
VALID_VOCALS = {"male", "female", "duet", "group", "instrumental"}

PROPOSE_SYSTEM = """You are a music catalog researcher. Return ONLY valid JSON:
{"songs": [{"title": "...", "artist": "...", "singers": "...", "composer": null, "film": null,
"year": 2005, "language": "tamil"}]}
Rules:
- Only REAL, well-documented songs that exist on MusicBrainz. Never invent songs.
- Include a mix of iconic classics AND mid-popular tracks (not only the top 10 hits).
- Avoid live recordings, remasters, covers, karaoke, or medleys.
- For Indian film songs (Tamil, Hindi, Malayalam), put the music composer in "composer", playback
  singer(s) in "singers", film name in "film", and composer in "artist".
- For non-film songs, put the performing artist/band in "artist" and lead vocalist(s) in "singers".
- Every song must match the requested language and release era."""

ESTIMATE_SYSTEM = """You estimate subjective audio tags for verified songs. Return ONLY valid JSON:
{"tags": [{"key": "0", "mood": "romantic,dreamy", "tempo": "slow", "bass": "low",
"vocals": "duet", "description": "Short 8-14 word description of the song sound/vibe."}]}
Allowed values:
- mood: 1-3 comma-separated values from happy, sad, chill, energetic, romantic, angry, nostalgic,
  dreamy, party.
- tempo: slow | medium | fast
- bass: low | medium | high
- vocals: male | female | duet | group | instrumental
- description: concise English phrase, NO song lyrics."""


def dedup_key(title: str, artist: str) -> str:
    t = re.sub(
        r"\b(remaster(?:ed)?|live|version|edit|radio|single|acoustic|demo)\b", "", base_title(title)
    )
    t = " ".join(t.split())
    a = primary_artist(to_latin(artist) if has_non_ascii_letters(artist) else artist).lower()
    a = re.sub(r"[^a-z0-9]+", " ", a).strip()
    return f"{t}|{a}"


def clean_moods(raw: str) -> str:
    tags = [
        t.strip().lower() for t in str(raw or "").split(",") if t.strip().lower() in VALID_MOODS
    ]
    return ",".join(dict.fromkeys(tags[:3])) or "chill"


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def _append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
    path.write_text((text + "\n") if text else "", encoding="utf-8")


def propose_batch(
    llm: FallbackLLM,
    language: str,
    era: str,
    mood_hint: str,
    count: int,
    exclude_titles: list[str],
) -> list[dict[str, Any]]:
    prompt = json.dumps(
        {
            "language": language,
            "era": era,
            "years": ERA_RANGES[era],
            "mood_focus": mood_hint,
            "count": count,
            "avoid_titles": exclude_titles[-60:],
        },
        ensure_ascii=False,
    )
    reply = llm.generate(PROPOSE_SYSTEM, prompt)
    songs = reply.get("songs") or []
    return [s for s in songs if isinstance(s, dict) and s.get("title") and s.get("artist")]


def estimate_tags_batch(llm: FallbackLLM, songs: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    items = [
        {
            "key": str(idx),
            "title": s["title"],
            "artist": s["artist"],
            "singers": s.get("singers"),
            "film": s.get("film"),
            "year": s.get("year"),
            "language": s["language"],
        }
        for idx, s in enumerate(songs)
    ]
    reply = llm.generate(ESTIMATE_SYSTEM, json.dumps({"songs": items}, ensure_ascii=False))
    out: dict[str, dict[str, Any]] = {}
    for entry in reply.get("tags") or []:
        if not isinstance(entry, dict) or "key" not in entry:
            continue
        tempo = str(entry.get("tempo", "medium")).lower()
        bass = str(entry.get("bass", "medium")).lower()
        vocals = str(entry.get("vocals", "male")).lower()
        out[str(entry["key"])] = {
            "mood": clean_moods(entry.get("mood", "chill")),
            "tempo": tempo if tempo in VALID_TEMPOS else "medium",
            "bass": bass if bass in VALID_BASS else "medium",
            "vocals": vocals if vocals in VALID_VOCALS else "male",
            "description": " ".join(str(entry.get("description") or "").split())[:200],
        }
    return out


def verify_and_collect(
    raw_candidates: list[dict[str, Any]],
    language: CatalogLanguage,
    target_era: str | None,
    mb_client: MusicBrainzClient,
    existing_keys: set[str],
    drop_reasons: Counter,
    max_accept: int,
) -> list[dict[str, Any]]:
    accepted: list[dict[str, Any]] = []
    for cand in raw_candidates:
        if len(accepted) >= max_accept:
            break
        title = str(cand.get("title") or "").strip()
        artist = str(cand.get("artist") or "").strip()
        singers = (str(cand.get("singers") or "").strip()) or None
        composer = (str(cand.get("composer") or "").strip()) or None
        film = (str(cand.get("film") or "").strip()) or None
        cand_lang = str(cand.get("language") or language).strip().lower()
        if not title or not artist:
            drop_reasons["missing_fields"] += 1
            continue
        if cand_lang != language:
            drop_reasons["wrong_language_proposal"] += 1
            continue
        dkey = dedup_key(title, artist)
        if dkey in existing_keys:
            drop_reasons["duplicate_pre_mb"] += 1
            continue
        try:
            mb = mb_client.search_recording(
                title=title,
                artist=artist,
                singers=singers,
                composer=composer,
                film=film,
                language=language,
            )
        except Exception as exc:
            drop_reasons[f"mb_error:{type(exc).__name__}"] += 1
            continue
        if not mb:
            drop_reasons["no_mb_match_or_lang_conflict"] += 1
            continue

        year = mb.get("year") or (cand.get("year") if isinstance(cand.get("year"), int) else None)
        if year is not None and not (1900 <= year <= 2100):
            year = None
        era = era_for_year(year) or target_era
        final_title = mb["title"]
        final_artist = (
            composer
            if language in ("tamil", "hindi", "malayalam") and composer
            else (mb["artist_credit"] or artist)
        )
        post_key = dedup_key(final_title, final_artist)
        if post_key in existing_keys:
            drop_reasons["duplicate_post_mb"] += 1
            continue
        existing_keys.add(dkey)
        existing_keys.add(post_key)
        accepted.append(
            {
                "title": final_title[:200],
                "artist": final_artist[:200],
                "singers": (singers or mb["artist_credit"] or final_artist)[:300],
                "composer": composer[:200] if composer else None,
                "film": (
                    film
                    or (
                        mb.get("release_title")
                        if language in ("tamil", "hindi", "malayalam")
                        else None
                    )
                ),
                "year": year,
                "era": era,
                "title_latin": to_latin(final_title)
                if has_non_ascii_letters(final_title)
                else None,
                "artist_latin": to_latin(final_artist)
                if has_non_ascii_letters(final_artist)
                else None,
                "language": language,
                "duration_sec": mb["duration_sec"],
                "source": "musicbrainz",
                "added_source": "musicbrainz",
                "verified": 1,
                "estimated": 1,
                "mbid": mb["mbid"],
                "mb_url": mb["url"],
                "mb_score": mb["score"],
            }
        )
    return accepted


def write_reports(
    out_dir: Path,
    report_path: Path,
    candidates_md_path: Path,
    stats_by_lang: dict[str, dict[str, Any]],
    sample_size: int = 60,
    seed: int = 42,
) -> list[dict[str, Any]]:
    all_rows: list[dict[str, Any]] = []
    for lang in sorted(stats_by_lang):
        all_rows.extend(_load_jsonl(out_dir / f"{lang}.jsonl"))

    rng = random.Random(seed)
    sample = rng.sample(all_rows, min(sample_size, len(all_rows)))

    lines = [
        "# Catalog Growth Candidate Report (Stage D)",
        "",
        "**Status:** Candidates written to `data/growth_candidates/<lang>.jsonl` ONLY. "
        "`data/seed.sql` has **NOT** been modified. Awaiting user review of the sample below.",
        "",
        "## 1. Counts per Language & Era",
        "",
        "| Language | Target | Verified | Old (<1990) | Mid (1990-2009) | "
        "New (>=2010) | Unknown Era | Proposed | Match Rate |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    total_verified = total_proposed = 0
    all_drops: Counter = Counter()
    for lang, st in stats_by_lang.items():
        rows = _load_jsonl(out_dir / f"{lang}.jsonl")
        eras = Counter(r.get("era") or "unknown" for r in rows)
        prop = st.get("proposed", 0)
        rate = f"{100 * len(rows) / prop:.0f}%" if prop else "n/a"
        total_verified += len(rows)
        total_proposed += prop
        all_drops.update(st.get("drops") or {})
        lines.append(
            f"| {lang} | {st.get('target', 0)} | {len(rows)} | {eras['old']} | {eras['mid']} | "
            f"{eras['new']} | {eras['unknown']} | {prop} | {rate} |"
        )
    overall_rate = f"{100 * total_verified / total_proposed:.0f}%" if total_proposed else "n/a"
    lines.append(
        f"| **Total** | **{sum(s.get('target', 0) for s in stats_by_lang.values())}** | "
        f"**{total_verified}** | — | — | — | — | **{total_proposed}** | **{overall_rate}** |"
    )

    lines += ["", "## 2. Drop Reasons", ""]
    for reason, count in all_drops.most_common():
        lines.append(f"- `{reason}`: {count}")

    lines += [
        "",
        f"## 3. Random Sample for User Review ({len(sample)} songs)",
        "",
        "| # | Language | Title | Artist | Singers | Year / Era | Length | MusicBrainz |",
        "| ---: | --- | --- | --- | --- | --- | ---: | --- |",
    ]
    for idx, r in enumerate(sample, 1):
        dur = f"{r['duration_sec'] // 60}:{r['duration_sec'] % 60:02d}"
        yr = f"{r.get('year') or '?'} ({r.get('era') or '?'})"
        mb_link = f"[MB]({r['mb_url']})" if r.get("mb_url") else "—"
        lines.append(
            f"| {idx} | {r['language']} | {r['title']} | {r['artist']} | "
            f"{r.get('singers') or '—'} | {yr} | {dur} | {mb_link} |"
        )

    report_text = "\n".join(lines) + "\n"
    report_path.write_text(report_text, encoding="utf-8")
    candidates_md_path.write_text(report_text, encoding="utf-8")
    return sample


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--languages", default=",".join(DEFAULT_TARGETS.keys()))
    parser.add_argument("--scale", type=float, default=1.0, help="multiply per-language targets")
    parser.add_argument("--oversample", type=float, default=1.5)
    parser.add_argument("--gemini-delay", type=float, default=6.0)
    parser.add_argument("--out-dir", default=str(_common.ROOT / "data" / "growth_candidates"))
    parser.add_argument("--report", default=str(_common.ROOT / "data" / "GROWTH_REPORT.md"))
    parser.add_argument(
        "--candidates-md", default=str(_common.ROOT / "data" / "GROW_CANDIDATES.md")
    )
    parser.add_argument("--sample-size", type=int, default=60)
    args = parser.parse_args()

    settings = get_settings()
    providers = build_providers(settings)
    if not providers:
        sys.exit("Set GEMINI_API_KEY (and optionally GROQ_API_KEY) in .env first.")
    llm = FallbackLLM(providers, settings.llm_retries)

    db.initialise(settings.database_path)
    conn = db.connect(settings.database_path)
    repo = Repository(conn)
    mb_client = MusicBrainzClient(
        repo,
        user_agent=settings.musicbrainz_user_agent,
        timeout_seconds=settings.musicbrainz_timeout_seconds,
    )

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    state_file = out_dir / "_progress.json"
    progress = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}

    existing_keys = {dedup_key(s["title"], s["artist"]) for s in repo.all_songs()}
    selected_langs = [x.strip().lower() for x in args.languages.split(",") if x.strip()]

    try:
        for lang in selected_langs:
            if lang not in DEFAULT_TARGETS:
                continue
            target = max(1, int(round(DEFAULT_TARGETS[lang] * args.scale)))
            lang_path = out_dir / f"{lang}.jsonl"
            verified_rows = _load_jsonl(lang_path)
            for r in verified_rows:
                existing_keys.add(dedup_key(r["title"], r["artist"]))

            lang_state = progress.setdefault(lang, {"target": target, "proposed": 0, "drops": {}})
            lang_state["target"] = target
            drops = Counter(lang_state.get("drops") or {})

            # Step 1 & 2: propose per era x mood and verify on MusicBrainz until target met
            for era, weight in ERA_WEIGHTS.items():
                era_target = max(1, int(round(target * weight)))
                have_era = sum(1 for r in verified_rows if r.get("era") == era)
                if have_era >= era_target:
                    continue
                needed_raw = max(5, int((era_target - have_era) * args.oversample))
                per_mood = max(5, (needed_raw + len(MOOD_BUCKETS) - 1) // len(MOOD_BUCKETS))
                for mood_hint in MOOD_BUCKETS:
                    if sum(1 for r in verified_rows if r.get("era") == era) >= era_target:
                        break
                    batch_n = min(30, per_mood)
                    exclude = [r["title"] for r in verified_rows[-50:]]
                    try:
                        proposed = propose_batch(llm, lang, era, mood_hint, batch_n, exclude)
                    except Exception as exc:
                        print(f"[{lang}/{era}] propose failed: {type(exc).__name__}", flush=True)
                        break
                    lang_state["proposed"] = lang_state.get("proposed", 0) + len(proposed)
                    remaining = era_target - sum(1 for r in verified_rows if r.get("era") == era)
                    added = verify_and_collect(
                        proposed, lang, era, mb_client, existing_keys, drops, remaining
                    )
                    for row in added:
                        _append_jsonl(lang_path, row)
                        verified_rows.append(row)
                    lang_state["drops"] = dict(drops)
                    state_file.write_text(json.dumps(progress, indent=2), encoding="utf-8")
                    print(
                        f"[{lang}/{era}/{mood_hint}] +{len(added)} verified "
                        f"(total {lang}={len(verified_rows)}/{target})",
                        flush=True,
                    )
                    time.sleep(args.gemini_delay)

            # Step 3: batch estimate tempo/bass/mood/vocals/description for untagged rows
            untagged_idx = [i for i, r in enumerate(verified_rows) if not r.get("mood")]
            for start in range(0, len(untagged_idx), 25):
                idxs = untagged_idx[start : start + 25]
                chunk = [verified_rows[i] for i in idxs]
                try:
                    tags = estimate_tags_batch(llm, chunk)
                except Exception as exc:
                    print(f"[{lang}] tag estimate failed: {type(exc).__name__}", flush=True)
                    break
                for pos, row_idx in enumerate(idxs):
                    t = tags.get(str(pos)) or {
                        "mood": "chill",
                        "tempo": "medium",
                        "bass": "medium",
                        "vocals": "male",
                        "description": f"{lang} song by {verified_rows[row_idx]['artist']}.",
                    }
                    verified_rows[row_idx].update(t)
                _write_jsonl(lang_path, verified_rows)
                time.sleep(args.gemini_delay)

        write_reports(
            out_dir,
            Path(args.report),
            Path(args.candidates_md),
            progress,
            sample_size=args.sample_size,
        )
        print(f"Wrote {args.report} and {args.candidates_md}. seed.sql untouched.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
