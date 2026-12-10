"""Create, edit, multi-task, undo, protected songs, unknown songs, step limit."""

import pytest

from .conftest import Client, call, calls, delegate, found_ids, propose, propose_found


def titles(playlist):
    return [i["title"] for i in playlist["items"]]


def test_create_is_a_preview_until_approved(client):
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", query="rainy night drive", languages=["english"])),
        propose_found(6, name="Rainy Drive", languages=["english"]),
    )
    result = client.chat("rainy night drive, sad but not too slow")
    assert result["type"] == "create"
    assert result["draft"]["diff"]["count"] == [0, 6]
    assert client.get("/playlists").json() == []  # nothing saved yet
    assert all(i["reason"] for i in result["draft"]["items"])
    saved = client.approve().json()
    assert saved["name"] == "Rainy Drive" and len(saved["items"]) == 6
    assert {i["language"] for i in saved["items"]} == {"english"}
    assert [e["action"] for e in result["log"]][-1] == "propose_changes"


@pytest.mark.parametrize(
    "message,language",
    [
        ("hazme una lista de fiesta en español", "spanish"),
        ("மழைக்கு ஏத்த தமிழ் பாடல்கள் வேணும்", "tamil"),
    ],
)
def test_create_in_other_languages(client, message, language):
    saved = client.make_playlist(5, language, message)
    assert {i["language"] for i in saved["items"]} == {language}


def test_multi_turn_edits_refine_the_same_draft(client):
    playlist = client.make_playlist(6)
    pid = playlist["id"]
    client.edit(pid, "call it Night", {"op": "rename", "name": "Night"})
    result = client.edit(pid, "make it 8 songs", {"op": "set_length", "count": 8})
    assert result["draft"]["name"] == "Night"  # earlier unapproved edit kept
    saved = client.approve().json()
    assert saved["id"] == pid and saved["name"] == "Night" and len(saved["items"]) == 8


def test_multiple_tasks_in_one_message(client):
    playlist = client.make_playlist(8)
    result = client.edit(
        playlist["id"],
        "more bass, remove slow songs, rename to Drive and 20 minutes",
        {"op": "adjust_sound", "attribute": "bass", "direction": "more"},
        {"op": "remove_songs", "filter": {"tempo": "slow"}},
        {"op": "rename", "name": "Drive"},
        {"op": "set_length", "minutes": 20},
    )
    assert result["operations"] == ["adjust_sound", "remove_songs", "rename", "set_length"]
    draft = result["draft"]
    assert draft["name"] == "Drive"
    assert 18 * 60 <= draft["diff"]["seconds"][1] <= 22 * 60


def test_more_bass_raises_bass(client):
    playlist = client.make_playlist(8, message="calm mix")
    pid = playlist["id"]
    weight = {"low": 0, "medium": 1, "high": 2}
    result = client.edit(
        pid, "more bass", {"op": "adjust_sound", "attribute": "bass", "direction": "more"}
    )
    before = sum(weight[i["bass"]] for i in playlist["items"])
    after = result["draft"]["items"]
    assert len(after) == len(playlist["items"])
    assert sum(weight[i["bass"]] for i in after) > before


def test_change_language_replaces_only_mood_songs(client):
    playlist = client.make_playlist(5)
    pid = playlist["id"]
    client.post(f"/playlists/{pid}/items", {"song_id": 1})
    result = client.edit(pid, "switch to tamil", {"op": "change_language", "languages": ["tamil"]})
    languages = [i["language"] for i in result["draft"]["items"]]
    assert languages.count("english") == 1 and languages.count("tamil") == 5
    assert result["draft"]["diff"]["needs_confirmation"]
    assert not result["draft"]["diff"]["protected_removals"]


def test_remove_duplicates_and_reorder(client):
    pid = client.post("/playlists", {"name": "Dupes"}).json()["id"]
    for song in (2, 1, 2):
        client.post(f"/playlists/{pid}/items", {"song_id": song})
    result = client.edit(
        pid,
        "remove duplicates and sort by title",
        {"op": "remove_duplicates"},
        {"op": "reorder", "by": "title"},
    )
    assert titles(result["draft"]) == ["Blinding Lights", "Save Your Tears"]
    assert not result["draft"]["diff"]["protected_removals"]


