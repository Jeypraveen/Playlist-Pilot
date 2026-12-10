"""Fallback, bad input, limits, admin, database and secrets."""

import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.llm import FallbackLLM, LimitError, LLMError
from backend.main import create_app
from backend.models import SearchArgs
from backend.repository import Repository
from backend.search import Profile, Searcher, sync_embeddings, title_score

from .conftest import Client, call, calls, make_settings


class Provider:
    def __init__(self, name, *replies):
        self.name, self.replies, self.calls = name, list(replies), 0

    def complete(self, system, user):
        self.calls += 1
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def test_retry_then_fallback():
    gemini = Provider("gemini", TimeoutError(), "not json")
    groq = Provider("groq", '```json\n{"calls": []}\n```')
    llm = FallbackLLM([gemini, groq], retries=1)
    assert llm.generate("s", "u") == {"calls": []}
    assert gemini.calls == 2 and llm.used == ["groq"]


def test_all_providers_failing_does_not_leak_errors(caplog):
    llm = FallbackLLM([Provider("gemini", RuntimeError("key=SECRET123"))], retries=0)
    with pytest.raises(LLMError) as caught:
        llm.generate("s", "u")
    assert "SECRET123" not in str(caught.value) + caplog.text


def test_ai_failure_gives_friendly_message(client):
    client.llm.script(LLMError("down"))
    response = client.post("/chat", {"message": "songs please"})
    assert response.status_code == 200 and "unavailable" in response.json()["reply"]


def test_daily_ai_limit_message(client):
    client.llm.script(LimitError("limit"))
    assert "limit is used up" in client.chat("songs please")["reply"]


def test_malformed_model_replies_end_cleanly(client):
    client.llm.script(
        {"oops": 1},
        {"calls": "x"},
        {"calls": [{"tool": "drop_table"}]},
        calls(call("editor", task="x")),
        calls(call("propose_changes", ops=[{"op": "explode"}])),
        {"calls": [None]},
    )
    result = client.chat("do something")
    assert result["type"] == "step_limit" and result["draft"] is None


@pytest.mark.parametrize(
    "body,status",
    [
        ({"message": ""}, 422),
        ({"message": "   "}, 422),
        ({"message": "x" * 501}, 413),
        ({"message": "hi", "playlist_id": -1}, 422),
        ({"message": "hi", "playlist_id": 999}, 404),
        ({"message": "hi", "extra": 1}, 422),
        ({"message": "x" * 30_000}, 413),
    ],
)
def test_bad_chat_input(client, body, status):
    assert client.post("/chat", body).status_code == status


def test_validation_errors_do_not_echo_values(client):
    response = client.post("/feedback", {"kind": "SECRET-VALUE", "song_id": 1})
    assert response.status_code == 422 and "SECRET-VALUE" not in response.text


def test_session_required(http):
    assert http.get("/api/playlists").status_code == 401
    assert http.get("/api/playlists", headers={"X-Session-Token": "nope"}).status_code == 401


def test_cors_only_allows_configured_origin(http):
    def preflight(origin):
        return http.options(
            "/api/chat", headers={"Origin": origin, "Access-Control-Request-Method": "POST"}
        )

    assert preflight("http://localhost:5500").headers["access-control-allow-origin"]
    assert "access-control-allow-origin" not in preflight("https://evil.example").headers


def test_rate_limit_ignores_forged_forwarded_header(tmp_path, llm):
    app = create_app(
        make_settings(tmp_path, requests_per_minute_per_ip=3), llm=llm, use_real_ai=False
    )
    with TestClient(app) as http:
        codes = [
            http.post("/api/session", headers={"X-Forwarded-For": f"1.1.1.{n}"}).status_code
            for n in range(5)
        ]
    assert codes.count(429) >= 2


def test_admin_disabled_without_key(http):
    assert http.get("/api/admin/songs", headers={"X-Admin-Key": ""}).status_code == 404


