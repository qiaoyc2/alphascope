"""Loopback HTTP boundary and bounded JSON request bodies."""

from __future__ import annotations

import logging
import re

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send


MAX_REQUEST_BYTES = 16_384
_HOST = re.compile(rb"(?:localhost|127\.0\.0\.1|\[::1\])(?::([0-9]{1,5}))?", re.IGNORECASE)
_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
logger = logging.getLogger(__name__)


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status,
                        headers={"Cache-Control": "no-store"})


class LoopbackBoundary:
    def __init__(self, app: ASGIApp, origins: tuple[str, ...]):
        self.app = app
        self.origins = frozenset(origin.encode("ascii") for origin in origins)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        hosts = [value for key, value in scope["headers"] if key == b"host"]
        match = _HOST.fullmatch(hosts[0]) if len(hosts) == 1 else None
        if match is None or (match[1] is not None and not 1 <= int(match[1]) <= 65535):
            await error_response(400, "invalid_host", "AlphaScope requires a loopback Host.")(scope, receive, send)
            return

        origins = [value for key, value in scope["headers"] if key == b"origin"]
        browser_site = dict(scope["headers"]).get(b"sec-fetch-site")
        same_origin = b"http://" + hosts[0].lower()
        allowed_origins = self.origins | {same_origin}
        unsafe = scope["method"] not in _SAFE_METHODS
        if (origins and (len(origins) != 1 or origins[0] not in allowed_origins)
                or (unsafe and not origins and browser_site not in (None, b"same-origin"))):
            await error_response(403, "origin_forbidden", "This browser origin is not allowed.")(scope, receive, send)
            return

        lengths = [value for key, value in scope["headers"] if key == b"content-length"]
        if lengths and (len(lengths) != 1 or len(lengths[0]) > 8 or not lengths[0].isdigit()
                        or int(lengths[0]) > MAX_REQUEST_BYTES):
            await error_response(413, "body_too_large", "The request exceeds the local body limit.")(
                scope, receive, send,
            )
            return

        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body.extend(message.get("body", b""))
            if len(body) > MAX_REQUEST_BYTES:
                await error_response(413, "body_too_large", "The request exceeds the local body limit.")(
                    scope, receive, send,
                )
                return
            if not message.get("more_body"):
                break

        if body and unsafe:
            content_types = [value.split(b";", 1)[0].strip().lower()
                             for key, value in scope["headers"] if key == b"content-type"]
            if content_types != [b"application/json"]:
                await error_response(415, "json_required", "Send an application/json request body.")(
                    scope, receive, send,
                )
                return

        replay_body = True

        async def bounded_receive() -> Message:
            nonlocal replay_body
            if replay_body:
                replay_body = False
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        started_response = finished_response = False

        async def private_response(message: Message) -> None:
            nonlocal started_response, finished_response
            if message["type"] == "http.response.start":
                started_response = True
                headers = message.setdefault("headers", [])
                if not any(name == b"cache-control" for name, _ in headers):
                    headers.append((b"cache-control", b"no-store"))
                headers.append((b"x-content-type-options", b"nosniff"))
            elif message["type"] == "http.response.body" and not message.get("more_body"):
                finished_response = True
            await send(message)

        try:
            await self.app(scope, bounded_receive, private_response)
        except Exception:
            logger.warning("A local HTTP operation failed.")
            if started_response and not finished_response:
                await send({"type": "http.response.body", "body": b"", "more_body": False})
            elif not started_response:
                await error_response(500, "internal_error", "The local application could not complete the request.")(
                    scope, receive, send,
                )
