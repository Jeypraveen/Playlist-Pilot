"""Mock-only tests for Phase 3 hybrid resolution, MusicBrainz client, and grow_catalog helpers."""

import sys

from fastapi.testclient import TestClient

from backend import db
from backend.main import create_app
from backend.repository import Repository
from backend.resolver import MusicBrainzClient, match_musicbrainz_recording

from .conftest import ROOT_DIR, Client, FakeLLM, call, calls, delegate, make_settings

sys.path.insert(0, str(ROOT_DIR / "scripts"))
import grow_catalog  # noqa: E402


class FakeMB:
    """In-memory MusicBrainz double (no network)."""

    def __init__(self, responses: dict[str, dict | Exception]):
        self.responses = {k.lower(): v for k, v in responses.items()}
        self.calls: list[str] = []

    def search_recording(
        self, title, artist, singers=None, composer=None, film=None, language=None
    ):
        self.calls.append(title)
        val = self.responses.get(title.lower())
        if isinstance(val, Exception):
            raise val
        return val


def _hybrid_client(tmp_path, mb_client, max_lookups=8):
    llm = FakeLLM()
    settings = make_settings(tmp_path, resolver_mode="hybrid", musicbrainz_max_lookups=max_lookups)
    app = create_app(settings, llm=llm, use_real_ai=False, mb_client=mb_client)
    return app, llm


def test_hybrid_exact_tamil_singer_mb_insert_substitution_and_notes(tmp_path):
    mb = FakeMB(
        {
            "Kaavaalaa": {
                "mbid": "mb-kaavaalaa",
                "url": "https://musicbrainz.org/recording/mb-kaavaalaa",
                "title": "Kaavaalaa",
                "artist_credit": "Shilpa Rao & Anirudh Ravichander",
                "duration_sec": 190,
                "year": 2023,
                "era": "new",
                "mb_languages": ["tamil"],
                "release_title": "Jailer",
                "score": 95.0,
            },
            # Missing on MB -> should substitute from Tamil catalog and inform user in reply.
            "Unverified Tamil Track": None,
        }
    )
    app, llm = _hybrid_client(tmp_path, mb, max_lookups=2)
    with TestClient(app) as http:
        c = Client(http, llm)
        llm.script(
            delegate("curator"),
            calls(
                call(
                    "propose_candidates",
                    candidates=[
                        {
                            "title": "Vaseegara",
                            "artist": "Bombay Jayashri",  # singer match via song_index!
                            "language": "tamil",
                            "mood": "romantic",
                            "tempo": "slow",
                            "bass": "medium",
                            "vocals": "female",
                        },
                        {
                            "title": "Kaavaalaa",
                            "artist": "Anirudh Ravichander",
                            "singers": "Shilpa Rao, Anirudh Ravichander",
                            "composer": "Anirudh Ravichander",
                            "film": "Jailer",
                            "language": "tamil",
                            "mood": "party,energetic",
                            "tempo": "fast",
                            "bass": "high",
                            "vocals": "duet",
                        },
                        {
                            "title": "Unverified Tamil Track",
                            "artist": "Unknown",
                            "language": "tamil",
                            "mood": "romantic",
                            "tempo": "slow",
                            "bass": "low",
                            "vocals": "male",
                        },
                    ],
                    languages=["tamil"],
                    query="tamil romantic and party",
                )
            ),
            lambda d: calls(
                call(
                    "propose_changes",
                    new_playlist=True,
                    brief={"languages": ["tamil"], "moods": ["romantic"], "description": "mix"},
                    ops=[
                        {"op": "rename", "name": "Tamil Hybrid"},
                        {
                            "op": "add_songs",
                            "songs": [
                                {"song_id": s["id"], "reason": "matched"}
                                for s in d["observations"][-1]["result"]["songs"]
                            ],
                        },
                        {"op": "set_length", "count": 3},
                    ],
                )
            ),
        )
        res = c.chat("3 tamil songs")
        assert res["type"] == "create"
        assert res["resolution"]["exact"] == 1
        assert res["resolution"]["musicbrainz"] == 1
        assert res["resolution"]["substituted"] == 1
        assert res["resolution"]["dropped"] == 0
        # Reply must tell the user which song was substituted.
        assert "Substituted from catalog: Unverified Tamil Track ->" in res["reply"]
        # Vaseegara matched locally without hitting MB.
        assert "Vaseegara" not in mb.calls and "Kaavaalaa" in mb.calls
        # Newly inserted MB song has source='musicbrainz', estimated=1, real duration.
        items = {i["title"]: i for i in res["draft"]["items"]}
        assert "Vaseegara" in items and "Kaavaalaa" in items
        assert items["Kaavaalaa"]["source"] == "musicbrainz"
        assert items["Kaavaalaa"]["estimated"] == 1
        assert items["Kaavaalaa"]["duration_sec"] == 190


