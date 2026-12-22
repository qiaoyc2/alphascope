"""Coordinate the local session lifecycle and reuse the synchronous research engine."""

from __future__ import annotations

import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from typing import Protocol

from financial_research_agent.agent.quality import evaluate_quality
from financial_research_agent.agent.report import ResearchReport
from financial_research_agent.agent.report_metrics import MarketMetric
from financial_research_agent.agent.report_narrative import generate_research_report
from financial_research_agent.agent.runner import (
    ResearchActivity, ResearchObserver, ResearchRun, RunStatistics, StopReason,
)
from financial_research_agent.agent.state import finish_research
from financial_research_agent.execution import RunControl
from financial_research_agent.local_models import (
    ACTIVE, ActivityMetadata, EvidenceRecord, EventPage, EventType, ExecutionStatus, HypothesisEvidence,
    LocalError, Outcome, Overview, PricePoint, PriceSeries, ResearchScope, RunDetail, RunSummary,
    SessionDetail, SessionFilter, SessionPage, SessionSummary, Usage,
)
from financial_research_agent.models import ResearchState, ResearchStatus
from financial_research_agent.providers.market_data import PriceHistory


logger = logging.getLogger(__name__)
Engine = Callable[[str, RunControl, ResearchObserver], ResearchRun]


class Repository(Protocol):
    def create_session(self, title: str) -> SessionSummary: ...
    def session(self, identifier: str, limit: int, offset: int) -> SessionDetail: ...
    def rename(self, identifier: str, title: str) -> SessionSummary: ...
    def sessions(self, selected: SessionFilter, limit: int, offset: int) -> SessionPage: ...
    def overview(self) -> Overview: ...
    def reserve(self, session_id: str, question: str, resolves: str | None) -> RunSummary: ...
    def mark_started(self, run_id: str) -> bool: ...
    def unfinished(self) -> list[RunSummary]: ...
    def run(self, run_id: str) -> tuple[RunSummary, str | None]: ...
    def request_cancel(self, run_id: str) -> RunSummary: ...
    def finish(self, run_id: str, outcome: Outcome) -> None: ...
    def mark_read(self, run_id: str) -> RunSummary: ...
    def dismiss_clarification(self, run_id: str) -> RunSummary: ...
    def publish(self, run_id: str, kind: EventType, metadata: ActivityMetadata) -> None: ...
    def events(self, run_id: str, after: int) -> EventPage: ...


class Artifacts(Protocol):
    def write_state(self, run_id: str, state: ResearchState | ResearchRun) -> None: ...
    def state(self, run_id: str) -> ResearchRun | ResearchState | None: ...
    def write_report(self, run_id: str, report: ResearchReport) -> str: ...
    def read_report(self, run_id: str, report_id: str, fmt: str) -> str: ...


_STATUS = {
    StopReason.NEEDS_CLARIFICATION: ExecutionStatus.AWAITING_INPUT,
    StopReason.CANCELLED: ExecutionStatus.CANCELLED,
    StopReason.INTERRUPTED: ExecutionStatus.INTERRUPTED,
    StopReason.EXECUTION_ERROR: ExecutionStatus.FAILED,
    StopReason.LLM_FAILURE: ExecutionStatus.FAILED,
    StopReason.TOOL_FAILURE: ExecutionStatus.FAILED,
}


def _usage(stats: RunStatistics) -> Usage:
    web = stats.web_usage
    return Usage(
        llm_requests=stats.llm_requests, input_tokens_reported=stats.input_tokens_reported,
        output_tokens_reported=stats.output_tokens_reported, tool_calls=stats.tool_calls,
        provider_calls_reported=stats.provider_calls_reported, elapsed_seconds=stats.elapsed_seconds,
        search_attempts=web.search_attempts, extraction_attempts=web.extraction_attempts,
        search_credits_reserved=web.reserved_credits, search_credits_reported=web.reported_credits,
        limits=stats.limits,
    )


def _recovered_result(
    snapshot: ResearchRun | ResearchState | None, stop: StopReason, detail: str,
) -> ResearchRun | None:
    if snapshot is None:
        return None
    state = snapshot.state if isinstance(snapshot, ResearchRun) else snapshot
    state = finish_research(
        state, ResearchStatus.FAILED if stop == StopReason.EXECUTION_ERROR else ResearchStatus.STOPPED, stop.value,
    )
    quality = evaluate_quality(state)
    if isinstance(snapshot, ResearchRun):
        return ResearchRun(
            state=state, stop_reason=stop, stop_detail=detail, statistics=snapshot.statistics,
            steps=snapshot.steps, issues=snapshot.issues, quality=quality,
        )
    # A checkpoint contains valid observations, while final model usage was never committed.
    return ResearchRun(
        state=state, stop_reason=stop, stop_detail=detail, quality=quality, steps=[], issues=[],
        statistics=RunStatistics(
            planning_steps=0, tool_calls=state.tool_call_count, provider_calls_reported=state.api_call_count,
            llm_requests=0, elapsed_seconds=0, input_tokens_reported=0, output_tokens_reported=0,
            llm_performance=[],
        ),
    )