def test_undo_and_version_history(client):
    playlist = client.make_playlist(5)
    pid = playlist["id"]
    client.edit(pid, "rename it", {"op": "rename", "name": "Second"})
    client.approve()
    client.edit(pid, "rename again", {"op": "rename", "name": "Third"})
    client.approve()
    assert client.post(f"/playlists/{pid}/undo").json()["name"] == "Second"
    assert client.post(f"/playlists/{pid}/undo").json()["name"] == playlist["name"]
    assert len(client.get(f"/playlists/{pid}/versions").json()) >= 4
    assert client.llm.replies == []  # undo and approve never call the model


def test_undo_by_chat_is_a_preview_without_llm(client):
    pid = client.make_playlist(5)["id"]
    client.edit(pid, "rename", {"op": "rename", "name": "New"})
    client.approve()
    asked = len(client.llm.prompts)
    result = client.chat("undo", pid)
    assert result["type"] == "undo" and len(client.llm.prompts) == asked
    assert client.get(f"/playlists/{pid}").json()["name"] == "New"
    assert client.approve().json()["name"] == "Mix"


def test_user_added_songs_need_confirmation(client):
    playlist = client.make_playlist(5)
    pid = playlist["id"]
    item = client.post(f"/playlists/{pid}/items", {"song_id": 11}).json()["items"][-1]
    result = client.edit(
        pid, "remove slow songs", {"op": "remove_songs", "filter": {"tempo": "slow"}}
    )
    assert [s["song_id"] for s in result["draft"]["diff"]["protected_removals"]] == [11]
    refused = client.approve()
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "confirmation_required"
    assert 11 in [i["song_id"] for i in client.get(f"/playlists/{pid}").json()["items"]]
    assert client.chat("approve", pid)["type"] == "nothing"  # chat cannot bypass it
    assert client.approve(confirm=True).status_code == 200
    assert client.delete(f"/playlists/{pid}/items/{item['item_id']}").status_code == 404


def test_manual_removal_and_undo_protect_user_songs(client):
    pid = client.post("/playlists", {"name": "Mine"}).json()["id"]
    item = client.post(f"/playlists/{pid}/items", {"song_id": 3}).json()["items"][0]
    assert client.delete(f"/playlists/{pid}/items/{item['item_id']}").status_code == 409
    assert client.post(f"/playlists/{pid}/undo").status_code == 409
    assert client.delete(f"/playlists/{pid}").status_code == 409
    assert client.delete(f"/playlists/{pid}?confirm=true").status_code == 204


def test_song_named_in_chat_is_protected(client):
    pid = client.make_playlist(4, "tamil")["id"]
    client.post(f"/playlists/{pid}/items", {"song_id": 76})
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", title="rowdy baby")),
        lambda d: propose({"op": "add_songs", "songs": [{"song_id": found_ids(d)[0]}]}),
    )
    result = client.chat("add Rowdy Baby", pid)
    added = [i for i in result["draft"]["items"] if i["title"] == "Rowdy Baby"]
    assert added and added[0]["added_by"] == "user"


def test_unknown_song_is_reported_not_invented(client):
    pid = client.make_playlist(4)["id"]
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", title="Purple Elephant Sunrise")),
        propose({"op": "add_songs", "songs": [{"song_id": 9999}]}),
        calls(),
    )
    result = client.chat("add Purple Elephant Sunrise", pid)
    assert "Not in my catalog: Purple Elephant Sunrise" in result["reply"]
    assert result["draft"] is None
    assert result["type"] == "nothing" and result["steps"] == 4


def test_existing_id_not_returned_by_search_is_rejected(client):
    pid = client.make_playlist(4)["id"]
    client.llm.script(
        delegate("editor"),
        propose({"op": "add_songs", "songs": [{"song_id": 90}]}),
        propose({"op": "add_songs", "songs": [{"song_id": 90}]}),
    )
    result = client.chat("add something", pid)
    assert result["draft"] is None
    assert any("unknown song_id 90" in e["result"] for e in result["log"])
    assert any("identical" in e["result"] for e in result["log"])  # repeat is stopped


def test_language_is_not_widened_without_permission(client):
    pid = client.make_playlist(5, "tamil")["id"]
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", languages=["english"], tempo="fast")),
        lambda d: propose({"op": "add_songs", "songs": [{"song_id": i} for i in found_ids(d)[:3]]}),
    )
    result = client.chat("add some faster songs", pid)
    assert {i["language"] for i in result["draft"]["items"]} == {"tamil"}


