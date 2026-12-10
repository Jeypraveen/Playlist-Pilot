"""Run the labelled messages against the real models (uses your quota).

python scripts/evaluate.py --mode both --delay 8
"""

import argparse
import json
import shutil
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

import _common

from backend import db
from backend.config import get_settings
from backend.llm import FallbackLLM, build_embedder, build_providers
from backend.operations import empty_state
from backend.repository import Repository
from backend.resolver import MusicBrainzClient
from backend.search import Searcher, sync_embeddings
from backend.services import PlaylistService

CASES = _common.ROOT / "data" / "eval_cases.json"
SETUPS = {
    "english": [
        "Blinding Lights",
        "Levitating",
        "Perfect",
        "Bad Guy",
        "Someone Like You",
        "Dreams",
        "Billie Jean",
        "Ocean Eyes",
    ],
    "spanish": [
        "Provenza",
        "Antología",
        "Gasolina",
        "Amorfoda",
        "Corazón Partío",
        "Suavemente",
        "Eres",
        "Rayando el Sol",
    ],
    "tamil": [
        "Vaseegara",
        "Munbe Vaa",
        "Hosanna",
        "Mustafa Mustafa",
        "Snehidhane",
        "Pachai Nirame",
        "Urvasi Urvasi",
        "Kadhaippoma",
    ],
}
SETUPS["duplicates"] = SETUPS["english"][:5] + SETUPS["english"][:2]
SETUPS["history"] = SETUPS["english"]
LEVEL = {"low": 0, "medium": 1, "high": 2}


def build_playlist(service: PlaylistService, setup: str) -> int | None:
    if setup == "none":
        return None
    by_title = {s["title"]: s["id"] for s in service.songs.values()}
    items = [{"song_id": by_title[t], "added_by": "mood", "reason": "setup"} for t in SETUPS[setup]]
    playlist_id = service.create_playlist("Setup")["id"]
    languages = [setup] if setup in ("english", "spanish", "tamil") else []
    state = {
        **empty_state("Setup"),
        "items": items,
        "brief": {"languages": languages, "moods": [], "description": ""},
    }
    with service.repo.transaction():
        service._commit(playlist_id, state, "Setup")
        if setup == "history":
            service._commit(playlist_id, {**state, "name": "Changed"}, "Renamed")
    return playlist_id


def snapshot(service: PlaylistService) -> list:
    return [
        (p["id"], p["name"], p["current_version"], service.repo.items(p["id"]))
        for p in service.repo.list_playlists(service.sid)
    ]


def route_of(result: dict, expected: str) -> str:
    kind = result["type"]
    if expected == "unknown":  # adding nothing and saying so is the right outcome
        told = any(e["result"].startswith("not in catalog") for e in result["log"])
        quiet = "add_songs" not in result["operations"] and kind in ("nothing", "edit")
        return "unknown" if told and quiet else kind
    return kind


def check(case: dict, result: dict, before: list, songs: dict) -> list[str]:
    """Return the list of failed expectations (empty means completed)."""
    expect, draft = case["expect"], result["draft"]
    failed = []
    if route_of(result, expect["route"]) != expect["route"]:
        failed.append("route")
    if expect.get("unknown"):
        if draft and draft["diff"]["added"]:
            failed.append("added a song for an unknown title")
        return failed
    if expect["route"] not in ("create", "edit"):
        return failed
    if not draft:
        return [*failed, "no preview"]
    items = draft["items"]
    rows = [songs[i["song_id"]] for i in items]
    for op in expect.get("ops", []):
        if op not in result["operations"]:
            failed.append(f"missing {op}")
    if "languages" in expect and not {r["language"] for r in rows} <= set(expect["languages"]):
        failed.append("wrong language")
    if "count" in expect and len(items) != expect["count"]:
        failed.append("wrong count")
    if "minutes" in expect and abs(draft["diff"]["seconds"][1] / 60 - expect["minutes"]) > 3:
        failed.append("wrong duration")
    if "name" in expect and draft["name"].casefold() != expect["name"].casefold():
        failed.append("wrong name")
    if "no_tempo" in expect and any(r["tempo"] == expect["no_tempo"] for r in rows):
        failed.append("tempo still present")
    if expect.get("no_duplicates") and len({i["song_id"] for i in items}) != len(items):
        failed.append("duplicates remain")
    if not set(expect.get("includes", [])) <= {r["title"] for r in rows}:
        failed.append("expected song missing")
    if expect.get("bass") == "up":
        old = [LEVEL[songs[i["song_id"]]["bass"]] for i in before[0][3]]
        new = [LEVEL[r["bass"]] for r in rows]
        if sum(new) / max(len(new), 1) <= sum(old) / max(len(old), 1):
            failed.append("bass not increased")
    return failed


