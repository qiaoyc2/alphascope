"""Dispatch bounded web operations from the existing research state."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from contextlib import closing
from datetime import date, timezone
from pathlib import Path
from uuid import uuid4

from financial_research_agent.agent.budget import RunBudget
from financial_research_agent.config import WebSearchSettings, load_web_search_settings
from financial_research_agent.models import (
    ExecutionMetadata, ResearchModel, ResearchState, SourceReference, ToolError, ToolResult, utc_now,
)
from financial_research_agent.providers.web_search import (
    ExtractResponse, Extraction, MonthlyReservation, SearchHit, SearchResponse,
    WebErrorCode, WebProviderError, WebSearchProvider, WebSearchRequest,
)
from financial_research_agent.tools import ToolName


WEB_CREDIT_LEDGER = Path(__file__).resolve().parents[3] / "outputs" / "web-research" / "usage.sqlite3"


class SearchCapture(SearchResponse):
    request: WebSearchRequest
    provider: str


class ExtractCapture(ExtractResponse):
    provider: str


def search_capture(result: ToolResult) -> SearchCapture:
    if not result.success or result.tool_name != ToolName.WEB_SEARCH or result.data.get("kind") != "web_search":
        raise ValueError("expected a successful web search capture")
    return SearchCapture.model_validate({key: value for key, value in result.data.items() if key != "kind"})


def extract_capture(result: ToolResult) -> ExtractCapture:
    if not result.success or result.tool_name != ToolName.WEB_EXTRACT or result.data.get("kind") != "web_extract":
        raise ValueError("expected a successful web extraction capture")
    return ExtractCapture.model_validate({key: value for key, value in result.data.items() if key != "kind"})


def registered_source(state: ResearchState, source_id: str) -> SearchHit:
    for result in state.tool_results:
        if result.success and result.tool_name == ToolName.WEB_SEARCH:
            for hit in search_capture(result).hits:
                if hit.source_id == source_id and any(str(reference.url) == hit.url for reference in result.sources):
                    return hit
    raise ValueError("extraction requires a previously registered source ID")


def _date_days(hit: SearchHit, extracted: Extraction | None = None) -> list[date]:
    dates = [hit.publication, hit.updated]
    if extracted:
        dates.extend([extracted.publication, extracted.updated])
    return [
        item.timestamp.astimezone(timezone.utc).date() if item.timestamp else item.day
        for item in dates if item is not None
    ]


def cutoff_safe(hit: SearchHit, cutoff: date | None, extracted: Extraction | None = None) -> bool:
    if cutoff is None:
        return True
    days = _date_days(hit, extracted)
    return (bool(days) and hit.publication is not None
            and (extracted is None or extracted.publication is not None) and max(days) <= cutoff)


def publication_scope(hit: SearchHit, start: date | None, end: date | None) -> str:
    if hit.publication is None:
        return "unknown"
    day = hit.publication.day
    return "outside" if (start and day < start or end and day > end) else "inside" if start or end else "undated_scope"


def source_for_extraction(state: ResearchState, source_id: str) -> SearchHit:
    hit = registered_source(state, source_id)
    if not cutoff_safe(hit, state.goal.as_of_date):
        raise ValueError("source publication or update is outside or uncertain at the as-of cutoff")
    return hit


def _reserve_local_monthly(path: Path, limit: int, credits: int) -> bool:
    """Atomically reserve local credits before making a billable request."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        month = utc_now().strftime("%Y-%m")
        with closing(sqlite3.connect(path, timeout=1)) as database, database:
            database.execute("CREATE TABLE IF NOT EXISTS usage (month TEXT PRIMARY KEY, reserved INTEGER NOT NULL)")
            database.execute("BEGIN IMMEDIATE")
            row = database.execute("SELECT reserved FROM usage WHERE month = ?", (month,)).fetchone()
            if row and row[0] + credits > limit or credits > limit:
                return False
            database.execute(
                "INSERT INTO usage (month, reserved) VALUES (?, ?) "
                "ON CONFLICT(month) DO UPDATE SET reserved = reserved + excluded.reserved", (month, credits),
            )
            return True
    except (OSError, sqlite3.Error):
        return False