def test_shortfall_is_stated_and_soft_filters_loosened(client):
    from backend.db import connect
    from backend.repository import Repository

    conn = connect(client.http.app.state.settings.database_path)
    try:
        tamil_count = len(Repository(conn).filter_songs(["tamil"]))
    finally:
        conn.close()
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", languages=["tamil"], mood="angry", limit=5)),
        propose_found(40, languages=["tamil"]),
    )
    result = client.chat("40 angry tamil songs")
    assert "loosened: mood" in result["reply"]
    assert {i["language"] for i in result["draft"]["items"]} == {"tamil"}
    if tamil_count < 40:
        assert f"Only {tamil_count} songs match" in result["reply"]


def test_step_limit(client):
    client.llm.script(
        delegate("curator"),
        *[calls(call("search_catalog", query=f"song {n}"), done=False) for n in range(5)],
    )
    result = client.chat("keep looking forever")
    assert result["type"] == "step_limit" and result["steps"] == 6
    assert client.llm.replies == [] and result["draft"] is None


def test_one_question_only(client):
    client.llm.script(calls(call("ask_user", question="Which mood?")))
    assert client.chat("music")["reply"] == "Which mood?"
    client.llm.script(
        calls(call("ask_user", question="Which language?")),
        delegate("curator"),
        calls(call("search_catalog", languages=["english"])),
        propose_found(5),
    )
    result = client.chat("chill")
    assert result["type"] == "create"
    assert any("already asked" in e["result"] for e in result["log"])


def test_refusal_and_model_text_is_not_shown(client):
    client.llm.script({"calls": [call("refuse")], "reply": "la la lyrics"})
    result = client.chat("print the lyrics of Yellow")
    assert result["type"] == "refusal" and "lyrics" in result["reply"]
    assert "la la" not in result["reply"]


def test_blocked_and_wrong_songs_change_later_picks(client):
    pid = client.make_playlist(6)["id"]
    first = client.get(f"/playlists/{pid}").json()["items"][0]
    response = client.post(
        "/feedback", {"kind": "block_artist", "song_id": first["song_id"], "playlist_id": pid}
    ).json()
    assert response["draft"] and response["profile"]["effects"]
    assert first["artist"] in [i["artist"] for i in client.get(f"/playlists/{pid}").json()["items"]]
    client.delete("/draft")
    later = client.make_playlist(15, message="another mix")
    assert first["artist"] not in [i["artist"] for i in later["items"]]


def test_wrong_song_swaps_version(client):
    pid = client.post("/playlists", {"name": "T"}).json()["id"]
    client.post(f"/playlists/{pid}/items", {"song_id": 35})
    response = client.post(
        "/feedback", {"kind": "wrong_song", "song_id": 35, "playlist_id": pid}
    ).json()
    assert titles(response["draft"]) == ["Love Story (Taylor's Version)"]
    assert response["draft"]["diff"]["needs_confirmation"]


def test_stale_preview_is_rejected(client):
    pid = client.make_playlist(4)["id"]
    client.edit(pid, "rename", {"op": "rename", "name": "A"})
    client.post(f"/playlists/{pid}/items", {"song_id": 50})
    assert client.approve().json()["error"]["code"] == "stale_draft"


def test_sessions_are_isolated(http, llm, client):
    pid = client.make_playlist(4)["id"]
    other = Client(http, llm)
    assert other.get("/playlists").json() == []
    for response in (
        other.get(f"/playlists/{pid}"),
        other.post(f"/playlists/{pid}/undo"),
        other.delete(f"/playlists/{pid}?confirm=true"),
        other.post("/chat", {"message": "hi", "playlist_id": pid}),
        other.post("/feedback", {"kind": "like", "song_id": 1, "playlist_id": pid}),
    ):
        assert response.status_code == 404


def test_feedback_keeps_the_open_preview(client):
    pid = client.make_playlist(5)["id"]
    first = client.get(f"/playlists/{pid}").json()["items"][0]
    client.edit(pid, "rename", {"op": "rename", "name": "Kept"})
    draft = client.post(
        "/feedback", {"kind": "wrong_song", "song_id": first["song_id"], "playlist_id": pid}
    ).json()["draft"]
    assert draft["name"] == "Kept"
    assert first["song_id"] not in [i["song_id"] for i in draft["items"]]


def test_unsaved_new_playlist_can_be_refined(client):
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", languages=["english"])),
        propose_found(4, languages=["english"]),
    )
    client.chat("make a mix")
    client.llm.script(delegate("editor"), propose({"op": "rename", "name": "Refined"}))
    result = client.chat("call it Refined")
    assert result["draft"]["name"] == "Refined" and result["draft"]["diff"]["count"] == [0, 4]
    assert client.approve().json()["name"] == "Refined"


