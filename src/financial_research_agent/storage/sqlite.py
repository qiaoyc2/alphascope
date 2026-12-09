"""Transactional persistence for local sessions, runs, and their event logs."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from uuid import uuid4

from financial_research_agent.local_models import (
    ACTIVE, ActivityEvent, ActivityMetadata, Clarification, EventPage, EventType, ExecutionStatus,
    LocalError, NeedsReview, Outcome, Overview, ReviewState, RunSummary, SessionDetail, SessionFilter,
    SessionPage, SessionSummary, Usage,
)
from financial_research_agent.models import utc_now


SCHEMA_VERSION = 1
EVENT_LIMIT = 1024
EVENT_BATCH = 64
_ACTIVE_VALUES = ", ".join(f"'{status.value}'" for status in ACTIVE)
_SCHEMA = f"""
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE runs (
    ordinal INTEGER PRIMARY KEY,
    id TEXT NOT NULL UNIQUE,
    session_id TEXT NOT NULL REFERENCES sessions(id),
    question TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN (
        {_ACTIVE_VALUES}, 'completed', 'awaiting_input', 'failed', 'cancelled', 'interrupted'
    )),
    created_at TEXT NOT NULL,
    started_at TEXT,
    completed_at TEXT,
    evidence_quality TEXT,
    stop_reason TEXT,
    review_state TEXT CHECK (review_state IN ('unread', 'read')),
    clarification TEXT,
    resolved_at TEXT,
    resolution TEXT CHECK (resolution IN ('dismissed', 'restated')),
    resolving_run_id TEXT REFERENCES runs(id),
    report_id TEXT,
    error_code TEXT,
    usage TEXT
);
CREATE UNIQUE INDEX one_active_run ON runs ((1)) WHERE status IN ({_ACTIVE_VALUES});
CREATE INDEX session_runs ON runs (session_id, ordinal DESC);
CREATE INDEX session_updates ON sessions (updated_at DESC, id DESC);
CREATE TABLE events (
    run_id TEXT NOT NULL REFERENCES runs(id),
    id INTEGER NOT NULL,
    timestamp TEXT NOT NULL,
    type TEXT NOT NULL,
    description TEXT NOT NULL,
    metadata TEXT NOT NULL CHECK (length(metadata) <= 512),
    PRIMARY KEY (run_id, id)
) WITHOUT ROWID;
CREATE VIEW session_overview AS
SELECT s.*, current.id AS latest_run_id, current.status AS latest_run_status,
    COALESCE((
        SELECT evidence_quality = 'sufficient' FROM runs
        WHERE session_id = s.id AND status = 'completed' ORDER BY ordinal DESC LIMIT 1
    ), 0) AS sufficient,
    EXISTS(
        SELECT 1 FROM runs WHERE session_id = s.id AND status = 'completed' AND review_state = 'unread'
    ) AS unread_results,
    EXISTS(
        SELECT 1 FROM runs WHERE session_id = s.id AND status = 'awaiting_input' AND resolved_at IS NULL
    ) AS awaiting_input
