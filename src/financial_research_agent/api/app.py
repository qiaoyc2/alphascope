"""Compose the local API and translate application operations to HTTP."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from time import monotonic
from typing import Annotated, Literal, Protocol

from fastapi import Depends, FastAPI, Header, Path as RoutePath, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse
from pydantic import StringConstraints
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException

from financial_research_agent.agent.report import ResearchReport
from financial_research_agent.agent.runner import ResearchObserver, ResearchRun
from financial_research_agent.api.security import LoopbackBoundary, error_response
from financial_research_agent.execution import RunControl
from financial_research_agent.local_models import (
    ActivityEvent, Health, LocalError, LocalID, Overview, RunDetail, RunSummary, SessionDetail,
    SessionFilter, SessionPage, SessionSummary, SystemStatus,
)
from financial_research_agent.local_runtime import ConfiguredRuntime
from financial_research_agent.local_service import LocalResearch
from financial_research_agent.models import ResearchModel
from financial_research_agent.storage.artifacts import RunArtifacts
from financial_research_agent.storage.sqlite import SessionRepository


DEFAULT_DATA = Path("outputs/local-api")
FRONTEND_ORIGINS = ("http://127.0.0.1:3000", "http://localhost:3000", "http://[::1]:3000")
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Identifier = Annotated[LocalID, RoutePath()]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=1_000_000)]
_CURSOR_MAX = 2_147_483_647
_ERRORS = {
    "session_not_found": (404, "No conversation has that ID."),
    "run_not_found": (404, "No research run has that ID."),
    "active_run": (409, "Another research run is still active."),
    "run_already_terminal": (409, "The research run has already stopped."),
    "no_reviewable_result": (409, "This run has no result to mark as read."),
    "clarification_not_open": (409, "There is no unresolved clarification with that ID in this conversation."),
    "report_not_ready": (409, "The research run is still active."),
    "report_unavailable": (404, "The requested report is unavailable."),
    "invalid_cursor": (409, "The cursor is outside the retained event stream."),
    "sensitive_input": (422, "The submitted text contains a configured credential."),
    "shutting_down": (503, "AlphaScope is shutting down."),
}


class Runtime(Protocol):
    secrets: tuple[str, ...]

    def run(self, question: str, control: RunControl, observe: ResearchObserver) -> ResearchRun: ...
    def status(self) -> SystemStatus: ...


class CreateSession(ResearchModel):
    title: Title = "New research"


class RenameSession(ResearchModel):
    title: Title


class SubmitRun(ResearchModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    resolves_run_id: LocalID | None = None


class ErrorDetail(ResearchModel):
    code: str
    message: str


class ErrorResponse(ResearchModel):
    error: ErrorDetail


class EventStream(StreamingResponse):
    media_type = "text/event-stream"


def _service(request: Request) -> LocalResearch:
    return request.app.state.research


Service = Annotated[LocalResearch, Depends(_service)]


def create_app(
    data_dir: Path = DEFAULT_DATA, runtime: Runtime | None = None, *,
    heartbeat_seconds: float = 15, poll_seconds: float = 0.25,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        try:
            config = runtime if runtime is not None else ConfiguredRuntime()
        except ValueError:
            raise RuntimeError("Invalid AlphaScope provider configuration.") from None
        repository = SessionRepository(data_dir / "sessions.sqlite3")
        with repository.owner():
            repository.initialize()
            service = LocalResearch(repository, RunArtifacts(data_dir / "artifacts"), config.run,
                                    secrets=config.secrets)
            app.state.research, app.state.status = service, config.status
            try:
                service.recover()
                yield
            finally:
                await run_in_threadpool(service.close)

    app = FastAPI(
        title="AlphaScope Local API", version="1.0.0", lifespan=lifespan,
        docs_url=None, redoc_url=None,
        responses={code: {"model": ErrorResponse} for code in (400, 403, 404, 409, 413, 415, 422, 500, 503)},
    )
    app.add_middleware(
        CORSMiddleware, allow_origins=FRONTEND_ORIGINS, allow_methods=("GET", "POST", "PATCH"),
        allow_headers=("Content-Type", "Last-Event-ID"), expose_headers=("Content-Disposition",),
        allow_credentials=False,
    )
    app.add_middleware(LoopbackBoundary, origins=FRONTEND_ORIGINS)

    @app.exception_handler(LocalError)
    async def operation_error(_request: Request, exc: LocalError) -> JSONResponse:
        status, message = _ERRORS.get(exc.code, (500, "The local application could not complete the request."))
        return error_response(status, exc.code if exc.code in _ERRORS else "internal_error", message)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_request: Request, _exc: RequestValidationError) -> JSONResponse:
        return error_response(422, "invalid_request", "The request does not match the API contract.")

    @app.exception_handler(HTTPException)
    async def http_error(_request: Request, exc: HTTPException) -> JSONResponse:
        response = error_response(exc.status_code, "http_error", "The HTTP request could not be handled.")
        if exc.headers:
            response.headers.update(exc.headers)
        return response

    @app.get("/api/health")
    def health() -> Health:
        return Health()

    @app.get("/api/system/status")
    def system_status(request: Request) -> SystemStatus:
        return request.app.state.status()

    @app.get("/api/overview")
    def overview(service: Service) -> Overview:
        return service.overview()

    @app.get("/api/sessions")
    def sessions(service: Service, filter: SessionFilter = SessionFilter.ALL,
                 limit: Limit = 25, offset: Offset = 0) -> SessionPage:
        return service.sessions(filter, limit, offset)

    @app.post("/api/sessions", status_code=201)
    def create_session(payload: CreateSession, service: Service) -> SessionSummary:
        return service.create_session(payload.title)

    @app.get("/api/sessions/{session_id}")
    def session(session_id: Identifier, service: Service, limit: Limit = 25, offset: Offset = 0) -> SessionDetail:
        return service.session(session_id, limit, offset)

    @app.patch("/api/sessions/{session_id}")
    def rename(session_id: Identifier, payload: RenameSession, service: Service) -> SessionSummary:
        return service.rename(session_id, payload.title)

    @app.post("/api/sessions/{session_id}/runs", status_code=202)
    def submit(session_id: Identifier, payload: SubmitRun, service: Service) -> RunSummary:
        return service.submit(session_id, payload.question, payload.resolves_run_id)

    @app.get("/api/runs/{run_id}")
    def run_detail(run_id: Identifier, service: Service) -> RunDetail:
        return service.detail(run_id)

    @app.post("/api/runs/{run_id}/cancel", status_code=202)
    def cancel(run_id: Identifier, service: Service) -> RunSummary:
        return service.cancel(run_id)

    @app.post("/api/runs/{run_id}/read")
    def mark_read(run_id: Identifier, service: Service) -> RunSummary:
        return service.mark_read(run_id)

    @app.post("/api/runs/{run_id}/clarification/dismiss")
    def dismiss(run_id: Identifier, service: Service) -> RunSummary:
        return service.dismiss_clarification(run_id)

    @app.get(
        "/api/runs/{run_id}/report", response_model=ResearchReport,
        responses={200: {"content": {"text/markdown": {"schema": {"type": "string"}}}}},
    )
    def export(run_id: Identifier, service: Service, format: Literal["md", "json"] = "md"):
        report = service.report(run_id, format)
        if isinstance(report, str):
            return PlainTextResponse(
                report, media_type="text/markdown",
                headers={"Content-Disposition": f'attachment; filename="alphascope-{run_id}.md"'},
            )
        return report

    @app.get(
        "/api/runs/{run_id}/events", response_class=EventStream,
        responses={200: {"content": {"text/event-stream": {
            "schema": {"type": "string"},
            "x-event-data-schema": ActivityEvent.model_json_schema(),
        }}}},
    )
    def events(
        run_id: Identifier, service: Service,
        after: Annotated[int, Query(ge=0, le=_CURSOR_MAX)] = 0,
        last_event_id: Annotated[int | None, Header(ge=0, le=_CURSOR_MAX)] = None,
    ) -> EventStream:
        cursor = after if last_event_id is None else last_event_id
        initial = service.events(run_id, cursor)
        # Zero requests a fresh replay from the oldest retained event.
        if (cursor and cursor < initial.first_id - 1) or cursor > initial.last_id:
            raise LocalError("invalid_cursor")

        async def stream() -> AsyncIterator[str]:
            position = cursor or max(0, initial.first_id - 1)
            page = initial
            heartbeat_at = monotonic() + heartbeat_seconds
            while True:
                if position < page.first_id - 1:
                    yield 'event: replay_reset\ndata: {"code":"invalid_cursor"}\n\n'
                    return
                for event in page.events:
                    position = event.id
                    heartbeat_at = monotonic() + heartbeat_seconds
                    yield f"id: {event.id}\nevent: {event.type}\ndata: {event.model_dump_json()}\n\n"
                if page.terminal and position >= page.last_id:
                    return
                if position >= page.last_id:
                    if monotonic() >= heartbeat_at:
                        yield ": heartbeat\n\n"
                        heartbeat_at = monotonic() + heartbeat_seconds
                    await asyncio.sleep(poll_seconds)
                page = await run_in_threadpool(service.events, run_id, position)

        return EventStream(stream(), headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})

    return app