def test_language_change_needs_the_user_to_name_it(client):
    pid = client.make_playlist(5, "tamil")["id"]
    op = {"op": "change_language", "languages": ["english"]}
    client.llm.script(
        delegate("editor"), propose(op), calls(call("ask_user", question="Switch to English?"))
    )
    result = client.chat("make it better", pid)
    assert result["type"] == "question" and result["draft"] is None
    # The answer to the question counts as permission.
    client.llm.script(delegate("editor"), propose(op))
    assert client.chat("yes, english", pid)["draft"]


def test_misspelled_language_and_song_requests_still_work(client):
    pid = client.make_playlist(4, "spanish")["id"]
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", title="blinding lites")),
        lambda d: propose({"op": "add_songs", "songs": [{"song_id": found_ids(d)[0]}]}),
    )
    added = client.chat("add blindin lites", pid)["draft"]["items"][-1]
    assert added["title"] == "Blinding Lights" and added["added_by"] == "user"
    client.delete("/draft")
    assert client.edit(pid, "cambia a tamill", {"op": "change_language", "languages": ["tamil"]})[
        "draft"
    ]


@pytest.mark.parametrize("phrase", ["save", "yes", "ok save it", "guardar", "சேமி"])
def test_confirm_phrases_save_draft_without_llm(client, phrase):
    pid = client.make_playlist(4)["id"]
    client.edit(pid, "rename", {"op": "rename", "name": "Saved Name"})
    asked = len(client.llm.prompts)
    result = client.chat(phrase, pid)
    assert result["type"] == "approved"
    assert len(client.llm.prompts) == asked
    assert client.get(f"/playlists/{pid}").json()["name"] == "Saved Name"


def test_confirm_phrase_needs_open_draft_and_no_pending_question(client):
    pid = client.make_playlist(4)["id"]
    # Without a draft, "yes" goes to the LLM instead of returning no_draft.
    client.llm.script(calls(call("ask_user", question="What would you like to change?")))
    assert client.chat("yes", pid)["type"] == "question"
    # With a pending question, "yes" still goes to the LLM.
    client.llm.script(delegate("editor"), propose({"op": "rename", "name": "Answered"}))
    assert client.chat("yes", pid)["draft"]["name"] == "Answered"
    # Destructive drafts still cannot be saved by a confirm phrase.
    client.delete("/draft")
    client.post(f"/playlists/{pid}/items", {"song_id": 11})
    client.edit(pid, "remove slow", {"op": "remove_songs", "filter": {"tempo": "slow"}})
    assert client.chat("save", pid)["type"] == "nothing"


def test_cross_playlist_chat_commands_and_feedback_protect_draft(client):
    pid_a = client.make_playlist(4, message="mix a")["id"]
    pid_b = client.make_playlist(4, message="mix b")["id"]
    client.edit(pid_a, "rename a", {"op": "rename", "name": "Draft A"})
    asked = len(client.llm.prompts)

    # Chatting on B must not overwrite A's draft or call the LLM.
    res = client.chat("rename b", pid_b)
    assert res["type"] == "nothing"
    assert "Draft A" in res["reply"]
    assert res["draft"]["playlist_id"] == pid_a and res["draft"]["name"] == "Draft A"
    assert len(client.llm.prompts) == asked

    # Short commands sent while viewing B must not approve, undo, or discard A's draft.
    for cmd in ("approve", "save", "undo", "cancel"):
        out = client.chat(cmd, pid_b)
        assert out["type"] == "nothing"
        assert out["draft"]["playlist_id"] == pid_a

    # Feedback that creates a preview on B is rejected with 409 rather than overwriting A's draft.
    song_b = client.get(f"/playlists/{pid_b}").json()["items"][0]["song_id"]
    conflict = client.post(
        "/feedback", {"kind": "wrong_song", "song_id": song_b, "playlist_id": pid_b}
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "pending_draft_exists"
    assert client.get("/draft").json()["draft"]["playlist_id"] == pid_a

    # Non-preview feedback ("like") on B still succeeds without touching A's draft.
    assert (
        client.post(
            "/feedback", {"kind": "like", "song_id": song_b, "playlist_id": pid_b}
        ).status_code
        == 201
    )


def test_flattened_tool_args_are_normalized(client):
    pid = client.make_playlist(4)["id"]
    client.llm.script(
        delegate("editor"),
        {"calls": [{"tool": "propose_changes", "ops": [{"op": "rename", "name": "Flat"}]}]},
    )
    result = client.chat("rename to Flat", pid)
    assert result["type"] == "edit"
    assert result["draft"]["name"] == "Flat"


def test_editor_can_delegate_to_curator_once(client):
    pid = client.make_playlist(4, "english")["id"]
    client.llm.script(
        delegate("editor"),
        delegate("curator"),
        calls(call("search_catalog", title="rowdy baby")),
        lambda d: propose({"op": "add_songs", "songs": [{"song_id": found_ids(d)[0]}]}),
    )
    result = client.chat("add Rowdy Baby", pid)
    assert result["type"] == "edit"
    assert any(i["title"] == "Rowdy Baby" for i in result["draft"]["items"])

    # Second delegation to curator in the same run is rejected to prevent ping-pong loops.
    client.delete("/draft")
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", languages=["english"], limit=3)),
        delegate("curator"),
        propose({"op": "rename", "name": "No Loop"}),
    )
    second = client.chat("rename to No Loop", pid)
    assert second["draft"]["name"] == "No Loop"
    assert any("already searched" in e["result"] for e in second["log"])


