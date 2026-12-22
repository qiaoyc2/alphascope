"""Typed contracts for the local research application."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, FiniteFloat, StringConstraints

from financial_research_agent.agent.budget import ResearchLimits
from financial_research_agent.agent.quality import QualityStatus
from financial_research_agent.agent.report import ResearchReport
from financial_research_agent.agent.runner import StopReason
from financial_research_agent.models import ResearchModel, ResearchType
from financial_research_agent.providers.market_data import PriceBasis
from financial_research_agent.tools import ToolName


LocalID = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{32}$")]


class ExecutionStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    AWAITING_INPUT = "awaiting_input"
    FAILED = "failed"
    CANCELLATION_REQUESTED = "cancellation_requested"
    CANCELLED = "cancelled"
    INTERRUPTED = "interrupted"


ACTIVE = (ExecutionStatus.QUEUED, ExecutionStatus.RUNNING, ExecutionStatus.CANCELLATION_REQUESTED)


class ReviewState(StrEnum):
    UNREAD = "unread"
    READ = "read"


class SessionFilter(StrEnum):
    ALL = "all"
    SUFFICIENT = "sufficient"
    NEEDS_REVIEW = "needs_review"


class LocalError(Exception):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class Clarification(ResearchModel):
    request: str
    resolved_at: datetime | None
    resolution: Literal["restated", "dismissed"] | None
    resolving_run_id: LocalID | None


class Usage(ResearchModel):
    llm_requests: int
    input_tokens_reported: int
    output_tokens_reported: int
    tool_calls: int
    provider_calls_reported: int
    elapsed_seconds: float
    search_attempts: int
    extraction_attempts: int
    search_credits_reserved: int
    search_credits_reported: float | None
    limits: ResearchLimits | None = None


class RunSummary(ResearchModel):
    id: LocalID
    session_id: LocalID
    question: str
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    status: ExecutionStatus
    evidence_quality: QualityStatus | None
    stop_reason: StopReason | None
    review_state: ReviewState | None
    clarification: Clarification | None
    report_available: bool
    error_code: Literal["research_failed", "storage_failed"] | None
    usage: Usage | None


class ResearchScope(ResearchModel):
    research_type: ResearchType
    company: str | None
    ticker: str | None
    benchmark: str | None
    start_date: date | None
    end_date: date | None
    as_of_date: date | None


class PricePoint(ResearchModel):
    date: date
    close: FiniteFloat = Field(gt=0)


class PriceSeries(ResearchModel):
    result_id: str
    ticker: str
    price_basis: PriceBasis
    points: list[PricePoint]


class HypothesisEvidence(ResearchModel):
    hypothesis_id: str
    supporting_evidence_ids: list[str]
    countervailing_evidence_ids: list[str]


class EvidenceRecord(ResearchModel):
    evidence_id: str
    claim: str
    evidence_type: str
    observation_ids: list[str]
    retrieved_at: datetime | None
    event_at: datetime | None


class RunDetail(RunSummary):
    operation_in_flight: bool = False
    scope: ResearchScope | None = None
    result: ResearchReport | None = None
    price_series: list[PriceSeries] = Field(default_factory=list)
    evidence: list[EvidenceRecord] = Field(default_factory=list)
    hypothesis_evidence: list[HypothesisEvidence] = Field(default_factory=list)


class SessionSummary(ResearchModel):
    id: LocalID
    title: str
    created_at: datetime
    updated_at: datetime
    latest_run_id: LocalID | None
    latest_run_status: ExecutionStatus | None
    sufficient: bool
    unread_results: bool
    awaiting_input: bool
    needs_review: bool


class SessionDetail(SessionSummary):
    runs: list[RunSummary]
    total_runs: int
    limit: int
    offset: int


class SessionPage(ResearchModel):
    sessions: list[SessionSummary]
    total: int
    limit: int
    offset: int


class NeedsReview(ResearchModel):
    total: int
    unread_results: int
    awaiting_input: int
    overlap: int


class Overview(ResearchModel):
    total_sessions: int
    sufficient_sessions: int
    needs_review: NeedsReview


EventType = Literal[
    "run_created", "run_started", "goal_interpreted", "tool_started", "tool_completed",
    "tool_failed", "observation_recorded", "hypothesis_updated", "clarification_required",
    "report_generated", "run_completed", "run_failed", "cancellation_requested",
    "run_cancelled", "run_interrupted",
]


class ActivityMetadata(ResearchModel):
    tool: ToolName | None = None
    step: int | None = Field(default=None, ge=1, le=100)
    hypothesis_count: int | None = Field(default=None, ge=1, le=1000)


class ActivityEvent(ResearchModel):
    id: int = Field(ge=1)
    run_id: LocalID
    timestamp: datetime
    type: EventType
    description: str = Field(max_length=200)
    metadata: ActivityMetadata = Field(default_factory=ActivityMetadata)


@dataclass(frozen=True)
class Outcome:
    status: ExecutionStatus
    stop_reason: StopReason
    evidence_quality: QualityStatus | None = None
    clarification: str | None = None
    report_id: str | None = None
    error_code: Literal["research_failed", "storage_failed"] | None = None
    usage: Usage | None = None


@dataclass(frozen=True)
class EventPage:
    events: list[ActivityEvent]
    first_id: int
    last_id: int
    terminal: bool


class Health(ResearchModel):
    available: Literal[True] = True


class ProviderStatus(ResearchModel):
    name: str
    configured: bool
    credentials_present: bool | None = None
    reachable: bool | None = None
    verified: bool | None = None


class CreditStatus(ResearchModel):
    period_utc: str
    reserved: int | None
    monthly_limit: int
    per_run_limit: int


class SystemStatus(Health):
    runtime: ProviderStatus
    model: str | None
    market_data: ProviderStatus
    sec_edgar: ProviderStatus
    web_search: ProviderStatus
    web_search_enabled: bool
    web_search_free_only_verified: bool
    web_search_ready: bool
    credits: CreditStatus