class FakeEmbedder:
    model_id = "fake:3"

    def __init__(self):
        self.calls = 0

    def embed(self, texts):
        self.calls += 1
        return [[1.0, float("bass" in t.lower()), float(len(t) % 7)] for t in texts]


def test_admin_crud_and_embedding_refresh(tmp_path, llm):
    settings = make_settings(tmp_path, admin_api_key="test-admin")
    app = create_app(settings, llm=llm, embedder=FakeEmbedder(), use_real_ai=False)
    song = {
        "title": "Test Song",
        "artist": "Test",
        "language": "english",
        "duration_sec": 100,
        "mood": "happy",
        "tempo": "fast",
        "bass": "low",
        "vocals": "male",
        "description": "first",
    }
    headers = {"X-Admin-Key": "test-admin"}
    with TestClient(app) as http:
        assert http.get("/api/admin/songs", headers={"X-Admin-Key": "bad"}).status_code == 401
        created = http.post("/api/admin/songs", json=song, headers=headers).json()
        assert created["embedded"] and not created["verified"]
        assert http.post("/api/admin/songs", json=song, headers=headers).status_code == 409
        conn = db.connect(settings.database_path)
        key = Repository(conn).embedding_keys()[created["id"]]
        url = f"/api/admin/songs/{created['id']}"
        http.put(url, json={**song, "description": "second"}, headers=headers)
        assert Repository(conn).embedding_keys()[created["id"]] != key
        conn.close()
        found = http.get("/api/admin/songs?q=Test+Song", headers=headers).json()
        assert [s["id"] for s in found] == [created["id"]]
        assert http.delete(url, headers=headers).status_code == 409
        assert http.delete(url + "?confirm=true", headers=headers).status_code == 204


@pytest.fixture
def repo(tmp_path):
    path = str(tmp_path / "r.db")
    db.initialise(path)
    db.initialise(path)  # seeding twice is safe
    conn = db.connect(path)
    yield Repository(conn)
    conn.close()


def test_catalog_shape(repo):
    from backend.languages import CATALOG_LANGUAGE_CODES, era_for_year

    songs = repo.all_songs()
    assert len(songs) == repo.song_count() and len(songs) >= 100
    assert {s["language"] for s in songs} <= set(CATALOG_LANGUAGE_CODES)
    assert all(s["singers"] for s in songs)
    assert all(s["source"] == "seed" for s in songs)
    assert all(s["era"] == era_for_year(s["year"]) for s in songs if s["year"] is not None)
    assert {s["id"] for s in songs if not s["verified"]} == {98}


def test_transaction_rolls_back(repo):
    sid = repo.create_session("t")
    with pytest.raises(RuntimeError), repo.transaction():
        repo.create_playlist(sid, "x", {})
        raise RuntimeError
    assert repo.list_playlists(sid) == []


def test_search_is_parameterised(repo):
    assert repo.search_songs_text("' OR 1=1 --") == []
    assert repo.search_songs_text("%") == []
    assert len(repo.all_songs()) == repo.song_count() and repo.song_count() > 0


@pytest.mark.parametrize(
    "typo,title",
    [
        ("blinding lites", "Blinding Lights"),
        ("despasito", "Despacito"),
        ("vasigara", "Vaseegara"),
        ("kolaveri", "Why This Kolaveri Di"),
    ],
)
def test_typo_tolerant_titles(repo, typo, title):
    result = Searcher(repo, None).search(SearchArgs(title=typo), Profile())
    assert result["songs"] and result["songs"][0]["title"] == title


def test_unrelated_title_does_not_match(repo):
    assert title_score("Purple Elephant Sunrise", "Sunflower") < 78
    assert Searcher(repo, None).search(SearchArgs(title="Zzqx"), Profile())["not_found"]