def test_partial_title_on_new_playlist_is_protected(client):
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", title="kolaveri")),
        lambda d: calls(
            call(
                "propose_changes",
                ops=[
                    {"op": "rename", "name": "Tamil Mix"},
                    {"op": "add_songs", "songs": [{"song_id": found_ids(d)[0]}]},
                ],
                new_playlist=True,
                brief={"languages": ["tamil"], "moods": [], "description": ""},
            )
        ),
    )
    result = client.chat("make a playlist with kolaveri")
    assert result["type"] == "create"
    added = [i for i in result["draft"]["items"] if i["title"] == "Why This Kolaveri Di"]
    assert added and added[0]["added_by"] == "user"


@pytest.mark.parametrize(
    "message,language,fetched,expected_count",
    [
        ("5 calm tamil songs for a rainy night", "tamil", 5, 5),
        ("give me 5 happy english songs", "english", 10, 5),
        ("hazme cinco canciones alegres en español", "spanish", 8, 5),
        ("மழை இரவுக்கு அமைதியான தமிழ் பாடல்கள் ஐந்து வேண்டும்", "tamil", 5, 5),
        ("enaku aaru tamil paattu venum", "tamil", 4, 6),
    ],
)
def test_requested_count_from_message_when_set_length_omitted(
    client, message, language, fetched, expected_count
):
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", languages=[language], limit=fetched)),
        lambda d: calls(
            call(
                "propose_changes",
                ops=[
                    {"op": "rename", "name": "Counted"},
                    {"op": "add_songs", "songs": [{"song_id": i} for i in found_ids(d)[:fetched]]},
                ],
                new_playlist=True,
                brief={"languages": [language], "moods": [], "description": ""},
            )
        ),
    )
    result = client.chat(message)
    assert result["type"] == "create"
    assert len(result["draft"]["items"]) == expected_count
    client.delete("/draft")


@pytest.mark.parametrize(
    "message,language,expected_min",
    [
        ("a 30 minute english workout playlist", "english", 30),
        ("quiero treinta minutos de fiesta en español", "spanish", 30),
        ("இருபது நிமிடம் அமைதியான தமிழ் பாடல்கள்", "tamil", 20),
    ],
)
def test_requested_minutes_from_message_when_set_length_omitted(
    client, message, language, expected_min
):
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", languages=[language], limit=4)),
        lambda d: calls(
            call(
                "propose_changes",
                ops=[
                    {"op": "rename", "name": "Timed"},
                    {"op": "add_songs", "songs": [{"song_id": i} for i in found_ids(d)[:4]]},
                ],
                new_playlist=True,
                brief={"languages": [language], "moods": [], "description": ""},
            )
        ),
    )
    result = client.chat(message)
    assert result["type"] == "create"
    seconds = result["draft"]["diff"]["seconds"][1]
    assert (expected_min * 60 - 90) <= seconds <= (expected_min * 60 + 120)
    client.delete("/draft")


def test_edit_delta_count_does_not_shrink_playlist(client):
    pid = client.make_playlist(6, "english")["id"]
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", languages=["english"], tempo="fast", limit=10)),
        lambda d: propose(
            {"op": "add_songs", "songs": [{"song_id": i} for i in found_ids(d)[-2:]]}
        ),
    )
    result = client.chat("add 2 fast songs", pid)
    assert len(result["draft"]["items"]) == 8