def run_case(case: dict, llm, embedder, settings, template: str, mode: str) -> dict:
    with tempfile.TemporaryDirectory() as folder:
        path = str(Path(folder) / "eval.db")
        shutil.copy(template, path)
        conn = db.connect(path)
        try:
            repo = Repository(conn)
            sid = repo.create_session("eval")
            mb_client = (
                MusicBrainzClient(
                    repo,
                    user_agent=settings.musicbrainz_user_agent,
                    timeout_seconds=settings.musicbrainz_timeout_seconds,
                )
                if settings.resolver_mode == "hybrid"
                else None
            )
            service = PlaylistService(
                repo, Searcher(repo, embedder), settings, sid, llm, mb_client=mb_client
            )
            playlist_id = build_playlist(service, case["setup"])
            before = snapshot(service)
            started = time.perf_counter()
            result = service.chat(case["message"], playlist_id, mode=mode)
            seconds = time.perf_counter() - started
            failed = check(case, result, before, service.songs)
            added = result["draft"]["diff"]["added"] if result["draft"] else []
            draft_songs = (
                [
                    {
                        "title": service.songs[i["song_id"]]["title"],
                        "language": service.songs[i["song_id"]]["language"],
                    }
                    for i in result["draft"]["items"]
                ]
                if result["draft"]
                else []
            )
            return {
                "id": case["id"],
                "language": case["language"],
                "message": case["message"],
                "expected": case["expect"]["route"],
                "type": result["type"],
                "reply": result["reply"],
                "operations": result["operations"],
                "draft_songs": draft_songs,
                "resolution": result.get("resolution"),
                "routed": "route" not in failed,
                "completed": not failed,
                "failed": failed,
                "multi_task": len(case["expect"].get("ops", [])) > 1,
                "unknown_added": len(added) if case["expect"].get("unknown") else 0,
                "unapproved_change": snapshot(service) != before,
                "error": result["type"] == "error",
                "steps": result["steps"],
                "seconds": round(seconds, 2),
                "log": result["log"],
            }
        finally:
            conn.close()


def percent(rows: list[dict], key: str) -> str:
    if not rows:
        return "n/a"
    good = sum(r[key] for r in rows)
    return f"{good}/{len(rows)} ({100 * good / len(rows):.0f}%)"


def summarise(rows: list[dict]) -> dict:
    groups = {
        "all": rows,
        **{lang: [r for r in rows if r["language"] == lang] for lang in ("en", "es", "ta")},
    }
    return {
        "routing": {k: percent(v, "routed") for k, v in groups.items()},
        "completion": {k: percent(v, "completed") for k, v in groups.items()},
        "multi_task_completion": {
            k: percent([r for r in v if r["multi_task"]], "completed") for k, v in groups.items()
        },
        "unknown_songs_added": sum(r["unknown_added"] for r in rows),
        "unapproved_changes": sum(r["unapproved_change"] for r in rows),
        "ai_errors": sum(r["error"] for r in rows),
        "average_steps": round(sum(r["steps"] for r in rows) / max(len(rows), 1), 2),
        "average_seconds": round(sum(r["seconds"] for r in rows) / max(len(rows), 1), 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["multi", "single", "both"], default="both")
    parser.add_argument("--resolver-mode", choices=["catalog_only", "hybrid"], default=None)
    parser.add_argument("--delay", type=float, default=6.0, help="pause between cases (seconds)")
    parser.add_argument("--limit", type=int, help="only the first N cases")
    parser.add_argument("--cases", default=str(CASES), help="path to JSON case file")
    parser.add_argument("--out", default=str(_common.ROOT / "eval_results"))
    args = parser.parse_args()
    settings = get_settings()
    if args.resolver_mode:
        settings = settings.model_copy(update={"resolver_mode": args.resolver_mode})
    providers = build_providers(settings)
    if not providers:
        sys.exit("No API keys found. Put GEMINI_API_KEY and/or GROQ_API_KEY in .env.")
    embedder = build_embedder(settings)
    cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))[: args.limit]
    out = Path(args.out)
    out.mkdir(exist_ok=True)

    with tempfile.TemporaryDirectory() as folder:
        template = str(Path(folder) / "template.db")
        db.initialise(template)
        conn = db.connect(template)
        embeddings = "none (keyword search)"
        if embedder:
            try:
                sync_embeddings(Repository(conn), embedder)
                embeddings = embedder.model_id
            except Exception as exc:
                print(f"embeddings unavailable ({type(exc).__name__}); using keyword search")
                embedder = None
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        conn.close()
        for mode in ["multi", "single"] if args.mode == "both" else [args.mode]:
            llm = FallbackLLM(providers, settings.llm_retries)
            rows = []
            for case in cases:
                rows.append(run_case(case, llm, embedder, settings, template, mode))
                last = rows[-1]
                print(f"[{mode}] {last['id']} {'ok' if last['completed'] else last['failed']}")
                time.sleep(args.delay)
            report = {
                "mode": mode,
                "run_at": datetime.now(UTC).isoformat(timespec="seconds"),
                "models": {
                    "gemini": settings.gemini_model,
                    "groq": settings.groq_model,
                    "embeddings": embeddings,
                },
                "calls_by_provider": {p: llm.used.count(p) for p in set(llm.used)},
                "summary": summarise(rows),
                "cases": rows,
            }
            (out / f"eval_{mode}.json").write_text(
                json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
