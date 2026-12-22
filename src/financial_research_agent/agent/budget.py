"""Per-run limits and bounded calls for synchronous research providers."""

from __future__ import annotations

from collections.abc import Callable
from queue import Empty, Queue
from threading import Lock, Thread
from time import monotonic
from typing import Protocol, TypeVar, runtime_checkable

from pydantic import Field

from financial_research_agent.models import ResearchModel
from financial_research_agent.config import WebSearchSettings
from financial_research_agent.execution import RunControl, provider_control
from financial_research_agent.providers.llm import (
    DecisionT, LLMError, LLMPerformance, LLMProvider, StructuredLLMResult,
)
from financial_research_agent.providers.web_search import MonthlyReservation, ProviderUsage, WebErrorCode, WebProviderError


T = TypeVar("T")


class ResearchLimits(ResearchModel):
    max_steps: int = Field(default=8, ge=1, le=100, strict=True)
    max_tool_calls: int = Field(default=8, ge=0, le=100, strict=True)
    max_consecutive_failures: int = Field(default=2, ge=1, le=100, strict=True)
    max_repeated_proposals: int = Field(default=2, ge=1, le=100, strict=True)
    max_llm_requests: int = Field(default=12, ge=1, le=200, strict=True)
    runtime_seconds: float = Field(default=240, gt=0, le=3600, allow_inf_nan=False, strict=True)


class DeadlineExceeded(Exception):
    """The run's elapsed-time limit was reached."""


class LLMRequestBudgetExceeded(Exception):
    """No further requests may be sent to the language model."""

    detail = "The LLM request limit was reached."


class WebAttempt(ResearchModel):
    tool: str
    urls: int
    reserved_credits: int
    reported_credits: float | None = None
    request_id: str | None = None
    seconds: float | None = None
    error: WebErrorCode | None = None


class WebUsage(ResearchModel):
    attempts: list[WebAttempt] = Field(default_factory=list)
    reserved_credits: int = 0
    reported_credits: float | None = None
    search_attempts: int = 0
    extraction_attempts: int = 0
    extraction_urls: int = 0
    blocked_reason: WebErrorCode | None = None


class RunBudget:
    def __init__(self, limits: ResearchLimits, clock: Callable[[], float] = monotonic, *,
                 control: RunControl | None = None):
        self.limits = limits
        self.clock = clock
        self.started = clock()
        self._llm_requests = 0
        self._lock = Lock()
        self._web = WebUsage()
        self.control = control

    @property
    def elapsed(self) -> float:
        return self.clock() - self.started

    @property
    def llm_requests(self) -> int:
        with self._lock:
            return self._llm_requests

    def remaining_time(self) -> float:
        if self.control is not None:
            self.control.check()
        return self._deadline_remaining()

    def _deadline_remaining(self) -> float:
        remaining = self.limits.runtime_seconds - self.elapsed
        if remaining <= 0:
            raise DeadlineExceeded
        return remaining

    def reserve_llm_request(self) -> float:
        with self._lock:
            remaining = self.remaining_time()
            if self._llm_requests >= self.limits.max_llm_requests:
                raise LLMRequestBudgetExceeded
            self._llm_requests += 1
            return remaining

    @property
    def web_usage(self) -> WebUsage:
        with self._lock:
            return self._web.model_copy(deep=True)

    def web_available(self, tool: str, credits: int, settings: WebSearchSettings, *, urls: int = 0) -> bool:
        with self._lock:
            return self._web_fits(tool, credits, urls, settings)

    def _web_fits(self, tool: str, credits: int, urls: int, settings: WebSearchSettings) -> bool:
        return (
            self._web.blocked_reason is None and self._web.reserved_credits + credits <= settings.max_credits
            and self._web.extraction_urls + urls <= settings.max_extract_urls
            and (tool != "web_search" or self._web.search_attempts < settings.max_search_calls)
        )

    def reserve_web_request(
        self, tool: str, urls: int, credits: int, settings: WebSearchSettings,
        reserve_monthly: MonthlyReservation | None,
    ) -> tuple[WebAttempt, float]:
        with self._lock:
            self.remaining_time()
            if not self._web_fits(tool, credits, urls, settings):
                raise WebProviderError(self._web.blocked_reason or WebErrorCode.BUDGET)
            if reserve_monthly is not None and not reserve_monthly(credits):
                self._web.blocked_reason = WebErrorCode.BUDGET
                raise WebProviderError(WebErrorCode.BUDGET)
            entry = WebAttempt(tool=tool, urls=urls, reserved_credits=credits)
            self._web.attempts.append(entry)
            self._web.reserved_credits += credits
            self._web.search_attempts += int(tool == "web_search")
            self._web.extraction_attempts += int(tool == "web_extract")
            self._web.extraction_urls += urls
            return entry, self.remaining_time()

    def finish_web_request(
        self, entry: WebAttempt, seconds: float, usage: ProviderUsage | None, error: WebErrorCode | None,
    ) -> None:
        with self._lock:
            entry.seconds, entry.error = seconds, error
            if usage is not None:
                entry.reported_credits, entry.request_id = usage.credits, usage.request_id
                if usage.credits is not None:
                    self._web.reported_credits = (self._web.reported_credits or 0) + usage.credits
                    if usage.credits > entry.reserved_credits:
                        self._web.blocked_reason = WebErrorCode.BUDGET
            if error in {WebErrorCode.QUOTA, WebErrorCode.RATE_LIMIT, WebErrorCode.AUTHENTICATION}:
                self._web.blocked_reason = error

    def call(self, operation: Callable[[], T]) -> T:
        """Bound the wait and ignore any late result from a synchronous provider."""
        self.remaining_time()
        replies: Queue[tuple[bool, T | BaseException]] = Queue(maxsize=1)

        def invoke() -> None:
            try:
                self.remaining_time()
                with provider_control(self.control):
                    replies.put((True, operation()))
            except BaseException as exc:
                replies.put((False, exc))

        worker = Thread(target=invoke, daemon=True)
        if self.control is None:
            worker.start()
        else:
            self.control.start(worker)
        try:
            succeeded, value = replies.get(timeout=self._deadline_remaining())
        except Empty:
            raise DeadlineExceeded from None
        # Preserve a tool result that completed during cancellation.
        self._deadline_remaining()
        if not succeeded:
            assert isinstance(value, BaseException)
            raise value
        # The queue carries a T whenever the worker reports success.
        return value  # type: ignore[return-value]


@runtime_checkable
class _AttemptAwareProvider(Protocol):
    def generate_with_budget(
        self, prompt: str, schema: type[DecisionT], *, before_attempt: Callable[[], float],
    ) -> StructuredLLMResult[DecisionT]: ...


class BudgetedLLM:
    def __init__(self, provider: LLMProvider, budget: RunBudget):
        self.provider = provider
        self.budget = budget
        self.performance: list[LLMPerformance] = []

    def generate(self, prompt: str, schema: type[DecisionT]) -> StructuredLLMResult[DecisionT]:
        provider = self.provider

        def request() -> StructuredLLMResult[DecisionT]:
            if isinstance(provider, _AttemptAwareProvider):
                return provider.generate_with_budget(prompt, schema, before_attempt=self.budget.reserve_llm_request)
            self.budget.reserve_llm_request()
            return provider.generate(prompt, schema)

        try:
            result = self.budget.call(request)
        except LLMError as exc:
            self.performance.append(exc.performance)
            raise
        self.performance.append(result.performance)
        return result
