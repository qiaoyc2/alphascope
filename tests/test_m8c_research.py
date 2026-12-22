"""Regression fixtures for recent stock questions and evidence-grounded stopping."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from evals.cases import scripted_result
from financial_research_agent.agent.dispatch import ToolRegistry
from financial_research_agent.agent.goal import interpret_goal
from financial_research_agent.agent.quality import QualityStatus
from financial_research_agent.agent.report import build_research_report
from financial_research_agent.agent.runner import ResearchRunner, StopReason
from financial_research_agent.models import ObservationProvenance, PricePremise, ResearchType, utc_now
from financial_research_agent.providers.market_data import (
    MarketDataError, MarketDataErrorCode, PriceBar, PriceHistory,
)
from financial_research_agent.tools import ToolName
from financial_research_agent.tools.market_data import MarketDataTool


TODAY = date(2026, 10, 15)
START, END = TODAY - timedelta(days=30), TODAY - timedelta(days=1)
ORIGINAL = "How's NVIDIA's stock goes?"


def draft(**fields):
    return {
        "objective": "Assess the question.", "research_type": "other", "company": None,
        "ticker": None, "benchmark": None, "temporal_expression": None, "start_date": None,
        "end_date": None, "price_premise": None, "clarification": None, **fields,
    }


def proposal(**fields):
    return {
        "recommended_action": "continue", "next_tool": "web_search",
        "purpose": "Look for possible explanations.", "information_gap": "The movement needs a source.",
        "reason": "Look for a public source.", "hypothesis_ids": [], "hypothesis_updates": [], **fields,
    }


class Model:
    def __init__(self, *responses):
        self.responses = iter(responses)

    def generate(self, _prompt, schema):
        return scripted_result(next(self.responses), schema)


def goal(question, **fields):
    return interpret_goal(question, Model(draft(**fields)), clock=lambda: TODAY)[0]


class Closings:
    def __init__(self, *, fail=False):
        self.calls = []
        self.fail = fail

    def get_price_history(self, request):
        self.calls.append(request)
        if self.fail:
            raise MarketDataError(MarketDataErrorCode.PROVIDER_UNAVAILABLE, "Simulated provider unavailable")
        end = 106 if request.ticker != "AMD" else 102
        rows = [(request.start_date, 100), (request.start_date + timedelta(days=1), 101), (request.end_date, end)]
        return PriceHistory(
            ticker=request.ticker, requested_start_date=request.start_date, requested_end_date=request.end_date,
            actual_start_date=request.start_date, actual_end_date=request.end_date, currency="USD",
            provider="simulated", source_url=f"https://example.invalid/prices/{request.ticker}", retrieved_at=utc_now(),
            adjustment_policy="simulated adjusted closes",
            bars=[PriceBar(trading_date=day, open=value, high=value, low=value, close=value,
                           adjusted_close=value, volume=1000) for day, value in rows],
        )


def runner(prices, *responses):
    tools = ToolRegistry(market_data=MarketDataTool(prices),
                         provenance={ToolName.MARKET_DATA: ObservationProvenance.SIMULATED_FIXTURE})
    return ResearchRunner(Model(*responses), tools)


@pytest.mark.parametrize(("question", "ticker", "draft_values"), [
    (ORIGINAL, "NVDA", {"company": "NVIDIA"}),
    ("How is Apple doing lately?", "AAPL", {"company": "Apple"}),
    ("What's happening with Tesla stock?", "TSLA", {"company": "Tesla"}),
    ("How much has Microsoft gained recently?", "MSFT", {"company": "Microsoft"}),
    ("How has AAPL performed over the past month?", "AAPL",
     {"ticker": "AAPL", "temporal_expression": "over the past month"}),
])
def test_recent_intent_resolves_names_and_completed_daily_window(question, ticker, draft_values):
    result = goal(question, **draft_values)
    assert result.research_type is ResearchType.PRICE_COMPARISON
    assert result.ticker == ticker and not result.needs_clarification
    assert (result.start_date, result.end_date) == (START, END)
    assert result.query == question and result.assumptions


def test_explicit_iso_scope_wins_over_incorrect_draft_dates():
    result = goal(
        "How did NVIDIA perform from 2026-08-28 to 2026-10-12?",
        start_date=date(2026, 9, 1), end_date=date(2026, 10, 11),
    )
    assert (result.start_date, result.end_date) == (date(2026, 8, 28), date(2026, 10, 12))
    assert result.ticker == "NVDA" and not result.needs_clarification
    assert not result.assumptions


@pytest.mark.parametrize("question", [
    "How's the stock doing?",
    "How's stock doing since 2026?",
    "Why is Google dropping recently?",
    "How did NVIDIA perform from 03/04 to 04/05?",
    "How did NVIDIA perform from 2026-08-28 to 2026-10-12 or last week?",
    "Compare NVIDIA and Google over the past month.",
    "What is NVIDIA's current stock price right now?",
])
def test_missing_scope_or_live_quote_clarifies_without_provider_calls(question):
    prices = Closings()
    run = runner(prices, draft()).run(question, today=TODAY)
    assert run.stop_reason is StopReason.NEEDS_CLARIFICATION
    assert not prices.calls and run.state.tool_call_count == 0
    assert run.state.goal.unresolved_details


def test_issuer_word_cannot_choose_a_share_class():
    result = goal("Why is GOOGLE dropping recently?", ticker="GOOGLE")
    assert result.ticker is None
    assert "GOOGL or GOOG" in result.unresolved_details[0]
    assert result.price_premise is PricePremise.DECLINE


def test_next_earnings_question_stays_out_of_market_research():
    result = goal("When is NVIDIA's next earnings call?", company="NVIDIA")
    assert result.research_type is ResearchType.OTHER
    assert result.start_date is None and result.ticker is None


@pytest.mark.parametrize(("research_type", "price_premise"), [
    ("other", None),
    ("causal_price_move", "rise"),
])
def test_original_misclassification_and_off_scope_proposal_recover_to_market_finding(research_type, price_premise):
    prices = Closings()
    run = runner(prices, draft(company="NVIDIA", research_type=research_type, price_premise=price_premise),
                 proposal(arguments={"query": "NVIDIA stock performance"})).run(
        ORIGINAL, today=TODAY,
    )
    assert run.stop_reason is StopReason.GOAL_SATISFIED
    assert run.state.goal.price_premise is None
    assert run.steps[0].proposed_tool is ToolName.WEB_SEARCH
    assert run.steps[0].authorized_tool is ToolName.MARKET_DATA
    assert run.steps[0].correction_category == "market_scope_required"
    assert [(entry.ticker, entry.start_date, entry.end_date) for entry in prices.calls] == [("NVDA", START, END)]
    assert run.quality is not None and run.quality.status is QualityStatus.SUFFICIENT
    report = build_research_report(run)
    assert report.goal_satisfied and report.supported_findings
    assert report.metrics[0].stock.return_pct == pytest.approx(6)
    assert any("30 calendar days" in detail for detail in report.methodology)


def test_two_security_comparison_uses_existing_aligned_returns():
    prices = Closings()
    run = runner(prices, draft(), proposal(arguments={"query": "compare equities"})).run(
        "Compare NVIDIA and AMD over the past month.", today=TODAY,
    )
    assert run.stop_reason is StopReason.GOAL_SATISFIED
    metric = build_research_report(run).metrics[0]
    assert metric.stock.ticker == "NVDA" and metric.benchmark.ticker == "AMD"
    assert metric.session_count == 3 and metric.relative_performance_percentage_points == pytest.approx(4)


def test_exact_market_duplicate_after_provider_error_is_never_retried():
    prices = Closings(fail=True)
    scoped = proposal(next_tool="market_data", arguments={
        "ticker": "NVDA", "start_date": START.isoformat(), "end_date": END.isoformat(),
    })
    run = runner(prices, draft(company="NVIDIA"), scoped, scoped).run(ORIGINAL, today=TODAY)
    assert run.stop_reason is StopReason.REPEATED_ACTION
    assert len(prices.calls) == 1 and run.steps[-1].duplicate
    assert run.state.tool_results[0].error.code == MarketDataErrorCode.PROVIDER_UNAVAILABLE
    report = build_research_report(run)
    assert not report.goal_satisfied and not report.supported_findings


def test_measured_rise_refutes_causal_decline_before_search_or_hypotheses():
    prices = Closings()
    run = runner(prices, draft(), proposal(next_tool="market_data")).run(
        "Why is NVIDIA dropping lately?", today=TODAY,
    )
    assert run.stop_reason is StopReason.NEEDS_CLARIFICATION
    assert len(prices.calls) == 1
    report = build_research_report(run)
    assert report.supported_findings and not report.goal_satisfied
    assert not report.hypotheses