def test_embeddings_are_cached(repo):
    embedder = FakeEmbedder()
    total = repo.song_count()
    assert sync_embeddings(repo, embedder) == total
    assert sync_embeddings(repo, embedder) == 0
    searcher = Searcher(repo, embedder)
    before = embedder.calls
    for _ in range(3):
        searcher.search(SearchArgs(query="deep bass"), Profile())
    assert embedder.calls == before + 1


def test_single_agent_baseline(repo, tmp_path):
    from backend.services import PlaylistService

    from .conftest import FakeLLM, propose_found

    llm = FakeLLM()
    llm.script(calls(call("search_catalog", languages=["english"])), propose_found(5))
    sid = repo.create_session("b")
    service = PlaylistService(repo, Searcher(repo, None), make_settings(tmp_path), sid, llm)
    result = service.chat("a mix", None, mode="single")
    assert result["type"] == "create" and result["steps"] == 2


def test_secret_never_in_responses(tmp_path, llm):
    settings = make_settings(
        tmp_path, gemini_api_key="FAKE-KEY-VALUE", admin_api_key="FAKE-ADMIN-VALUE"
    )
    app = create_app(settings, llm=llm, use_real_ai=False)
    with TestClient(app) as http:
        client = Client(http, llm)
        text = "".join(client.get(p).text for p in ("/config", "/health", "/profile", "/logs"))
    assert "FAKE-" not in text and "FAKE-" not in repr(settings)


def test_sync_embeddings_retries_on_transient_error(repo):
    class FlakyEmbedder(FakeEmbedder):
        def embed(self, texts):
            self.calls += 1
            if self.calls == 2:
                raise RuntimeError("429 Too Many Requests")
            return [[1.0, float("bass" in t.lower()), float(len(t) % 7)] for t in texts]

    embedder = FlakyEmbedder()
    total = repo.song_count()
    expected_batches = (total + 49) // 50
    assert sync_embeddings(repo, embedder, batch_pause=0.0, retry_delays=(0.0,)) == total
    assert embedder.calls == expected_batches + 1
    assert len(repo.song_embeddings()) == total

    # LimitError must propagate immediately without retrying.
    calls_seen = 0

    def exhausted():
        nonlocal calls_seen
        calls_seen += 1
        raise LimitError("quota")

    class NewEmbedder(FakeEmbedder):
        model_id = "new:3"

    with pytest.raises(LimitError):
        sync_embeddings(
            repo, NewEmbedder(), before_call=exhausted, batch_pause=0.0, retry_delays=(0.0, 0.0)
        )
    assert calls_seen == 1


def test_mood_tags_ignore_whitespace(repo):
    song_id = repo.insert_song(
        {
            "title": "Whitespace Mood Track",
            "artist": "Test Artist",
            "language": "english",
            "duration_sec": 180,
            "mood": "sad, chill",
            "tempo": "slow",
            "bass": "low",
            "vocals": "male",
            "description": "spaced tags",
            "added_source": "admin",
            "verified": 0,
        }
    )
    found = Searcher(repo, None).search(SearchArgs(mood="chill", limit=25), Profile())["songs"]
    assert any(s["id"] == song_id for s in found)


def test_frontend_config_has_no_hardcoded_render_url():
    from .conftest import ROOT_DIR

    config_js = (ROOT_DIR / "frontend" / "config.js").read_text(encoding="utf-8")
    app_js = (ROOT_DIR / "frontend" / "app.js").read_text(encoding="utf-8")
    index_html = (ROOT_DIR / "frontend" / "index.html").read_text(encoding="utf-8")
    assert "APP_CONFIG" in config_js
    assert "playlist-pilot.onrender.com" not in app_js
    assert "playlist-pilot.onrender.com" not in config_js
    assert index_html.index('src="config.js"') < index_html.index('src="app.js"')


def test_httpx2_loggers_are_silenced():
    import logging

    assert logging.getLogger("httpx2").level == logging.WARNING
    assert logging.getLogger("httpcore2").level == logging.WARNING