def test_hybrid_never_substitutes_unknown_user_named_song_and_degrades_on_mb_error(tmp_path):
    mb = FakeMB({"Purple Elephant Sunrise": RuntimeError("timeout")})
    app, llm = _hybrid_client(tmp_path, mb, max_lookups=4)
    with TestClient(app) as http:
        c = Client(http, llm)
        pid = c.make_playlist(4, "english")["id"]
        llm.script(
            delegate("curator"),
            calls(
                call(
                    "propose_candidates",
                    candidates=[
                        {
                            "title": "Purple Elephant Sunrise",
                            "artist": "The Zorblats",
                            "language": "english",
                            "requested_by_user": True,
                        }
                    ],
                )
            ),
            calls(),  # Editor returns empty calls when only requested song was missing
        )
        res = c.chat("add Purple Elephant Sunrise by The Zorblats", pid)
        assert res["type"] == "nothing" and res["draft"] is None
        assert "Purple Elephant Sunrise" in res["reply"]
        assert res["resolution"]["mb_degraded"] is True
        assert res["resolution"]["dropped"] == 1
        assert any(e["result"].startswith("not in catalog") for e in res["log"])


def test_musicbrainz_client_caches_in_sqlite_and_enforces_matching_rules(tmp_path):
    path = str(tmp_path / "mb.db")
    db.initialise(path)
    conn = db.connect(path)
    try:
        repo = Repository(conn)
        http_calls = 0

        def fake_get(url, params, headers):
            nonlocal http_calls
            http_calls += 1
            assert "PlaylistPilot/" in headers["User-Agent"]
            return {
                "recordings": [
                    # Missing length -> rejected
                    {
                        "id": "no-len",
                        "title": "Thunderstruck",
                        "artist-credit": [{"name": "AC/DC"}],
                    },
                    # Karaoke junk -> rejected
                    {
                        "id": "junk",
                        "title": "Thunderstruck (Karaoke Version)",
                        "length": 290000,
                        "artist-credit": [{"name": "AC/DC"}],
                    },
                    # Good match
                    {
                        "id": "good-1",
                        "title": "Thunderstruck",
                        "length": 292000,
                        "first-release-date": "1990-09-10",
                        "artist-credit": [{"name": "AC/DC"}],
                        "releases": [
                            {"title": "The Razors Edge", "text-representation": {"language": "eng"}}
                        ],
                    },
                ]
            }

        client = MusicBrainzClient(repo, min_interval=0.0, http_get=fake_get)
        m1 = client.search_recording("Thunderstruck", "AC/DC", language="english")
        m2 = client.search_recording("Thunderstruck", "AC/DC", language="english")
        assert m1 is not None and m1["mbid"] == "good-1" and m1["duration_sec"] == 292
        assert m1["year"] == 1990 and m1["era"] == "mid"
        assert m2 == m1 and http_calls == 1  # second call served from SQLite cache!

        # Conflicting language -> dropped.
        bad_lang = match_musicbrainz_recording(
            [
                {
                    "id": "es-1",
                    "title": "Lied",
                    "length": 210000,
                    "artist-credit": [{"name": "Singer"}],
                    "releases": [{"title": "Album", "text-representation": {"language": "spa"}}],
                }
            ],
            "Lied",
            "Singer",
            language="german",
        )
        assert bad_lang is None
    finally:
        conn.close()


def test_grow_catalog_dedup_and_report_helpers(tmp_path):
    from collections import Counter

    assert grow_catalog.dedup_key("Yellow (2011 Remastered)", "Coldplay") == grow_catalog.dedup_key(
        "Yellow", "Coldplay"
    )
    mb = FakeMB(
        {
            "Nenjodu Cherthu": {
                "mbid": "mb-1",
                "url": "https://musicbrainz.org/recording/mb-1",
                "title": "Nenjodu Cherthu",
                "artist_credit": "Aalap Raju",
                "duration_sec": 270,
                "year": 2012,
                "era": "new",
                "mb_languages": ["malayalam"],
                "release_title": "Yuvvh",
                "score": 96.0,
            }
        }
    )
    drops = Counter()
    existing = set()
    rows = grow_catalog.verify_and_collect(
        [
            {"title": "Nenjodu Cherthu", "artist": "Aalap Raju", "language": "malayalam"},
            {"title": "Nenjodu Cherthu", "artist": "Aalap Raju", "language": "malayalam"},
            {"title": "Fake Song", "artist": "Nobody", "language": "malayalam"},
        ],
        "malayalam",
        "new",
        mb,
        existing,
        drops,
        max_accept=5,
    )
    assert len(rows) == 1 and rows[0]["source"] == "musicbrainz" and rows[0]["estimated"] == 1
    assert drops["duplicate_pre_mb"] == 1 and drops["no_mb_match_or_lang_conflict"] == 1

    out_dir = tmp_path / "growth"
    grow_catalog._write_jsonl(out_dir / "malayalam.jsonl", rows)
    report = tmp_path / "GROWTH_REPORT.md"
    cand_md = tmp_path / "GROW_CANDIDATES.md"
    sample = grow_catalog.write_reports(
        out_dir, report, cand_md, {"malayalam": {"target": 5, "proposed": 3, "drops": dict(drops)}}
    )
    assert len(sample) == 1 and "https://musicbrainz.org/recording/mb-1" in report.read_text(
        encoding="utf-8"
    )