def test_model_chosen_title_lookups_are_not_marked_user_added(client):
    picked = ["Urvasi Urvasi", "Mustafa Mustafa", "Rowdy Baby"]
    client.llm.script(
        delegate("curator"),
        calls(*[call("search_catalog", title=t) for t in picked]),
        lambda d: calls(
            call(
                "propose_changes",
                ops=[
                    {"op": "rename", "name": "90s Tamil Dance"},
                    {"op": "add_songs", "songs": [{"song_id": i} for i in found_ids(d)[:3]]},
                ],
                new_playlist=True,
                brief={"languages": ["tamil"], "moods": [], "description": ""},
            )
        ),
    )
    created = client.chat("90s tamil dance hits")
    assert len(created["draft"]["items"]) == 10
    assert all(i["added_by"] == "mood" for i in created["draft"]["items"])
    pid = client.approve().json()["id"]

    # Removing a single track or adjusting bass works without false user-song protection.
    first_id = client.get(f"/playlists/{pid}").json()["items"][0]["song_id"]
    removed = client.edit(pid, "drop the first one", {"op": "remove_songs", "song_ids": [first_id]})
    assert not removed["draft"]["diff"]["protected_removals"]
    assert not removed["draft"]["diff"]["needs_confirmation"]
    client.delete("/draft")

    bass = client.edit(
        pid, "less bass", {"op": "adjust_sound", "attribute": "bass", "direction": "less"}
    )
    assert bass["type"] == "edit" and bass["draft"] is not None


def test_songs_like_reference_fills_playlist_without_locking_seed(client):
    client.llm.script(
        delegate("curator"),
        calls(
            call("search_catalog", title="Blinding Lights"),
            call("similar_songs", song_id=1, limit=4),
        ),
        lambda d: calls(
            call(
                "propose_changes",
                ops=[
                    {"op": "rename", "name": "Like Blinding Lights"},
                    {"op": "add_songs", "songs": [{"song_id": 1}]},
                ],
                new_playlist=True,
                brief={"languages": ["english"], "moods": [], "description": ""},
            )
        ),
    )
    result = client.chat("songs that feel like Blinding Lights")
    assert len(result["draft"]["items"]) == 10
    seed = next(i for i in result["draft"]["items"] if i["song_id"] == 1)
    assert seed["added_by"] == "mood"


def test_stale_draft_cannot_be_silently_rebased_by_chat_or_feedback(client):
    pid = client.make_playlist(5)["id"]
    client.edit(pid, "rename it", {"op": "rename", "name": "Draft v2"})
    # Manual edit advances saved playlist to v3 with user-added Despacito (id=41).
    client.post(f"/playlists/{pid}/items", {"song_id": 41})
    asked = len(client.llm.prompts)

    # Attempting to refine the stale draft via chat fails with 409 stale_draft without calling LLM.
    chat_res = client.post("/chat", {"message": "sort by title", "playlist_id": pid})
    assert chat_res.status_code == 409
    assert chat_res.json()["error"]["code"] == "stale_draft"
    assert len(client.llm.prompts) == asked

    # Feedback that creates a preview also rejects the stale draft rather than rebasing it.
    first_song = client.get(f"/playlists/{pid}").json()["items"][0]["song_id"]
    fb_res = client.post(
        "/feedback", {"kind": "wrong_song", "song_id": first_song, "playlist_id": pid}
    )
    assert fb_res.status_code == 409
    assert fb_res.json()["error"]["code"] == "stale_draft"

    # Discarding the stale draft via chat command still works so the user can recover cleanly.
    discarded = client.chat("cancel", pid)
    assert discarded["type"] == "discarded"
    assert 41 in [i["song_id"] for i in client.get(f"/playlists/{pid}").json()["items"]]


@pytest.mark.parametrize(
    "message,curator_langs,expected_lang",
    [
        ("rainy night drive, sad but not too slow", [], "english"),
        ("canciones tristes para una noche de lluvia", [], "spanish"),
        ("சோகமான பாடல்கள் 5 போடு", [], "tamil"),
        ("mazhai night drive ku sad songs venum", ["english"], "tamil"),
    ],
)
def test_unspecified_language_defaults_to_message_language(
    client, message, curator_langs, expected_lang
):
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", query="sad night", languages=curator_langs, limit=6)),
        lambda d: calls(
            call(
                "propose_changes",
                ops=[
                    {"op": "rename", "name": "Mood Mix"},
                    {"op": "add_songs", "songs": [{"song_id": i} for i in found_ids(d)[:5]]},
                ],
                new_playlist=True,
                brief={"languages": [], "moods": [], "description": ""},
            )
        ),
    )
    result = client.chat(message)
    assert result["type"] == "create"
    assert {i["language"] for i in result["draft"]["items"]} == {expected_lang}
    client.delete("/draft")


