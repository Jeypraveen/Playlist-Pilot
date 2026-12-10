"""HTTP routes. Business rules live in services.py."""

import secrets
import sqlite3
from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request

from . import messages
from . import models as m
from .db import connect
from .llm import FallbackLLM, LimitError
from .repository import Repository
from .resolver import MusicBrainzClient
from .search import Searcher, sync_embeddings
from .security import check_admin, check_request_limits, client_key, limit, today
from .services import AppError, PlaylistService, not_found

router = APIRouter(prefix="/api")


def get_repo(request: Request) -> Iterator[Repository]:
    conn = connect(request.app.state.settings.database_path)
    try:
        yield Repository(conn)
    finally:
        conn.close()


Repo = Annotated[Repository, Depends(get_repo)]


def limited_repo(request: Request, repo: Repo) -> Repository:
    settings = request.app.state.settings
    check_request_limits(repo, client_key(request, settings), settings)
    return repo


Limited = Annotated[Repository, Depends(limited_repo)]


def _ai_budget(repo: Repository, maximum: int):
    def count() -> None:
        if not repo.hit("llm_global", today(), maximum):
            raise LimitError("daily AI limit reached")

    return count


def get_service(
    request: Request,
    repo: Limited,
    x_session_token: Annotated[str | None, Header(max_length=100)] = None,
) -> PlaylistService:
    sid = repo.session_id(x_session_token) if x_session_token else None
    if sid is None:
        raise AppError(401, "invalid_session", "Session expired. A new one is needed.")
    state = request.app.state
    budget = _ai_budget(repo, state.settings.llm_calls_per_day_global)
    llm = state.llm
    if llm is None and state.providers:
        llm = FallbackLLM(state.providers, state.settings.llm_retries, budget)
    searcher = Searcher(repo, state.embedder, budget)
    mb_client = state.mb_client
    if mb_client is None and state.use_real_ai and state.settings.resolver_mode == "hybrid":
        mb_client = MusicBrainzClient(
            repo,
            user_agent=state.settings.musicbrainz_user_agent,
            timeout_seconds=state.settings.musicbrainz_timeout_seconds,
        )
    return PlaylistService(repo, searcher, state.settings, sid, llm, mb_client=mb_client)


Service = Annotated[PlaylistService, Depends(get_service)]


# --- public ------------------------------------------------------------------
@router.get("/health")
def health(repo: Repo) -> dict:
    return {"status": "ok", "songs": repo.song_count()}


@router.get("/config")
def config(request: Request) -> dict:
    s = request.app.state.settings
    return {
        "bot_name": s.bot_name,
        "resolver_mode": s.resolver_mode,
        "greeting": messages.say("en", "greeting", bot=s.bot_name),
        "max_message_chars": s.max_message_chars,
        "ai_available": bool(request.app.state.llm or request.app.state.providers),
        "notices": [
            "Messages are sent to third-party AI services (Google Gemini, Groq). "
            "Do not enter personal information.",
            "This is a demo on free hosting: playlists can be reset when the server restarts "
            "or sleeps.",
        ],
    }


@router.post("/session", status_code=201)
def create_session(request: Request, repo: Limited) -> dict:
    s = request.app.state.settings
    limit(repo, f"session:{client_key(request, s)}", s.sessions_per_day_per_ip, today())
    token = secrets.token_urlsafe(32)
    repo.create_session(token)
    repo.prune_counters()
    return {"token": token}


# --- chat and preview --------------------------------------------------------
@router.post("/chat")
def chat(request: Request, body: m.ChatIn, service: Service) -> dict:
    s = request.app.state.settings
    draft = service.repo.draft(service.sid)
    has_matching_draft = bool(draft and draft["playlist_id"] == body.playlist_id)
    raw_pending = service.repo.pending_question(service.sid)
    matching_pending = (
        raw_pending if raw_pending and raw_pending["playlist_id"] == body.playlist_id else None
    )
    allow_confirm = has_matching_draft and not matching_pending
    if not messages.command_for(body.message, allow_confirm=allow_confirm):
        limit(service.repo, f"chat:{client_key(request, s)}", s.chats_per_day_per_ip, today())
    return service.chat(body.message, body.playlist_id)


@router.get("/draft")
def get_draft(service: Service) -> dict:
    return {"draft": service.draft_view()}


@router.post("/draft/approve")
def approve(body: m.ApproveIn, service: Service) -> dict:
    return service.approve(body.confirm_destructive)


@router.delete("/draft", status_code=204)
def discard(service: Service) -> None:
    service.repo.delete_draft(service.sid)
    service.repo.clear_pending_question(service.sid)


# --- playlists ----------------------------------------------------------------
@router.get("/playlists")
def list_playlists(service: Service) -> list[dict]:
    return service.repo.list_playlists(service.sid)


@router.post("/playlists", status_code=201)
def create_playlist(body: m.NameIn, service: Service) -> dict:
    return service.create_playlist(body.name)


@router.get("/playlists/{playlist_id}")
def get_playlist(playlist_id: int, service: Service) -> dict:
    return service.playlist_view(playlist_id)