def test_non_retryable_4xx_skips_retry_and_demotes_for_chat():
    class StatusError(Exception):
        def __init__(self, status_code: int):
            self.status_code = status_code

    ticks = 0

    def count_tick():
        nonlocal ticks
        ticks += 1

    # 404 is not retried, and Gemini is skipped on step 2 of the same chat.
    gemini = Provider("gemini", StatusError(404), '{"calls": []}')
    groq = Provider("groq", '{"calls": []}', '{"calls": []}', '{"calls": []}')
    llm = FallbackLLM([gemini, groq], retries=1, before_call=count_tick)
    llm.start_chat(45.0)
    assert llm.generate("s", "u") == {"calls": []}
    assert llm.generate("s", "u") == {"calls": []}
    assert gemini.calls == 1 and groq.calls == 2 and ticks == 3

    # Next chat resets demotion; 429 and 408 ARE retried.
    gemini_429 = Provider("gemini", StatusError(429), '{"calls": []}')
    gemini_408 = Provider("gemini", StatusError(408), '{"calls": []}')
    for transient in (gemini_429, gemini_408):
        fl = FallbackLLM([transient], retries=1)
        fl.start_chat(45.0)
        assert fl.generate("s", "u") == {"calls": []}
        assert transient.calls == 2


def test_per_chat_deadline_stops_run_cleanly(repo, tmp_path):
    import time

    from backend.services import PlaylistService

    settings = make_settings(tmp_path)
    assert settings.chat_deadline_seconds == 45.0

    class SlowProvider:
        name = "slow"

        def __init__(self):
            self.calls = 0

        def complete(self, system, user):
            self.calls += 1
            time.sleep(0.06)
            return '{"calls": [{"tool": "curator", "args": {"task": "find"}}]}'

    slow = SlowProvider()
    llm = FallbackLLM([slow], retries=0)
    sid = repo.create_session("deadline")
    tight = make_settings(tmp_path, chat_deadline_seconds=0.03)
    svc = PlaylistService(repo, Searcher(repo, None), tight, sid, llm)
    res = svc.chat("upbeat english songs", None)
    assert res["type"] == "error"
    assert "unavailable" in res["reply"]
    assert slow.calls == 1  # stopped before step 2


def test_gemini_temperature_and_embedder_retry_limits(tmp_path):
    from backend.llm import GeminiEmbedder, GeminiProvider

    settings = make_settings(tmp_path, gemini_api_key="dummy-key-for-init")
    provider = GeminiProvider(settings)
    embedder = GeminiEmbedder(settings)

    # Verify Embedder HTTP client sets attempts=1 (no hidden SDK retry cascade)
    emb_opts = embedder._client._api_client._http_options
    prov_opts = provider._client._api_client._http_options
    assert emb_opts.retry_options.attempts == 1
    assert prov_opts.retry_options.attempts == 1

    # Verify GeminiProvider passes temperature=0.2 in GenerateContentConfig
    captured = {}

    class DummyResp:
        text = '{"ok": true}'

    def fake_gen(**kwargs):
        captured.update(kwargs)
        return DummyResp()

    provider._client.models.generate_content = fake_gen
    assert provider.complete("sys", "usr") == '{"ok": true}'
    assert captured["config"].temperature == 0.2


