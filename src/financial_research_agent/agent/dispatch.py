"""Map vetted research actions to the read-only tool interfaces."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date

from pydantic import JsonValue

from financial_research_agent.agent.budget import RunBudget
from financial_research_agent.models import (
    ActionStatus, ObservationProvenance, ResearchAction, ResearchState, ResearchType, ToolResult,
)
from financial_research_agent.providers.market_data import PriceBasis
from financial_research_agent.providers.web_search import WEB_TOOLS, WebSearchRequest
from financial_research_agent.tools import ToolName
from financial_research_agent.tools.calculator import CalculatorTool
from financial_research_agent.tools.market_data import MarketDataTool
from financial_research_agent.tools.news import NewsTool
from financial_research_agent.tools.planning import action_fingerprint, validate_tool_arguments
from financial_research_agent.tools.sec_filings import SecFilingsTool
from financial_research_agent.tools.web_search import (
    WebResearchTool, attempted_source_ids, available_source_ids, source_for_extraction,
)


class ActionRejected(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class ToolRegistry:
    """Only these tool interfaces may be dispatched. Bind providers in the caller."""

    def __init__(
        self, *, market_data: MarketDataTool | None = None, calculator: CalculatorTool | None = None,
        sec_filings: SecFilingsTool | None = None, news: NewsTool | None = None,
        web: WebResearchTool | None = None,
        provenance: Mapping[ToolName, ObservationProvenance] | None = None,
    ):
        self.market_data = market_data
        self.calculator = calculator
        self.sec_filings = sec_filings
        self.news = news
        self.web = web
        self._enabled = tuple(
            tool for tool, handler in (
                (ToolName.MARKET_DATA, market_data), (ToolName.CALCULATOR, calculator),
                (ToolName.SEC_FILINGS, sec_filings), (ToolName.NEWS, news),
                (ToolName.WEB_SEARCH, web), (ToolName.WEB_EXTRACT, web),
            ) if handler is not None
        )
        self._provenance = dict(provenance or {})

    @property
    def enabled(self) -> tuple[ToolName, ...]:
        return self._enabled

    def available(self, state: ResearchState, budget: RunBudget) -> tuple[ToolName, ...]:
        if self.web is None:
            return self.enabled
        needs_inspection = state.goal.event_reference_date or any(
            action.tool_name in WEB_TOOLS for action in state.completed_actions
        )
        return tuple(tool for tool in self.enabled if tool not in WEB_TOOLS or (
            state.goal.research_type is not ResearchType.PRICE_COMPARISON
            # A search lead cannot settle an event or recovery gap. Leave enough credit
            # and URL capacity to examine at least one result.
            and (tool is not ToolName.WEB_SEARCH or not needs_inspection
                 or budget.web_available(tool, self.web.provider.search_credit_cost
                                         + self.web.provider.extraction_credit_cost(1), self.web.settings, urls=1))
            and self.web.available(tool, budget)
            and (tool is not ToolName.WEB_EXTRACT or available_source_ids(state))
        ))

    def provenance(self, tool: ToolName) -> ObservationProvenance:
        if tool is ToolName.CALCULATOR:
            return ObservationProvenance.DERIVED
        return self._provenance.get(tool, ObservationProvenance.LIVE_PROVIDER)

    def authorize(
        self, tool: ToolName, arguments: dict[str, JsonValue], state: ResearchState, *, budget: RunBudget | None = None,
    ) -> dict[str, JsonValue]:
        if tool not in self.enabled:
            raise ActionRejected("tool_unavailable", "The proposed tool is unavailable in this run.")
        try:
            args = validate_tool_arguments(tool, arguments, state)
            if tool is ToolName.WEB_SEARCH and self.web is not None:
                # A single restricted domain signals a targeted lookup. For open
                # discovery keep the normal five-result breadth, subject to the
                # operator's cap. Search identity deliberately ignores breadth.
                count = args["max_results"]
                if len(args["include_domains"]) != 1:
                    count = max(count, 5)
                args["max_results"] = min(count, self.web.settings.max_results)
            if tool is ToolName.WEB_EXTRACT:
                for source_id in args["source_ids"]:
                    source_for_extraction(state, source_id)
        except (ValueError, TypeError):
            raise ActionRejected("invalid_arguments", "Arguments failed the registered tool contract.") from None
        if tool is ToolName.WEB_EXTRACT and attempted_source_ids(state).intersection(args["source_ids"]):
            raise ActionRejected("duplicate_action", "Extraction was already attempted for a requested source.")
        if tool in WEB_TOOLS and (budget is None or tool not in self.available(state, budget)):
            if budget is not None and self.web is not None and self.web.credits_exhausted(budget):
                raise ActionRejected("web_credit_limit", "The web credit limit was reached.")
            raise ActionRejected("web_unavailable", "The web tool is unavailable for this scope or remaining budget.")
        if tool is ToolName.WEB_EXTRACT and not self.web.available(tool, budget, url_count=len(args["source_ids"])):
            raise ActionRejected("web_batch_limit", "The requested extraction batch exceeds the remaining web budget.")
        current = action_fingerprint(tool, args)
        for prior in state.completed_actions:
            if prior.tool_name != tool:
                continue
            try:
                previous = validate_tool_arguments(tool, prior.arguments, state)
            except (ValueError, TypeError):
                continue
            if action_fingerprint(tool, previous) == current:
                raise ActionRejected("duplicate_action", "Equivalent tool arguments were already attempted.")

        return args

    def execute(self, state: ResearchState, action: ResearchAction, *, budget: RunBudget | None = None) -> ToolResult:
        if action.status is not ActionStatus.PLANNED or action not in state.planned_actions:
            raise ActionRejected("unregistered_action", "Record the validated action before dispatch.")
        try:
            tool = ToolName(action.tool_name)
        except ValueError:
            raise ActionRejected("unknown_tool", "The action names an unknown research tool.") from None
        args = self.authorize(tool, action.arguments, state, budget=budget)

        if tool is ToolName.WEB_SEARCH:
            assert self.web is not None and budget is not None
            return self.web.search(action.action_id, WebSearchRequest.model_validate(args), budget)
        if tool is ToolName.WEB_EXTRACT:
            assert self.web is not None and budget is not None
            hits = [source_for_extraction(state, key) for key in args["source_ids"]]
            return self.web.extract(action.action_id, hits, budget)

        if tool is ToolName.MARKET_DATA:
            assert self.market_data is not None
            start, end = date.fromisoformat(args["start_date"]), date.fromisoformat(args["end_date"])
            if "benchmark" in args:
                return self.market_data.compare_performance(
                    action_id=action.action_id, ticker=args["ticker"], benchmark=args["benchmark"],
                    start_date=start, end_date=end, price_basis=PriceBasis(args["price_basis"]),
                )
            return self.market_data.get_history(
                action_id=action.action_id, ticker=args["ticker"], start_date=start, end_date=end,
            )
        if tool is ToolName.CALCULATOR:
            assert self.calculator is not None
            return self.calculator.execute(action.model_copy(update={"arguments": args}))
        if tool is ToolName.SEC_FILINGS and "filing" in args:
            assert self.sec_filings is not None
            return self.sec_filings.get_document_excerpt(action_id=action.action_id, filing=args["filing"])

        start = date.fromisoformat(args["start_date"]) if args["start_date"] is not None else None
        end = date.fromisoformat(args["end_date"]) if args["end_date"] is not None else None
        if tool is ToolName.SEC_FILINGS:
            assert self.sec_filings is not None
            return self.sec_filings.get_company_filings(
                action_id=action.action_id, ticker=args["ticker"], forms=args["forms"],
                start_date=start, end_date=end, limit=args["limit"],
            )
        assert self.news is not None
        return self.news.search_news(
            action_id=action.action_id, query=args["query"], start_date=start, end_date=end, limit=args["limit"],
        )
