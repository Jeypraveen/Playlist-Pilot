"""Use cases. This is the only place that turns an approved proposal into saved data."""

from . import messages
from .agents import new_run, run_agents
from .config import Settings
from .llm import LLM, LimitError, LLMError
from .models import OPERATIONS
from .operations import OperationContext, apply_operations, diff, empty_state, total_seconds
from .repository import Repository
from .search import Searcher, artist_names, load_profile, primary_artist


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str, details: dict | None = None):
        super().__init__(message)
        self.status, self.code, self.message, self.details = status, code, message, details


def not_found(what: str) -> AppError:
    return AppError(404, "not_found", f"{what} not found.")


class PlaylistService:
    def __init__(
        self,
        repo: Repository,
        searcher: Searcher,
        settings: Settings,
        sid: int,
        llm: LLM | None = None,
        mb_client=None,
    ):
        self.repo, self.searcher, self.settings, self.sid, self.llm, self.mb_client = (
            repo,
            searcher,
            settings,
            sid,
            llm,
            mb_client,
        )
        self._songs: dict[int, dict] | None = None

    # --- helpers ----------------------------------------------------------
    @property
    def songs(self) -> dict[int, dict]:
        if self._songs is None:
            self._songs = {s["id"]: s for s in self.repo.all_songs()}
        return self._songs

    def _prune(self, state: dict) -> dict:
        """Drop songs an admin has since deleted from the catalog."""
        return {**state, "items": [i for i in state["items"] if i["song_id"] in self.songs]}

    def _owned(self, playlist_id: int) -> dict:
        playlist = self.repo.playlist(self.sid, playlist_id)
        if not playlist:
            raise not_found("Playlist")
        return playlist

    def _state(self, playlist: dict) -> dict:
        return {
            "name": playlist["name"],
            "brief": {**empty_state()["brief"], **playlist["brief"]},
            "items": [
                {k: i[k] for k in ("song_id", "added_by", "reason")}
                for i in self.repo.items(playlist["id"])
            ],
        }

    def _items_view(self, items: list[dict]) -> list[dict]:
        keys = (
            "title",
            "artist",
            "singers",
            "composer",
            "film",
            "year",
            "era",
            "title_latin",
            "artist_latin",
            "language",
            "duration_sec",
            "mood",
            "tempo",
            "bass",
            "source",
            "verified",
            "estimated",
        )
        return [
            {
                "item_id": i.get("item_id"),
                "song_id": i["song_id"],
                "added_by": i["added_by"],
                "reason": i["reason"],
                **{k: self.songs[i["song_id"]][k] for k in keys},
            }
            for i in items
        ]

    def playlist_view(self, playlist_id: int) -> dict:
        playlist = self._owned(playlist_id)
        items = self.repo.items(playlist_id)
        version = self.repo.version(playlist_id, playlist["current_version"])
        parent = (
            version
            and version["parent_no"]
            and self.repo.version(playlist_id, version["parent_no"])
        )
        return {
            "id": playlist_id,
            "name": playlist["name"],
            "version": playlist["current_version"],
            "can_undo": bool(parent),
            "total_seconds": total_seconds({"items": items}, self.songs),
            "items": self._items_view(items),
        }

    def draft_view(self) -> dict | None:
        draft = self.repo.draft(self.sid)
        if not draft:
            return None
        base = empty_state()
        if draft["playlist_id"]:
            base = self._state(self._owned(draft["playlist_id"]))
        state = self._prune(draft["state"])
        change = diff(base, state, self.songs)
        for key in ("added", "removed", "protected_removals"):
            change[key] = [
                {"song_id": i, "title": self.songs[i]["title"], "artist": self.songs[i]["artist"]}
                for i in change[key]
            ]
        return {
            "playlist_id": draft["playlist_id"],
            "kind": draft["kind"],
            "name": state["name"],
            "items": self._items_view(state["items"]),
            "diff": change,
            "notes": draft["notes"],
        }

    # --- saving -----------------------------------------------------------
    def _commit(self, playlist_id: int, state: dict, summary: str) -> None:
        """Write a new version. Call inside a transaction."""
        playlist = self._owned(playlist_id)
        number = self.repo.add_version(
            playlist_id,
            playlist["current_version"],
            summary,
            state,
            self.settings.max_versions_per_playlist,
        )
        self.repo.write_state(playlist_id, state, number)

    def _create(self, name: str, brief: dict) -> int:
        if len(self.repo.list_playlists(self.sid)) >= self.settings.max_playlists_per_session:
            raise AppError(409, "playlist_limit", "Playlist limit reached. Delete one first.")
        playlist_id = self.repo.create_playlist(self.sid, name, brief)
        self.repo.add_version(
            playlist_id,
            None,
            "Created",
            {**empty_state(name), "brief": brief},
            self.settings.max_versions_per_playlist,
        )
        return playlist_id

    def approve(self, confirm_destructive: bool) -> dict:
        with self.repo.transaction():
            draft = self.repo.draft(self.sid)
            if not draft:
                raise AppError(409, "no_draft", messages.say("en", "no_draft"))
            state = self._prune(draft["state"])
            playlist_id = draft["playlist_id"]
            if playlist_id:
                playlist = self._owned(playlist_id)
                if playlist["current_version"] != draft["base_version"]:
                    raise AppError(
                        409, "stale_draft", "The playlist changed since this preview. Ask again."
                    )
                base = self._state(playlist)
            else:
                base = empty_state()
            change = diff(base, state, self.songs)
            if change["needs_confirmation"] and not confirm_destructive:
                raise AppError(
                    409,
                    "confirmation_required",
                    messages.say("en", "confirm"),
                    {
                        "protected_removals": [
                            self.songs[i]["title"] for i in change["protected_removals"]
                        ],
                        "removed_count": len(change["removed"]),
                    },
                )
            if draft["kind"] == "undo":
                self._restore_parent(playlist_id, state)
            else:
                if not playlist_id:
                    playlist_id = self._create(state["name"], state["brief"])
                self._commit(
                    playlist_id, state, f"+{len(change['added'])} -{len(change['removed'])}"
                )
            self.repo.delete_draft(self.sid)
            self.repo.clear_pending_question(self.sid)
        return self.playlist_view(playlist_id)

    def _parent_version(self, playlist_id: int) -> dict:
        playlist = self._owned(playlist_id)
        current = self.repo.version(playlist_id, playlist["current_version"])
        parent = (
            current
            and current["parent_no"]
            and self.repo.version(playlist_id, current["parent_no"])
        )
        if not parent:
            raise AppError(409, "nothing_to_undo", messages.say("en", "nothing_to_undo"))
        return parent

    def _restore_parent(self, playlist_id: int, state: dict) -> None:
        parent = self._parent_version(playlist_id)
        self.repo.write_state(playlist_id, state, parent["version_no"])

    def undo(self, playlist_id: int, confirm_destructive: bool) -> dict:
        """Direct undo from the UI button: no LLM involved."""
        with self.repo.transaction():
            state = self._prune(self._parent_version(playlist_id)["state"])
            change = diff(self._state(self._owned(playlist_id)), state, self.songs)
            if change["protected_removals"] and not confirm_destructive:
                raise AppError(
                    409,
                    "confirmation_required",
                    "Undo would remove songs you added. Confirm to continue.",
                    {
                        "protected_removals": [
                            self.songs[i]["title"] for i in change["protected_removals"]
                        ]
                    },
                )
            self._restore_parent(playlist_id, state)
            self.repo.delete_draft(self.sid)
            self.repo.clear_pending_question(self.sid)
        return self.playlist_view(playlist_id)

    # --- manual CRUD (a click by the user is the approval) ----------------
    def create_playlist(self, name: str) -> dict:
        with self.repo.transaction():
            playlist_id = self._create(name, empty_state()["brief"])
        return self.playlist_view(playlist_id)

    def delete_playlist(self, playlist_id: int, confirm: bool) -> None:
        self._owned(playlist_id)
        if not confirm:
            raise AppError(409, "confirmation_required", "Deleting a playlist cannot be undone.")
        self.repo.delete_playlist(self.sid, playlist_id)

    def rename_playlist(self, playlist_id: int, name: str) -> dict:
        with self.repo.transaction():
            state = self._state(self._owned(playlist_id))
            self._commit(playlist_id, {**state, "name": name}, "Renamed")
        return self.playlist_view(playlist_id)

    def _item_index(self, playlist_id: int, item_id: int) -> int:
        ids = [i["item_id"] for i in self.repo.items(playlist_id)]
        if item_id not in ids:
            raise not_found("Playlist item")
        return ids.index(item_id)

    def add_item(self, playlist_id: int, song_id: int, position: int | None) -> dict:
        with self.repo.transaction():
            state = self._state(self._owned(playlist_id))
            if song_id not in self.songs:
                raise not_found("Song")
            if len(state["items"]) >= self.settings.max_playlist_size:
                raise AppError(409, "playlist_full", "This playlist is full.")
            item = {"song_id": song_id, "added_by": "user", "reason": "added by you"}
            state["items"].insert((position or len(state["items"]) + 1) - 1, item)
            self._commit(playlist_id, state, "Added a song")
        return self.playlist_view(playlist_id)

    def move_item(self, playlist_id: int, item_id: int, position: int) -> dict:
        with self.repo.transaction():
            state = self._state(self._owned(playlist_id))
            item = state["items"].pop(self._item_index(playlist_id, item_id))
            state["items"].insert(position - 1, item)
            self._commit(playlist_id, state, "Moved a song")
        return self.playlist_view(playlist_id)

    def remove_item(self, playlist_id: int, item_id: int, confirm: bool) -> dict:
        with self.repo.transaction():
            state = self._state(self._owned(playlist_id))
            index = self._item_index(playlist_id, item_id)
            if state["items"][index]["added_by"] == "user" and not confirm:
                raise AppError(409, "confirmation_required", "You added this song. Remove it?")
            state["items"].pop(index)
            self._commit(playlist_id, state, "Removed a song")
        return self.playlist_view(playlist_id)

    # --- chat -------------------------------------------------------------
    def chat(self, message: str, playlist_id: int | None, mode: str = "multi") -> dict:
        message = message.strip()
        if not message:
            raise AppError(422, "empty_message", "Type a message first.")
        if len(message) > self.settings.max_message_chars:
            raise AppError(
                413,
                "message_too_long",
                f"Keep messages under {self.settings.max_message_chars} characters.",
            )
        playlist = self._owned(playlist_id) if playlist_id else None
        language = messages.detect_language(message)
        draft = self.repo.draft(self.sid)
        raw_pending = self.repo.pending_question(self.sid)
        pending = raw_pending if raw_pending and raw_pending["playlist_id"] == playlist_id else None
        matching_draft = draft if draft and draft["playlist_id"] == playlist_id else None
        command = messages.command_for(message, allow_confirm=bool(matching_draft and not pending))
        if command:
            return self._command(command, playlist_id, language, message)

        if draft and draft["playlist_id"] != playlist_id:
            return self._reply(
                message,
                messages.say(language, "pending_draft", name=self._draft_label(draft)),
                "nothing",
            )
        if raw_pending and not pending:
            self.repo.clear_pending_question(self.sid)
        if (
            matching_draft
            and playlist
            and matching_draft["base_version"] != playlist["current_version"]
        ):
            raise AppError(
                409, "stale_draft", "The playlist changed since this preview. Ask again."
            )
        base = self._state(playlist) if playlist else None
        working = self._prune(matching_draft["state"]) if matching_draft else None
        if not self.llm:
            return self._reply(message, messages.say(language, "ai_down"), "error")
        if hasattr(self.llm, "start_chat"):
            self.llm.start_chat(self.settings.chat_deadline_seconds)
        run = new_run(
            self.llm,
            self.searcher,
            self.sid,
            message,
            base,
            working,
            self.settings,
            history=self.repo.recent_messages(self.sid),
            pending_question=pending
            and {"earlier_message": pending["original_message"], "you_asked": pending["question"]},
            can_undo=bool(playlist_id and self.playlist_view(playlist_id)["can_undo"]),
            mb_client=self.mb_client,
        )
        if pending:
            # The original request still counts when deciding what the user named.
            run.ops.message = f"{pending['original_message']} {message}"
        try:
            run_agents(run, mode)
        except (LLMError, LimitError) as exc:
            key = "ai_limit" if isinstance(exc, LimitError) else "ai_down"
            run.record("system", "stop", str(exc) or "daily AI limit reached")
            self.repo.add_log(self.sid, run.log)
            return self._reply(message, messages.say(language, key), "error", run.log)
        self._songs = run.ops.songs
        self.repo.clear_pending_question(self.sid)
        self.repo.add_log(self.sid, run.log)
        # Reply in Spanish/Tamil only when the message has clear signals for that language.
        reply_lang = language if language in ("es", "ta") else "en"
        return self._finish_chat(run, message, playlist, reply_lang)

    def _finish_chat(self, run, message: str, playlist: dict | None, language: str) -> dict:
        extra = []
        if run.not_found:
            extra.append(
                messages.say(language, "not_found", items=", ".join(dict.fromkeys(run.not_found)))
            )
        if run.relaxed:
            extra.append(messages.say(language, "relaxed", items=", ".join(run.relaxed)))

        def reply(text: str, kind: str) -> dict:
            result = self._reply(message, " ".join([text, *extra]), kind, run.log)
            result["operations"] = run.op_names
            result["steps"] = run.steps
            if run.resolution is not None:
                result["resolution"] = run.resolution
            return result

        if run.outcome == "question":
            self.repo.set_pending_question(
                self.sid, message, run.question, playlist["id"] if playlist else None
            )
            return reply(run.question, "question")
        if run.outcome == "refusal":
            return reply(messages.say(language, "refusal"), "refusal")
        if run.outcome == "undo":
            self._save_undo_draft(playlist["id"])
            return reply(messages.say(language, "undo_preview"), "undo")
        if run.outcome != "proposal":
            key = "step_limit" if run.outcome == "step_limit" else "nothing"
            if run.not_found and key == "nothing":
                key = "no_change"
            return reply(messages.say(language, key), run.outcome or "nothing")

        # A "new playlist" proposal never overwrites one that has songs.
        target = None if run.is_new and run.base and run.base["items"] else playlist
        base = self._state(target) if target else empty_state()
        change = diff(base, run.proposal, self.songs)
        notes = run.notes
        if not change["changed"]:
            extra.extend(notes)
            return reply(messages.say(language, "no_change"), "nothing")
        self.repo.save_draft(
            self.sid,
            target["id"] if target else None,
            target["current_version"] if target else None,
            "change",
            run.proposal,
            notes,
        )
        text = messages.say(
            language,
            "preview",
            name=run.proposal["name"],
            added=len(change["added"]),
            removed=len(change["removed"]),
            count=change["count"][1],
            minutes=round(change["seconds"][1] / 60),
        )
        if change["needs_confirmation"]:
            text += " " + messages.say(language, "confirm")
        extra.extend(notes)
        return reply(text, "create" if run.is_new else "edit")

    def _save_undo_draft(self, playlist_id: int) -> None:
        playlist = self._owned(playlist_id)
        state = self._prune(self._parent_version(playlist_id)["state"])
        self.repo.save_draft(self.sid, playlist_id, playlist["current_version"], "undo", state, [])

    @staticmethod
    def _draft_label(draft: dict) -> str:
        return draft["state"].get("name") or "New playlist"

    def _command(self, command: str, playlist_id: int | None, language: str, message: str) -> dict:
        draft = self.repo.draft(self.sid)
        if draft and draft["playlist_id"] != playlist_id:
            return self._reply(
                message,
                messages.say(language, "pending_draft", name=self._draft_label(draft)),
                "nothing",
            )
        try:
            self.repo.clear_pending_question(self.sid)
            if command == "approve":
                saved = self.approve(confirm_destructive=False)
                result = self._reply(
                    message, messages.say(language, "approved", name=saved["name"]), "approved"
                )
                result["playlist_id"] = saved["id"]
                return result
            if draft:  # "undo" or "cancel" with a preview open just drops the preview
                self.repo.delete_draft(self.sid)
                return self._reply(message, messages.say(language, "discarded"), "discarded")
            if command == "discard":
                return self._reply(message, messages.say(language, "no_draft"), "nothing")
            if not playlist_id:
                return self._reply(message, messages.say(language, "nothing_to_undo"), "nothing")
            self._save_undo_draft(playlist_id)
            return self._reply(message, messages.say(language, "undo_preview"), "undo")
        except AppError as exc:
            key = {
                "confirmation_required": "confirm",
                "no_draft": "no_draft",
                "nothing_to_undo": "nothing_to_undo",
            }.get(exc.code)
            if not key:
                raise
            return self._reply(message, messages.say(language, key), "nothing")

    def _reply(self, message: str, text: str, kind: str, log: list | None = None) -> dict:
        self.repo.add_message(self.sid, "user", message)
        self.repo.add_message(self.sid, "mood", text[:500])
        return {
            "reply": text,
            "type": kind,
            "log": log or [],
            "draft": self.draft_view(),
            "steps": 0,
            "operations": [],
        }

    # --- profile and feedback ---------------------------------------------
    def profile_view(self) -> dict:
        profile = load_profile(self.repo, self.sid)
        effects = []
        if profile.liked_artists:
            effects.append(f"Boosts artists you liked: {', '.join(sorted(profile.liked_artists))}.")
        if profile.skipped_ids:
            effects.append(
                f"Ranks {len(profile.skipped_ids)} skipped song(s) lower and does not "
                "use them to fill playlists."
            )
        if profile.wrong_ids:
            effects.append(f"Never picks {len(profile.wrong_ids)} song(s) you marked wrong.")
        if profile.blocked_artists:
            effects.append(f"Never picks: {', '.join(sorted(profile.blocked_artists))}.")
        if profile.preferred_languages:
            effects.append(
                f"Prefers {', '.join(profile.preferred_languages)} when you don't name a language."
            )
        return {
            "preferred_languages": profile.preferred_languages,
            "feedback": self.repo.feedback(self.sid),
            "effects": effects,
        }

    def feedback(self, kind: str, song_id: int, playlist_id: int | None) -> dict:
        """Record feedback. Playlist changes it implies are only previewed."""
        if song_id not in self.songs:
            raise not_found("Song")
        playlist = self._owned(playlist_id) if playlist_id else None
        if playlist and kind in ("wrong_song", "block_artist"):
            draft = self.repo.draft(self.sid)
            if draft and draft["playlist_id"] != playlist["id"]:
                raise AppError(
                    409,
                    "pending_draft_exists",
                    messages.say("en", "pending_draft", name=self._draft_label(draft)),
                )
            if draft and draft["base_version"] != playlist["current_version"]:
                raise AppError(
                    409, "stale_draft", "The playlist changed since this preview. Ask again."
                )
        song = self.songs[song_id]
        self.repo.add_feedback(self.sid, kind, song_id, song["artist"])
        if playlist and kind in ("wrong_song", "block_artist"):
            self._preview_feedback(playlist, kind, song)
        return {"profile": self.profile_view(), "draft": self.draft_view()}

    def _preview_feedback(self, playlist: dict, kind: str, song: dict) -> None:
        draft = self.repo.draft(self.sid)
        if draft and draft["playlist_id"] == playlist["id"]:
            base = self._prune(draft["state"])
        else:
            base = self._state(playlist)
        profile = load_profile(self.repo, self.sid)
        present = [i["song_id"] for i in base["items"]]
        if kind == "wrong_song":
            if song["id"] not in present:
                return
            ops = [{"op": "replace_song", "song_id": song["id"]}]
        else:
            blocked = primary_artist(song["artist"]).lower()
            ids = [i for i in present if blocked in artist_names(self.songs[i]["artist"])]
            if not ids:
                return
            ops = [{"op": "remove_songs", "song_ids": sorted(set(ids))}]
        ctx = OperationContext(searcher=self.searcher, profile=profile)
        state = apply_operations(base, OPERATIONS.validate_python(ops), ctx)
        self.repo.save_draft(
            self.sid, playlist["id"], playlist["current_version"], "change", state, list(ctx.notes)
        )