def test_migration_v1_to_v2_preserves_existing_data(tmp_path):
    path = str(tmp_path / "legacy_v1.db")
    conn = db.connect(path)
    try:
        v1_sql = db.MIGRATIONS[1].read_text(encoding="utf-8")
        conn.executescript(f"BEGIN;\n{v1_sql}\nPRAGMA user_version = 1;\nCOMMIT;")
        conn.execute(
            "INSERT INTO songs (id,title,artist,language,duration_sec,mood,tempo,bass,vocals,"
            "description,added_source,verified) VALUES "
            "(1,'Blinding Lights','The Weeknd','english',200,'energetic','fast','high','male',"
            "'synthwave','seed',0)"
        )
        repo = Repository(conn)
        sid = repo.create_session("legacy-token")
        pid = repo.create_playlist(sid, "Legacy List", {"languages": ["english"]})
        # Insert a v1 3-column pending_questions row before running MIGRATIONS[2..N].
        conn.execute(
            "INSERT INTO pending_questions (session_id, original_message, question) VALUES (?,?,?)",
            (sid, "old msg", "old q?"),
        )
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 1

        db.migrate(conn)
        assert conn.execute("PRAGMA user_version").fetchone()[0] == db.SCHEMA_VERSION
        assert repo.playlist(sid, pid)["name"] == "Legacy List"
        pending = repo.pending_question(sid)
        assert pending["original_message"] == "old msg" and pending["playlist_id"] is None

        # New v2 row links playlist_id and cascades on playlist deletion.
        repo.set_pending_question(sid, "edit a", "which mood?", pid)
        assert repo.pending_question(sid)["playlist_id"] == pid
        repo.delete_playlist(sid, pid)
        assert repo.pending_question(sid) is None
    finally:
        conn.close()


def test_solo_prompt_only_advertises_allowed_tools():
    from backend.agents import ALLOWED, PROMPTS

    assert 'curator {"task"' in PROMPTS["editor"]
    assert "curator" in ALLOWED["editor"]
    assert 'curator {"task"' not in PROMPTS["solo"]
    assert 'editor {"task"' not in PROMPTS["solo"]
    assert "curator" not in ALLOWED["solo"]


def test_replace_song_does_not_cross_languages_on_same_title(repo):
    from backend.models import ReplaceSong
    from backend.operations import OperationContext, apply_operations, empty_state

    # Insert a Spanish song with the exact same title as English song 25 ("Yellow").
    spanish_yellow = repo.insert_song(
        {
            "title": "Yellow",
            "artist": "Spanish Cover Band",
            "language": "spanish",
            "duration_sec": 240,
            "mood": "romantic",
            "tempo": "medium",
            "bass": "medium",
            "vocals": "male",
            "description": "spanish track sharing title",
            "added_source": "admin",
            "verified": 0,
        }
    )
    state = {
        **empty_state("English Only"),
        "brief": {"languages": ["english"], "moods": [], "description": ""},
        "items": [{"song_id": 25, "added_by": "mood", "reason": "seed"}],
    }
    ctx = OperationContext(searcher=Searcher(repo, None), profile=Profile())
    updated = apply_operations(state, [ReplaceSong(op="replace_song", song_id=25)], ctx)
    new_id = updated["items"][0]["song_id"]
    assert new_id != 25 and new_id != spanish_yellow
    assert ctx.songs[new_id]["language"] == "english"


def test_body_limit_short_circuits_content_length_and_song_in_cleans_text(tmp_path, llm):
    import anyio

    from backend.security import BodyLimitMiddleware

    receive_called = False

    async def fail_receive():
        nonlocal receive_called
        receive_called = True
        return {"type": "http.request", "body": b"x" * 100, "more_body": False}

    captured = []

    async def send(msg):
        captured.append(msg)

    async def dummy_app(scope, receive, send):
        raise AssertionError("app should not run")

    mw = BodyLimitMiddleware(dummy_app, max_bytes=16)
    scope = {"type": "http", "headers": [(b"content-length", b"999999")]}
    anyio.run(mw, scope, fail_receive, send)
    assert not receive_called
    assert captured[0]["status"] == 413

    # Admin SongIn rejects whitespace-only fields and strips control characters.
    settings = make_settings(tmp_path, admin_api_key="test-admin")
    app = create_app(settings, llm=llm, use_real_ai=False)
    headers = {"X-Admin-Key": "test-admin"}
    base_song = {
        "title": "   ",
        "artist": "Valid",
        "language": "english",
        "duration_sec": 120,
        "mood": "happy",
        "tempo": "fast",
        "bass": "low",
        "vocals": "male",
        "description": "ok",
    }
    with TestClient(app) as http:
        assert http.post("/api/admin/songs", json=base_song, headers=headers).status_code == 422
        cleaned = http.post(
            "/api/admin/songs",
            json={**base_song, "title": "  Clean\n\x00Title  ", "description": "line1\n\tline2"},
            headers=headers,
        ).json()
        assert cleaned["title"] == "Clean Title"
        assert cleaned["description"] == "line1 line2"