class WebResearchTool:
    def __init__(
        self, provider: WebSearchProvider, settings: WebSearchSettings, *,
        reserve_monthly: MonthlyReservation | None = None,
    ):
        self.provider, self.settings = provider, settings
        self.reserve_monthly = reserve_monthly

    @classmethod
    def configured(cls, *, settings: WebSearchSettings | None = None) -> WebResearchTool | None:
        from financial_research_agent.providers.tavily import TavilyProvider

        settings = settings or load_web_search_settings()
        if not settings.ready:
            return None
        return cls(TavilyProvider(settings), settings, reserve_monthly=lambda credits: _reserve_local_monthly(
            WEB_CREDIT_LEDGER, settings.max_monthly_credits, credits,
        ))

    def available(self, tool: ToolName, budget: RunBudget, *, url_count: int = 1) -> bool:
        if tool is ToolName.WEB_SEARCH:
            return budget.web_available(tool, self.provider.search_credit_cost, self.settings)
        cost = self.provider.extraction_credit_cost(url_count)
        return budget.web_available(tool, cost, self.settings, urls=url_count)

    def credits_exhausted(self, budget: RunBudget) -> bool:
        usage = budget.web_usage
        cheapest = min(self.provider.search_credit_cost, self.provider.extraction_credit_cost(1))
        return usage.blocked_reason is WebErrorCode.BUDGET or usage.reserved_credits + cheapest > self.settings.max_credits

    def search(
        self, action_id: str, request: WebSearchRequest, budget: RunBudget,
    ) -> ToolResult:
        def search(timeout: float) -> SearchCapture:
            response = self.provider.search(request, timeout=timeout)
            return SearchCapture(**response.model_dump(), request=request, provider=self.provider.name)

        return self._run(action_id, ToolName.WEB_SEARCH, 0, self.provider.search_credit_cost, budget, search)

    def extract(self, action_id: str, hits: list[SearchHit], budget: RunBudget) -> ToolResult:
        def extract(timeout: float) -> ExtractCapture:
            response = self.provider.extract(hits, timeout=timeout)
            received = {source.source_id: source.url for source in response.sources}
            if len(received) != len(response.sources) or received != {hit.source_id: hit.url for hit in hits}:
                raise WebProviderError(WebErrorCode.MALFORMED)
            return ExtractCapture(**response.model_dump(), provider=self.provider.name)

        return self._run(action_id, ToolName.WEB_EXTRACT, len(hits),
                         self.provider.extraction_credit_cost(len(hits)), budget, extract)

    def _run(
        self, action_id: str, tool: ToolName, urls: int, credits: int, budget: RunBudget,
        request: Callable[[float], SearchCapture | ExtractCapture],
    ) -> ToolResult:
        start = utc_now()
        attempt = capture = error = None
        begin = budget.clock()
        try:
            attempt, remaining = budget.reserve_web_request(tool, urls, credits, self.settings, self.reserve_monthly)
            capture = request(remaining)
        except WebProviderError as exc:
            error = exc.code
        finally:
            if attempt is not None:
                budget.finish_web_request(attempt, budget.clock() - begin, capture.usage if capture else None, error)
        records = capture.hits if isinstance(capture, SearchCapture) else capture.sources if capture else []
        references = [
            SourceReference(url=item.url, title=item.title if isinstance(item, SearchHit) else None)
            for item in records
        ]
        return ToolResult(
            result_id="r-" + uuid4().hex[:12], action_id=action_id, tool_name=tool, success=capture is not None,
            data={"kind": tool.value, **capture.model_dump(mode="json")} if capture else {},
            sources=references,
            error=ToolError(code=error, message="The bounded web request did not complete.") if error else None,
            metadata=ExecutionMetadata(api_call_count=int(attempt is not None), started_at=start, finished_at=utc_now()),
        )


def attempted_source_ids(state: ResearchState) -> set[str]:
    return {
        item for action in state.completed_actions if action.tool_name == ToolName.WEB_EXTRACT
        for item in action.arguments.get("source_ids", []) if isinstance(item, str)
    }


def available_source_ids(state: ResearchState) -> set[str]:
    return {
        hit.source_id for result in state.tool_results if result.success and result.tool_name == ToolName.WEB_SEARCH
        for hit in search_capture(result).hits if cutoff_safe(hit, state.goal.as_of_date)
    } - attempted_source_ids(state)