@router.patch("/playlists/{playlist_id}")
def rename_playlist(playlist_id: int, body: m.NameIn, service: Service) -> dict:
    return service.rename_playlist(playlist_id, body.name)


@router.delete("/playlists/{playlist_id}", status_code=204)
def delete_playlist(playlist_id: int, service: Service, confirm: bool = False) -> None:
    service.delete_playlist(playlist_id, confirm)


@router.post("/playlists/{playlist_id}/items", status_code=201)
def add_item(playlist_id: int, body: m.ItemIn, service: Service) -> dict:
    return service.add_item(playlist_id, body.song_id, body.position)


@router.patch("/playlists/{playlist_id}/items/{item_id}")
def move_item(playlist_id: int, item_id: int, body: m.MoveIn, service: Service) -> dict:
    return service.move_item(playlist_id, item_id, body.position)


@router.delete("/playlists/{playlist_id}/items/{item_id}")
def remove_item(playlist_id: int, item_id: int, service: Service, confirm: bool = False) -> dict:
    return service.remove_item(playlist_id, item_id, confirm)


@router.get("/playlists/{playlist_id}/versions")
def versions(playlist_id: int, service: Service) -> list[dict]:
    current = service.playlist_view(playlist_id)["version"]
    return [
        {**v, "current": v["version_no"] == current} for v in service.repo.versions(playlist_id)
    ]


@router.post("/playlists/{playlist_id}/undo")
def undo(playlist_id: int, service: Service, body: m.ApproveIn | None = None) -> dict:
    return service.undo(playlist_id, bool(body and body.confirm_destructive))


# --- catalog, profile, feedback, logs ----------------------------------------
@router.get("/songs")
def search_songs(service: Service, q: Annotated[str, Query(max_length=100)] = "") -> list[dict]:
    return service.repo.search_songs_text(q, 30)


@router.get("/profile")
def profile(service: Service) -> dict:
    return service.profile_view()


@router.put("/profile")
def set_preferences(body: m.PreferencesIn, service: Service) -> dict:
    service.repo.set_preferred_languages(service.sid, list(dict.fromkeys(body.preferred_languages)))
    return service.profile_view()


@router.delete("/profile")
def reset_profile(service: Service, confirm: bool = False) -> dict:
    if not confirm:
        raise AppError(409, "confirmation_required", "This clears all your feedback.")
    service.repo.reset_profile(service.sid)
    return service.profile_view()


@router.post("/feedback", status_code=201)
def feedback(body: m.FeedbackIn, service: Service) -> dict:
    return service.feedback(body.kind, body.song_id, body.playlist_id)


@router.delete("/feedback/{feedback_id}")
def delete_feedback(feedback_id: int, service: Service) -> dict:
    if not service.repo.delete_feedback(service.sid, feedback_id):
        raise not_found("Feedback")
    return service.profile_view()


@router.get("/logs")
def logs(service: Service) -> list[dict]:
    return service.repo.logs(service.sid)


# --- admin --------------------------------------------------------------------
def admin_repo(
    request: Request,
    repo: Limited,
    x_admin_key: Annotated[str | None, Header(max_length=200)] = None,
) -> Repository:
    check_admin(request.app.state.settings, x_admin_key)
    return repo


Admin = Annotated[Repository, Depends(admin_repo)]


def _refresh_embedding(request: Request, repo: Repository, song_id: int) -> bool:
    """Recompute vectors whose text changed. A stale vector is removed if that fails."""
    embedder = request.app.state.embedder
    if embedder:
        try:
            sync_embeddings(
                repo,
                embedder,
                _ai_budget(repo, request.app.state.settings.llm_calls_per_day_global),
            )
            return True
        except Exception:
            pass
    repo.set_embedding(song_id, None, None)
    return False


@router.get("/admin/songs")
def admin_list(repo: Admin, q: Annotated[str, Query(max_length=100)] = "") -> list[dict]:
    return repo.search_songs_text(q, 500)


@router.post("/admin/songs", status_code=201)
def admin_add(request: Request, body: m.SongIn, repo: Admin) -> dict:
    try:
        song_id = repo.insert_song(body.model_dump())
    except sqlite3.IntegrityError:
        raise AppError(409, "duplicate_song", "That title and artist already exist.") from None
    embedded = _refresh_embedding(request, repo, song_id)
    return {**repo.song(song_id), "embedded": embedded}


@router.put("/admin/songs/{song_id}")
def admin_edit(request: Request, song_id: int, body: m.SongIn, repo: Admin) -> dict:
    try:
        if not repo.update_song(song_id, body.model_dump()):
            raise not_found("Song")
    except sqlite3.IntegrityError:
        raise AppError(409, "duplicate_song", "That title and artist already exist.") from None
    embedded = _refresh_embedding(request, repo, song_id)
    return {**repo.song(song_id), "embedded": embedded}


@router.delete("/admin/songs/{song_id}", status_code=204)
def admin_delete(song_id: int, repo: Admin, confirm: bool = False) -> None:
    if not confirm:
        raise AppError(409, "confirmation_required", "This removes the song from all playlists.")
    if not repo.delete_song(song_id):
        raise not_found("Song")