def test_health_uses_song_count_and_prune_counters_removes_yesterday_minutes(
    repo, http, monkeypatch
):
    # Ensure /api/health uses COUNT(*) rather than materializing all_songs().
    def forbid_all_songs(self):
        raise AssertionError("all_songs should not be called by /api/health")

    monkeypatch.setattr(Repository, "all_songs", forbid_all_songs)
    res = http.get("/api/health")
    assert res.status_code == 200 and res.json() == {"status": "ok", "songs": repo.song_count()}

    # Yesterday's ISO minute counter and daily counter are pruned; today's remain.
    yesterday = repo.conn.execute("SELECT date('now', '-1 day')").fetchone()[0]
    today_utc = repo.conn.execute("SELECT date('now')").fetchone()[0]
    repo.hit("min:ip", f"{yesterday}T23:59", 10)
    repo.hit("day:ip", yesterday, 10)
    repo.hit("min:ip", f"{today_utc}T12:00", 10)
    repo.hit("day:ip", today_utc, 10)
    repo.prune_counters()
    periods = {
        r["period"] for r in repo.conn.execute("SELECT period FROM usage_counters").fetchall()
    }
    assert periods == {f"{today_utc}T12:00", today_utc}


def test_detect_language_does_not_reply_spanish_to_french_or_other_languages(client):
    from backend.messages import detect_language

    from .conftest import delegate, propose

    # French, German, Hindi, Hinglish, and English must all resolve to 'en'.
    for msg in (
        "ajoute Thunderstruck et enlève les chansons lentes",
        "je veux des chansons calmes pour dormir",
        "mes chansons préférées pour l'été",
        "Ich brauche Musik zum Joggen, 6 Lieder",
        "मुझे पार्टी के लिए गाने चाहिए",
        "mujhe gym ke liye 6 tez gaane chahiye",
        "calm songs for a rainy drive",
    ):
        assert detect_language(msg) == "en", msg

    # Clear Spanish and Tamil/Tanglish still resolve to 'es' and 'ta'.
    assert detect_language("quiero algo tranquilo para dormir, 5 canciones") == "es"
    assert detect_language("quien gano el partido de ayer?") == "es"
    assert detect_language("bro oru sad playlist venum, 7 songs") == "ta"
    assert detect_language("மழை இரவுக்கு அமைதியான தமிழ் பாடல்கள் வேண்டும்") == "ta"

    # Even if the model emits reply_language='es' on a French message, reply stays English.
    pid = client.make_playlist(4, "english")["id"]
    sup = delegate("editor")
    sup["reply_language"] = "es"
    client.llm.script(sup, propose({"op": "rename", "name": "Calme"}))
    res = client.chat("je veux des chansons calmes pour dormir", pid)
    assert res["type"] == "edit"
    assert res["reply"].startswith('Here is a preview of "Calme"')


def test_resolver_mode_setting_defaults_to_catalog_only(tmp_path, http):
    from pydantic import ValidationError

    from backend.config import Settings

    assert make_settings(tmp_path).resolver_mode == "catalog_only"
    assert make_settings(tmp_path, resolver_mode="hybrid").resolver_mode == "hybrid"
    with pytest.raises(ValidationError):
        Settings(_env_file=None, resolver_mode="invalid")
    assert http.get("/api/config").json()["resolver_mode"] == "catalog_only"