def _price_series(state: ResearchState, report: ResearchReport) -> list[PriceSeries]:
    metrics = {metric.result_id: metric for metric in report.metrics if isinstance(metric, MarketMetric)}
    series = []
    for result in state.tool_results:
        if result.result_id not in metrics or result.data.get("kind") != "price_history":
            continue
        history = PriceHistory.model_validate({key: value for key, value in result.data.items() if key != "kind"})
        basis = metrics[result.result_id].price_basis
        series.append(PriceSeries(result_id=result.result_id, ticker=history.ticker, price_basis=basis,
                                  points=[PricePoint(date=day, close=close)
                                          for day, close in history.closes(basis).items()]))
    return series


def _evidence_views(run: ResearchRun) -> tuple[list[EvidenceRecord], list[HypothesisEvidence]]:
    valid = {entry.evidence_id for entry in run.quality.evidence_checks if entry.valid} if run.quality else set()
    evidence = [
        EvidenceRecord(evidence_id=entry.evidence_id, claim=entry.claim, evidence_type=entry.evidence_type,
                       observation_ids=entry.observation_ids, retrieved_at=entry.retrieved_at, event_at=entry.event_at)
        for entry in run.state.evidence if entry.evidence_id in valid
    ]
    links = [
        HypothesisEvidence(hypothesis_id=item.hypothesis_id,
                           supporting_evidence_ids=[key for key in item.supporting_evidence_ids if key in valid],
                           countervailing_evidence_ids=[key for key in item.contradicting_evidence_ids if key in valid])
        for item in run.state.hypotheses
    ]
    return evidence, links


