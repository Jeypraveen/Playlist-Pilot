"""Application factory. Run with: uvicorn backend.main:app"""

import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import router
from .config import Settings, get_settings
from .db import connect, initialise
from .llm import LLM, Embedder, LimitError, build_embedder, build_providers
from .repository import Repository
from .search import sync_embeddings
from .security import BodyLimitMiddleware, today
from .services import AppError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
# HTTP client loggers can print request details; keep them quiet.
for noisy in ("httpx", "httpcore", "httpx2", "httpcore2", "google_genai", "groq"):
    logging.getLogger(noisy).setLevel(logging.WARNING)
log = logging.getLogger("pilot")


def warm_embeddings(settings: Settings, embedder: Embedder) -> None:
    conn = connect(settings.database_path)
    try:
        repo = Repository(conn)

        def budget() -> None:
            if not repo.hit("llm_global", today(), settings.llm_calls_per_day_global):
                raise LimitError

        log.info("embedded %d song(s)", sync_embeddings(repo, embedder, budget))
    except Exception as exc:  # search falls back to keywords
        log.warning("embedding sync failed: %s", type(exc).__name__)
    finally:
        conn.close()


def error(status: int, code: str, message: str, details: dict | None = None) -> JSONResponse:
    body = {"code": code, "message": message}
    if details:
        body["details"] = details
    return JSONResponse({"error": body}, status_code=status)


def create_app(
    settings: Settings | None = None,
    llm: LLM | None = None,
    embedder: Embedder | None = None,
    use_real_ai: bool = True,
    mb_client=None,
) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        initialise(settings.database_path)  # reseeds the catalog after a wipe
        if app.state.embedder:
            threading.Thread(
                target=warm_embeddings, args=(settings, app.state.embedder), daemon=True
            ).start()
        yield

    app = FastAPI(title="Playlist Pilot", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.llm = llm
    app.state.use_real_ai = use_real_ai
    app.state.mb_client = mb_client
    app.state.providers = build_providers(settings) if use_real_ai and not llm else []
    app.state.embedder = embedder or (build_embedder(settings) if use_real_ai else None)

    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError):
        return error(exc.status, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, exc: RequestValidationError):
        # Report field names only; never echo submitted values.
        fields = sorted({".".join(map(str, e["loc"][1:])) for e in exc.errors()})
        return error(422, "invalid_request", "The request is not valid.", {"fields": fields})

    @app.middleware("http")
    async def safety_net(request: Request, call_next):
        try:
            response = await call_next(request)
        except Exception as exc:
            log.error("unhandled %s on %s", type(exc).__name__, request.url.path)
            return error(500, "server_error", "Something went wrong. Please try again.")
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    app.add_middleware(BodyLimitMiddleware, max_bytes=settings.max_body_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "X-Session-Token", "X-Admin-Key"],
    )
    app.include_router(router)
    return app


def __getattr__(name: str):
    """Build the app only when the server asks for `backend.main:app`."""
    if name == "app":
        globals()["app"] = create_app()
        return globals()["app"]
    raise AttributeError(name)