def test_migration_3_preserves_data_and_enables_new_languages_and_fields(tmp_path):
    db_path = str(tmp_path / "v2.db")
    conn = db.connect(db_path)
    try:
        for v in (1, 2):
            script = db.MIGRATIONS[v].read_text(encoding="utf-8")
            conn.executescript(f"BEGIN;\n{script}\nPRAGMA user_version = {v};\nCOMMIT;")
        conn.execute(
            "INSERT INTO songs (id,title,artist,language,duration_sec,mood,tempo,bass,vocals,"
            "description,added_source,verified) VALUES "
            "(1,'Vaseegara','Harris Jayaraj','tamil',300,'romantic','slow','medium','female',"
            "'melody','seed',1)"
        )
        conn.execute("INSERT INTO sessions (id, token_hash) VALUES (1, 'h1')")
        conn.execute("INSERT INTO playlists (id, session_id, name) VALUES (1, 1, 'P1')")
        conn.execute(
            "INSERT INTO playlist_items (playlist_id, song_id, position, added_by) "
            "VALUES (1, 1, 0, 'user')"
        )
        db.migrate(conn)
        assert conn.execute("PRAGMA user_version").fetchone()[0] == db.SCHEMA_VERSION
        repo = Repository(conn)
        s1 = repo.song(1)
        assert s1["source"] == "seed" and s1["estimated"] == 0
        assert repo.items(1)[0]["song_id"] == 1
        hindi_id = repo.insert_song(
            {
                "title": "तुम ही हो",
                "artist": "अरिजीत सिंह",
                "singers": "Arijit Singh",
                "composer": "Mithoon",
                "film": "Aashiqui 2",
                "year": 2013,
                "language": "hindi",
                "duration_sec": 262,
                "mood": "romantic,sad",
                "tempo": "slow",
                "bass": "low",
                "vocals": "male",
                "source": "musicbrainz",
                "verified": 1,
                "estimated": 1,
            }
        )
        hindi = repo.song(hindi_id)
        assert hindi["era"] == "new" and hindi["title_latin"] and hindi["artist_latin"]
    finally:
        conn.close()


def test_search_matches_singers_composer_film_non_latin_and_language_registry(repo):
    from backend.languages import languages_in_text

    searcher = Searcher(repo, None)
    # Playback singer search on Tamil film songs (reverses F6b limitation).
    by_singer = searcher.search(SearchArgs(artist="Bombay Jayashri"), Profile())["songs"]
    assert any(s["title"] == "Vaseegara" for s in by_singer)
    by_sid = searcher.search(SearchArgs(artist="Sid Sriram"), Profile())["songs"]
    assert {"Kadhaippoma", "Kannaana Kanney"} <= {s["title"] for s in by_sid}
    # Film search.
    by_film = searcher.search(SearchArgs(artist="Roja"), Profile())["songs"]
    assert {"Chinna Chinna Aasai", "Kadhal Rojave"} <= {s["title"] for s in by_film}
    # Non-Latin title + Latin transliteration search.
    mal_id = repo.insert_song(
        {
            "title": "മലരേ",
            "artist": "വിജയ് യേശുദാസ്",
            "singers": "Vijay Yesudas",
            "composer": "Rajesh Murugesan",
            "film": "Premam",
            "year": 2015,
            "language": "malayalam",
            "duration_sec": 315,
            "mood": "romantic,dreamy",
            "tempo": "slow",
            "bass": "low",
            "vocals": "male",
        }
    )
    mal_song = repo.song(mal_id)
    found = searcher.search(SearchArgs(title=mal_song["title_latin"]), Profile())["songs"]
    assert any(s["id"] == mal_id for s in found)
    # Language registry aliases across en/es/ta/Tanglish.
    assert languages_in_text("play some Hindi songs") == {"hindi"}
    assert languages_in_text("Arabic songs please") == {"arabic"}
    assert languages_in_text("canciones en alemán") == {"german"}
    assert languages_in_text("மலையாளம் பாடல்கள் வேண்டும்") == {"malayalam"}