FROM sessions s LEFT JOIN runs current ON current.ordinal = (
    SELECT ordinal FROM runs WHERE session_id = s.id ORDER BY ordinal DESC LIMIT 1
);
"""
_DESCRIPTIONS: dict[EventType, str] = {
    "run_created": "Research question accepted.",
    "run_started": "Research started.",
    "goal_interpreted": "The research engine interpreted the question.",
    "tool_started": "The research engine dispatched a tool.",
    "tool_completed": "The tool returned a successful result.",
    "tool_failed": "The tool did not return a usable result.",
    "observation_recorded": "The research engine recorded an observation.",
    "hypothesis_updated": "The research engine updated its hypotheses.",
    "clarification_required": "The research engine requested clarification.",
    "report_generated": "Markdown and JSON reports are available.",
    "run_completed": "Research finished.",
    "run_failed": "Research stopped with an error.",
    "cancellation_requested": "Cancellation requested. In-flight work may still be active.",
    "run_cancelled": "Research was cancelled.",
    "run_interrupted": "Research was interrupted.",
}
_TERMINAL_EVENTS: dict[ExecutionStatus, EventType] = {
    ExecutionStatus.COMPLETED: "run_completed",
    ExecutionStatus.AWAITING_INPUT: "clarification_required",
    ExecutionStatus.FAILED: "run_failed",
    ExecutionStatus.CANCELLED: "run_cancelled",
    ExecutionStatus.INTERRUPTED: "run_interrupted",
}


class SessionRepository:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def owner(self) -> Iterator[None]:
        """Reject duplicate server instances before they can recover active work."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock_path = self.path.with_suffix(".owner.sqlite3")
        with closing(sqlite3.connect(lock_path, timeout=0, isolation_level=None)) as db:
            try:
                db.execute("BEGIN IMMEDIATE")
            except sqlite3.OperationalError:
                raise RuntimeError("Unable to reserve the local AlphaScope database.") from None
            yield

    @contextmanager
    def _connect(self, *, write: bool = False) -> Iterator[sqlite3.Connection]:
        with closing(sqlite3.connect(self.path, timeout=5, isolation_level=None)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db

    def initialize(self) -> None:
        with self._connect(write=True) as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                for statement in _SCHEMA.split(";"):
                    if statement.strip():
                        db.execute(statement)
                db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            elif version != SCHEMA_VERSION:
                raise RuntimeError("Unsupported AlphaScope database schema version.")

    @staticmethod
    def _session(row: sqlite3.Row) -> SessionSummary:
        return SessionSummary(**dict(row), needs_review=bool(row["awaiting_input"] or row["unread_results"]))

    @staticmethod
    def _run(row: sqlite3.Row) -> RunSummary:
        fields = dict(row)
        report_id = fields.pop("report_id")
        request = fields.pop("clarification")
        resolved_at = fields.pop("resolved_at")
        resolution = fields.pop("resolution")
        resolving_run_id = fields.pop("resolving_run_id")
        fields.pop("ordinal")
        usage = fields.pop("usage")
        return RunSummary(
            **fields, report_available=report_id is not None, usage=Usage.model_validate_json(usage) if usage else None,
            clarification=Clarification(request=request, resolved_at=resolved_at, resolution=resolution,
                                        resolving_run_id=resolving_run_id) if request else None,
        )

    @staticmethod
    def _required(db: sqlite3.Connection, table: str, identifier: str) -> sqlite3.Row:
        row = db.execute(f"SELECT * FROM {table} WHERE id = ?", (identifier,)).fetchone()
        if row is None:
            raise LocalError("session_not_found" if table == "session_overview" else "run_not_found")
        return row

    def create_session(self, title: str) -> SessionSummary:
        identifier = uuid4().hex
        now = utc_now().isoformat()
        with self._connect(write=True) as db:
            db.execute("INSERT INTO sessions VALUES (?, ?, ?, ?)", (identifier, title, now, now))
            return self._session(self._required(db, "session_overview", identifier))

    def session(self, identifier: str, limit: int, offset: int) -> SessionDetail:
        with self._connect() as db:
            summary = self._session(self._required(db, "session_overview", identifier))
            runs = db.execute(
                "SELECT * FROM runs WHERE session_id = ? ORDER BY ordinal LIMIT ? OFFSET ?",
                (identifier, limit, offset),
            )
            count = db.execute("SELECT COUNT(*) FROM runs WHERE session_id = ?", (identifier,)).fetchone()[0]
            return SessionDetail(**summary.model_dump(), runs=[self._run(row) for row in runs],
                                 total_runs=count, limit=limit, offset=offset)

    def rename(self, identifier: str, title: str) -> SessionSummary:
        with self._connect(write=True) as db:
            db.execute("UPDATE sessions SET title = ?, updated_at = ? WHERE id = ?",
                       (title, utc_now().isoformat(), identifier))
            return self._session(self._required(db, "session_overview", identifier))

    def sessions(self, selected: SessionFilter, limit: int, offset: int) -> SessionPage:
        predicate = {
            SessionFilter.ALL: "1",
            SessionFilter.SUFFICIENT: "sufficient",
            SessionFilter.NEEDS_REVIEW: "unread_results OR awaiting_input",
        }[selected]
        with self._connect() as db:
            count = db.execute(f"SELECT COUNT(*) FROM session_overview WHERE {predicate}").fetchone()[0]
            rows = db.execute(
                f"SELECT * FROM session_overview WHERE {predicate} ORDER BY updated_at DESC, id DESC LIMIT ? OFFSET ?",
                (limit, offset),
            )
            return SessionPage(sessions=[self._session(row) for row in rows], total=count, limit=limit, offset=offset)

    def overview(self) -> Overview:
        with self._connect() as db:
            values = db.execute("""
                SELECT COUNT(*), COUNT(CASE WHEN sufficient THEN 1 END),
                COUNT(CASE WHEN unread_results OR awaiting_input THEN 1 END),
                COUNT(CASE WHEN unread_results THEN 1 END), COUNT(CASE WHEN awaiting_input THEN 1 END),
                COUNT(CASE WHEN unread_results AND awaiting_input THEN 1 END) FROM session_overview
            """).fetchone()
        total, sufficient, review, unread, awaiting, overlap = values
        return Overview(total_sessions=total, sufficient_sessions=sufficient, needs_review=NeedsReview(
            total=review, unread_results=unread, awaiting_input=awaiting, overlap=overlap,
        ))

    def reserve(self, session_id: str, question: str, resolves: str | None) -> RunSummary:
        run_id = uuid4().hex
        now = utc_now().isoformat()
        with self._connect(write=True) as db:
            self._required(db, "session_overview", session_id)
            if db.execute(f"SELECT 1 FROM runs WHERE status IN ({_ACTIVE_VALUES})").fetchone():
                raise LocalError("active_run")
            db.execute(
                "INSERT INTO runs (id, session_id, question, status, created_at) VALUES (?, ?, ?, 'queued', ?)",
                (run_id, session_id, question, now),
            )
            if resolves is not None:
                self._resolve(db, resolves, session_id, now, replacement=run_id)
            self._touch(db, session_id, now)
            self._event(db, run_id, "run_created")
            return self._run(self._required(db, "runs", run_id))

    def mark_started(self, run_id: str) -> bool:
        with self._connect(write=True) as db:
            now = utc_now().isoformat()
            row = db.execute(
                "UPDATE runs SET status = 'running', started_at = ? WHERE id = ? AND status = 'queued' RETURNING session_id",
                (now, run_id),
            ).fetchone()
            if row is None:
                return False
            self._touch(db, row["session_id"], now)
            self._event(db, run_id, "run_started")
            return True

    def unfinished(self) -> list[RunSummary]:
        with self._connect() as db:
            return [self._run(row) for row in db.execute(f"SELECT * FROM runs WHERE status IN ({_ACTIVE_VALUES})")]

    def run(self, run_id: str) -> tuple[RunSummary, str | None]:
        with self._connect() as db:
            row = self._required(db, "runs", run_id)
            return self._run(row), row["report_id"]

    def request_cancel(self, run_id: str) -> RunSummary:
        with self._connect(write=True) as db:
            row = self._required(db, "runs", run_id)
            status = ExecutionStatus(row["status"])
            if status not in ACTIVE:
                raise LocalError("run_already_terminal")
            if status != ExecutionStatus.CANCELLATION_REQUESTED:
                now = utc_now().isoformat()
                db.execute("UPDATE runs SET status = 'cancellation_requested' WHERE id = ?", (run_id,))
                self._touch(db, row["session_id"], now)
                self._event(db, run_id, "cancellation_requested")
            return self._run(self._required(db, "runs", run_id))

    def finish(self, run_id: str, outcome: Outcome) -> None:
        with self._connect(write=True) as db:
            row = self._required(db, "runs", run_id)
            status = ExecutionStatus(row["status"])
            if not (
                (status == ExecutionStatus.RUNNING and outcome.status in _TERMINAL_EVENTS)
                or (status == ExecutionStatus.CANCELLATION_REQUESTED
                    and outcome.status in {ExecutionStatus.CANCELLED, ExecutionStatus.INTERRUPTED})
                or (status == ExecutionStatus.QUEUED
                    and outcome.status in {ExecutionStatus.FAILED, ExecutionStatus.INTERRUPTED})
            ):
                raise LocalError("invalid_transition")
            now = utc_now().isoformat()
            review = ReviewState.UNREAD if outcome.status == ExecutionStatus.COMPLETED or outcome.report_id else None
            db.execute("""
                UPDATE runs SET status = ?, completed_at = ?, stop_reason = ?, evidence_quality = ?,
                    review_state = ?, clarification = ?, report_id = ?, error_code = ?, usage = ? WHERE id = ?
            """, (outcome.status, now, outcome.stop_reason, outcome.evidence_quality, review,
                  outcome.clarification, outcome.report_id, outcome.error_code,
                  outcome.usage.model_dump_json() if outcome.usage is not None else None, run_id))
            self._touch(db, row["session_id"], now)
            if outcome.report_id is not None:
                self._event(db, run_id, "report_generated")
            self._event(db, run_id, _TERMINAL_EVENTS[outcome.status])

    def mark_read(self, run_id: str) -> RunSummary:
        with self._connect(write=True) as db:
            row = self._required(db, "runs", run_id)
            if row["review_state"] is None:
                raise LocalError("no_reviewable_result")
            if row["review_state"] == ReviewState.UNREAD:
                db.execute("UPDATE runs SET review_state = 'read' WHERE id = ?", (run_id,))
                self._touch(db, row["session_id"], utc_now().isoformat())
            return self._run(self._required(db, "runs", run_id))

    def dismiss_clarification(self, run_id: str) -> RunSummary:
        with self._connect(write=True) as db:
            row = self._required(db, "runs", run_id)
            if row["status"] == ExecutionStatus.AWAITING_INPUT and row["resolution"] == "dismissed":
                return self._run(row)
            now = utc_now().isoformat()
            self._resolve(db, run_id, row["session_id"], now)
            self._touch(db, row["session_id"], now)
            return self._run(self._required(db, "runs", run_id))

    @staticmethod
    def _resolve(db: sqlite3.Connection, run_id: str, session_id: str, now: str, *,
                 replacement: str | None = None) -> None:
        row = db.execute("""
            UPDATE runs SET resolved_at = ?, resolution = ?, resolving_run_id = ?
            WHERE id = ? AND session_id = ? AND status = 'awaiting_input' AND resolved_at IS NULL
        """, (now, "restated" if replacement else "dismissed", replacement, run_id, session_id))
        if row.rowcount != 1:
            raise LocalError("clarification_not_open")

    @staticmethod
    def _touch(db: sqlite3.Connection, session_id: str, now: str) -> None:
        db.execute("UPDATE sessions SET updated_at = ? WHERE id = ?", (now, session_id))

    @staticmethod
    def _event(db: sqlite3.Connection, run_id: str, kind: EventType, metadata: ActivityMetadata | None = None) -> None:
        event_id = db.execute(
            "SELECT COALESCE(MAX(id), 0) + 1 FROM events WHERE run_id = ?", (run_id,),
        ).fetchone()[0]
        db.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?)", (
            run_id, event_id, utc_now().isoformat(), kind, _DESCRIPTIONS[kind],
            (metadata or ActivityMetadata()).model_dump_json(exclude_none=True),
        ))
        if event_id > EVENT_LIMIT:
            db.execute("DELETE FROM events WHERE run_id = ? AND id <= ?", (run_id, event_id - EVENT_LIMIT))

    def publish(self, run_id: str, kind: EventType, metadata: ActivityMetadata) -> None:
        with self._connect(write=True) as db:
            row = self._required(db, "runs", run_id)
            if row["status"] in (ExecutionStatus.RUNNING, ExecutionStatus.CANCELLATION_REQUESTED):
                self._event(db, run_id, kind, metadata)

    def events(self, run_id: str, after: int) -> EventPage:
        with self._connect() as db:
            row = self._required(db, "runs", run_id)
            first_id, last_id = db.execute(
                "SELECT COALESCE(MIN(id), 0), COALESCE(MAX(id), 0) FROM events WHERE run_id = ?", (run_id,),
            ).fetchone()
            rows = db.execute("""
                SELECT id, run_id, timestamp, type, description, metadata
                FROM events WHERE run_id = ? AND id > ? ORDER BY id LIMIT ?
            """, (run_id, after, EVENT_BATCH))
            events = [
                ActivityEvent(id=item["id"], run_id=item["run_id"], timestamp=item["timestamp"],
                              type=item["type"], description=item["description"],
                              metadata=ActivityMetadata.model_validate_json(item["metadata"]))
                for item in rows
            ]
            return EventPage(events, first_id, last_id, row["status"] not in ACTIVE)