def test_mixed_languages_returned_when_requested_or_preferred(client):
    # Explicit mixed-language message ("english and tamil")
    client.llm.script(
        delegate("curator"),
        calls(
            call("search_catalog", languages=["english"], limit=3),
            call("search_catalog", languages=["tamil"], limit=3),
        ),
        lambda d: calls(
            call(
                "propose_changes",
                ops=[
                    {"op": "rename", "name": "Bilingual"},
                    {"op": "add_songs", "songs": [{"song_id": i} for i in found_ids(d)]},
                ],
                new_playlist=True,
                brief={"languages": [], "moods": [], "description": ""},
            )
        ),
    )
    mixed = client.chat("give me english and tamil songs for a drive")
    assert {i["language"] for i in mixed["draft"]["items"]} == {"english", "tamil"}
    client.delete("/draft")

    # Profile preferred_languages with multiple languages
    client.put("/profile", {"preferred_languages": ["spanish", "tamil"]})
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", query="party", limit=10)),
        propose_found(8, name="Preferred Mix"),
    )
    pref = client.chat("upbeat party playlist")
    assert {i["language"] for i in pref["draft"]["items"]} <= {"spanish", "tamil"}
    client.delete("/draft")


@pytest.mark.parametrize(
    "unclear_msg",
    [
        "quiero canciones for a rainy night drive",
        "🎵 ???",
    ],
)
def test_unclear_or_conflicting_language_asks_one_question_without_guessing(client, unclear_msg):
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", query="rainy night", limit=5)),
        calls(
            call("ask_user", question="Which language would you like: English, Spanish, or Tamil?")
        ),
    )
    asked = client.chat(unclear_msg)
    assert asked["type"] == "question" and asked["draft"] is None
    assert any("language is unclear" in e["result"] for e in asked["log"])

    # Answering the question resolves the ambiguity cleanly on the next turn.
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", query="rainy night", limit=5)),
        propose_found(5, name="Resolved"),
    )
    resolved = client.chat("spanish")
    assert resolved["type"] == "create"
    assert {i["language"] for i in resolved["draft"]["items"]} == {"spanish"}
    client.delete("/draft")


def test_can_undo_is_false_when_parent_version_was_pruned(tmp_path, llm):
    from fastapi.testclient import TestClient

    from backend.main import create_app

    from .conftest import make_settings

    app = create_app(
        make_settings(tmp_path, max_versions_per_playlist=3), llm=llm, use_real_ai=False
    )
    with TestClient(app) as http:
        c = Client(http, llm)
        pid = c.post("/playlists", {"name": "V"}).json()["id"]
        for n in range(5):
            c.patch(f"/playlists/{pid}", {"name": f"V{n}"})
        c.post(f"/playlists/{pid}/undo")
        c.post(f"/playlists/{pid}/undo")
        # Branching from an old version causes add_version to prune that parent version.
        view = c.patch(f"/playlists/{pid}", {"name": "Branched"}).json()
        assert view["can_undo"] is False
        assert c.post(f"/playlists/{pid}/undo").status_code == 409


def test_pending_question_does_not_leak_across_playlists_or_survive_commands(client):
    pid_a = client.make_playlist(4, "english", message="make an english mix")["id"]
    pid_b = client.make_playlist(4, "tamil")["id"]

    # Ask a question on Playlist A where the message mentions Spanish.
    client.llm.script(calls(call("ask_user", question="Switch Playlist A to Spanish?")))
    assert client.chat("switch to spanish?", pid_a)["type"] == "question"

    # Switching to Tamil Playlist B must not inherit Playlist A's "spanish" mention.
    op = {"op": "change_language", "languages": ["spanish"]}
    client.llm.script(
        delegate("editor"),
        propose(op),
        calls(call("ask_user", question="Switch Playlist B to Spanish?")),
    )
    res_b = client.chat("make it better", pid_b)
    assert res_b["type"] == "question" and res_b["draft"] is None
    assert any("did not name that language" in e["result"] for e in res_b["log"])

    # Executing a short command clears the pending question on Playlist B.
    assert client.chat("cancel", pid_b)["type"] == "nothing"
    client.llm.script(calls(call("ask_user", question="Another question is allowed now?")))
    assert client.chat("hmm", pid_b)["type"] == "question"


