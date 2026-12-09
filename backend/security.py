"""Rate limits, payload limits and admin authentication."""

import hashlib
import hmac
import time

from fastapi import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .config import Settings
from .repository import Repository
from .services import AppError


def client_key(request: Request, settings: Settings) -> str:
    """Hashed client IP. X-Forwarded-For is only read behind a declared proxy."""
    ip = request.client.host if request.client else "unknown"
    forwarded = [
        p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()
    ]
    hops = settings.trusted_proxy_hops
    if hops and len(forwarded) >= hops:
        ip = forwarded[-hops]  # entries further left can be forged by the client
    return hashlib.sha256(ip.encode()).hexdigest()[:16]


def today() -> str:
    return time.strftime("%Y-%m-%d", time.gmtime())


def limit(repo: Repository, bucket: str, maximum: int, period: str) -> None:
    if not repo.hit(bucket, period, maximum):
        raise AppError(429, "rate_limited", "Too many requests. Please try again later.")


def check_request_limits(repo: Repository, key: str, settings: Settings) -> None:
    minute = time.strftime("%Y-%m-%dT%H:%M", time.gmtime())
    limit(repo, f"min:{key}", settings.requests_per_minute_per_ip, minute)
    limit(repo, f"day:{key}", settings.requests_per_day_per_ip, today())


def check_admin(settings: Settings, supplied: str | None) -> None:
    expected = settings.admin_api_key.get_secret_value() if settings.admin_api_key else ""
    if not expected:
        raise AppError(404, "not_found", "Not found.")  # admin API is disabled
    if not supplied or not hmac.compare_digest(supplied.encode(), expected.encode()):
        raise AppError(401, "unauthorized", "Admin key missing or wrong.")


class BodyLimitMiddleware:
    """Reject oversized bodies, whether or not Content-Length is honest."""

    def __init__(self, app: ASGIApp, max_bytes: int):
        self.app, self.max_bytes = app, max_bytes

    @staticmethod
    def _too_large() -> JSONResponse:
        return JSONResponse(
            {"error": {"code": "payload_too_large", "message": "Request is too large."}},
            status_code=413,
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        for header_name, header_val in scope.get("headers", ()):
            if header_name.lower() == b"content-length":
                try:
                    declared = int(header_val.decode("ascii").strip())
                except ValueError:
                    return await self._too_large()(scope, receive, send)
                if declared > self.max_bytes or declared < 0:
                    return await self._too_large()(scope, receive, send)
        buf, more = bytearray(), True
        while more:
            message: Message = await receive()
            if message["type"] != "http.request":
                return None
            chunk = message.get("body", b"")
            if len(buf) + len(chunk) > self.max_bytes:
                return await self._too_large()(scope, receive, send)
            buf.extend(chunk)
            more = message.get("more_body", False)
        body = bytes(buf)
        delivered = False

        async def replay() -> Message:
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": body, "more_body": False}

        return await self.app(scope, replay, send)