class LocalResearch:
    def __init__(self, repository: Repository, artifacts: Artifacts, engine: Engine, *,
                 secrets: tuple[str, ...] = ()):
        self._repo, self._artifacts, self._engine = repository, artifacts, engine
        self._secrets = tuple(secret for secret in secrets if secret)
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="alphascope")
        self._lock = Lock()
        self._active: tuple[str, RunControl] | None = None
        self._stopping = False

    def _validate_text(self, value: str) -> None:
        if any(secret in value for secret in self._secrets):
            raise LocalError("sensitive_input")

    def create_session(self, title: str) -> SessionSummary:
        self._validate_text(title)
        return self._repo.create_session(title)

    def session(self, session_id: str, limit: int, offset: int) -> SessionDetail:
        return self._repo.session(session_id, limit, offset)

    def rename(self, session_id: str, title: str) -> SessionSummary:
        self._validate_text(title)
        return self._repo.rename(session_id, title)

    def sessions(self, selected: SessionFilter, limit: int, offset: int) -> SessionPage:
        return self._repo.sessions(selected, limit, offset)

    def overview(self) -> Overview:
        return self._repo.overview()

    def mark_read(self, run_id: str) -> RunSummary:
        return self._repo.mark_read(run_id)

    def dismiss_clarification(self, run_id: str) -> RunSummary:
        return self._repo.dismiss_clarification(run_id)

    def events(self, run_id: str, after: int) -> EventPage:
        return self._repo.events(run_id, after)

    def submit(self, session_id: str, question: str, resolves: str | None) -> RunSummary:
        self._validate_text(question)
        with self._lock:
            if self._stopping:
                raise LocalError("shutting_down")
            run = self._repo.reserve(session_id, question, resolves)
            control = RunControl()
            self._active = (run.id, control)
            self._pool.submit(self._execute, run, control)
            return run

    def cancel(self, run_id: str) -> RunSummary:
        with self._lock:
            run = self._repo.request_cancel(run_id)
            if self._active is not None and self._active[0] == run_id:
                self._active[1].cancelled.set()
            return run

    def recover(self) -> None:
        for run in self._repo.unfinished():
            snapshot = self._snapshot(run.id)
            recovered = _recovered_result(snapshot, StopReason.INTERRUPTED, "The application stopped during research.")
            self._finish(run.id, recovered, StopReason.INTERRUPTED, incomplete_usage=isinstance(snapshot, ResearchState))

    def close(self) -> None:
        with self._lock:
            self._stopping = True
            if self._active is not None:
                identifier, control = self._active
                control.cancelled.set()
                self._repo.request_cancel(identifier)
        self._pool.shutdown(wait=True)

    def _snapshot(self, run_id: str) -> ResearchRun | ResearchState | None:
        try:
            return self._artifacts.state(run_id)
        except (OSError, ValueError):
            logger.warning("A local research snapshot could not be read.")
            return None

    def _execute(self, run: RunSummary, control: RunControl) -> None:
        result = None
        crashed = False

        def observe(activity: ResearchActivity, state: ResearchState | None) -> None:
            if state is not None:
                self._artifacts.write_state(run.id, state)
            self._repo.publish(run.id, activity.kind, ActivityMetadata(
                tool=activity.tool, step=activity.step, hypothesis_count=activity.hypothesis_count,
            ))

        try:
            if self._repo.mark_started(run.id):
                result = self._engine(run.question, control, observe)
        except Exception:
            crashed = not control.cancelled.is_set()
            if crashed:
                logger.warning("The research engine stopped outside its result contract.")
        finally:
            control.drain()

        with self._lock:
            try:
                incomplete_usage = False
                if control.cancelled.is_set():
                    snapshot = result or self._snapshot(run.id)
                    incomplete_usage = isinstance(snapshot, ResearchState)
                    result = _recovered_result(snapshot, StopReason.CANCELLED, "Research was cancelled.")
                    stop = StopReason.CANCELLED
                elif crashed or result is None:
                    snapshot = self._snapshot(run.id)
                    incomplete_usage = isinstance(snapshot, ResearchState)
                    stop = StopReason.EXECUTION_ERROR
                    result = _recovered_result(snapshot, stop, "Research stopped after an internal error.")
                else:
                    stop = result.stop_reason
                self._finish(run.id, result, stop, incomplete_usage=incomplete_usage)
            finally:
                self._active = None

    def _finish(
        self, run_id: str, result: ResearchRun | None, stop: StopReason, *, incomplete_usage: bool,
    ) -> None:
        status = _STATUS.get(stop, ExecutionStatus.COMPLETED)
        report_id = None
        clarification = None
        error = "research_failed" if status == ExecutionStatus.FAILED else None
        if result is not None:
            if status == ExecutionStatus.AWAITING_INPUT:
                clarification = result.stop_detail.strip()[:1000] or "Please clarify your research question."
                try:
                    self._validate_text(clarification)
                except LocalError:
                    clarification = "Please clarify your research question."
            try:
                self._artifacts.write_state(run_id, result)
                if result.state.observations or status in {ExecutionStatus.COMPLETED, ExecutionStatus.AWAITING_INPUT}:
                    report = generate_research_report(result)
                    self._validate_text(report.model_dump_json())
                    report_id = self._artifacts.write_report(run_id, report)
            except Exception:
                error = "storage_failed"
                logger.warning("Research artifacts could not be published.")
        self._repo.finish(run_id, Outcome(
            status=status, stop_reason=stop, clarification=clarification, report_id=report_id, error_code=error,
            evidence_quality=result.quality.status if result is not None and result.quality else None,
            usage=_usage(result.statistics) if result is not None and not incomplete_usage else None,
        ))

    def report(self, run_id: str, fmt: str) -> str | ResearchReport:
        run, report_id = self._repo.run(run_id)
        if run.status in ACTIVE:
            raise LocalError("report_not_ready")
        if report_id is not None:
            try:
                content = self._artifacts.read_report(run_id, report_id, fmt)
                self._validate_text(content)
                if fmt == "md":
                    return content
                report = ResearchReport.model_validate_json(content)
                if report.report_id.hex == report_id and report.question == run.question:
                    return report
            except (OSError, ValueError, LocalError):
                pass
        raise LocalError("report_unavailable")

    def detail(self, run_id: str) -> RunDetail:
        run, report_id = self._repo.run(run_id)
        detail = RunDetail(**run.model_dump())
        if run.status in ACTIVE:
            active = self._active
            if active is not None and active[0] == run_id:
                detail.operation_in_flight = active[1].operation_in_flight
            return detail
        snapshot = self._snapshot(run_id)
        if isinstance(snapshot, ResearchRun) and snapshot.state.goal.query == run.question:
            goal = snapshot.state.goal
            scope = ResearchScope(
                research_type=goal.research_type, company=goal.company, ticker=goal.ticker, benchmark=goal.benchmark,
                start_date=goal.start_date, end_date=goal.end_date, as_of_date=goal.as_of_date,
            )
            evidence, links = _evidence_views(snapshot)
            try:
                self._validate_text(scope.model_dump_json())
                for record in evidence:
                    self._validate_text(record.model_dump_json())
                detail.scope, detail.evidence, detail.hypothesis_evidence = scope, evidence, links
            except LocalError:
                pass
        if report_id is not None:
            try:
                report = self.report(run_id, "json")
                assert isinstance(report, ResearchReport)
                detail.result = report
                if isinstance(snapshot, ResearchRun) and snapshot.state.goal.query == run.question:
                    detail.price_series = _price_series(snapshot.state, report)
            except LocalError:
                detail.report_available = False
        return detail