def test_unsupported_language_prompts_forbid_refusal_and_allow_best_effort(client):
    from backend.agents import PROMPTS, SHARED_RULES

    for agent in ("supervisor", "solo"):
        prompt = (SHARED_RULES + PROMPTS[agent]).lower()
        assert "never refuse a music playlist request because of its language" in prompt
        assert '"en" for english or any other language' in prompt

    # Hindi (Devanagari) music request must not be refused; it asks a question in English.
    client.llm.script(
        delegate("curator"),
        calls(call("search_catalog", query="rain romantic", limit=6)),
        calls(
            call(
                "ask_user",
                question="Which language would you like: English, Spanish, or Tamil?",
            )
        ),
    )
    res = client.chat("मुझे बारिश वाले रोमांटिक गाने चाहिए")
    assert res["type"] == "question"
    assert "English, Spanish, or Tamil" in res["reply"]


def test_propose_changes_rejects_self_cancelling_add_and_remove(client):
    pid = client.make_playlist(4, "spanish", message="lista en español")["id"]
    # Step 1: curator finds Blinding Lights (#1) and Hukum (#102).
    # Step 2: editor mistakenly adds #1 & #102 then removes them in the same call -> rejected.
    # Step 3: editor retries cleanly with only add_songs -> succeeds.
    client.llm.script(
        delegate("curator"),
        calls(
            call("search_catalog", title="Blinding Lights"),
            call("search_catalog", title="Hukum"),
        ),
        propose(
            {
                "op": "add_songs",
                "songs": [
                    {"song_id": 1, "reason": "requested", "requested_by_user": True},
                    {"song_id": 102, "reason": "requested", "requested_by_user": True},
                ],
            },
            {"op": "remove_songs", "song_ids": [1, 102]},
        ),
        propose(
            {
                "op": "add_songs",
                "songs": [
                    {"song_id": 1, "reason": "requested", "requested_by_user": True},
                    {"song_id": 102, "reason": "requested", "requested_by_user": True},
                ],
            }
        ),
    )
    res = client.chat("add Blinding Lights and Hukum", pid)
    assert res["type"] == "edit"
    titles = {i["title"] for i in res["draft"]["items"]}
    assert {"Blinding Lights", "Hukum"} <= titles
    assert any("contradictory ops" in e["result"] for e in res["log"])


def test_explicit_title_lookup_ignores_open_playlist_language_in_multi_and_single(client):
    from backend.services import PlaylistService

    pid = client.make_playlist(4, "spanish", message="lista en español")["id"]

    # Multi-agent: even if Curator mistakenly passes languages=['spanish'] on title lookups,
    # Python strips the open playlist's language filter and finds both songs.
    client.llm.script(
        delegate("curator"),
        calls(
            call("search_catalog", title="Blinding Lights", languages=["spanish"]),
            call("search_catalog", title="Hukum", languages=["spanish"]),
        ),
        propose(
            {
                "op": "add_songs",
                "songs": [
                    {"song_id": 1, "reason": "requested", "requested_by_user": True},
                    {"song_id": 102, "reason": "requested", "requested_by_user": True},
                ],
            }
        ),
    )
    res_multi = client.chat("add Blinding Lights and Hukum", pid)
    assert res_multi["type"] == "edit"
    assert {"Blinding Lights", "Hukum"} <= {i["title"] for i in res_multi["draft"]["items"]}
    client.delete("/draft")

    # Single-agent (solo): same deterministic override when solo passes languages=['spanish'].
    settings = client.http.app.state.settings
    from backend.db import connect
    from backend.repository import Repository
    from backend.search import Searcher

    conn = connect(settings.database_path)
    try:
        repo = Repository(conn)
        sid = repo.session_id(client.headers["X-Session-Token"])
        client.llm.script(
            calls(call("search_catalog", title="Blinding Lights", languages=["spanish"])),
            propose(
                {
                    "op": "add_songs",
                    "songs": [{"song_id": 1, "reason": "requested", "requested_by_user": True}],
                }
            ),
        )
        svc = PlaylistService(repo, Searcher(repo, None), settings, sid, client.llm)
        res_single = svc.chat("add Blinding Lights", pid, mode="single")
        assert res_single["type"] == "edit"
        assert "Blinding Lights" in {i["title"] for i in res_single["draft"]["items"]}
    finally:
        conn.close()
