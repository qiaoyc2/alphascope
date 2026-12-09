from __future__ import annotations

import json

import pytest
from pydantic import HttpUrl

from evals.cases import END, SEEDS, START, _plan
from examples.autonomous_research_demo import FixturePrices
from financial_research_agent.agent.budget import BudgetedLLM, DeadlineExceeded, ResearchLimits, RunBudget
from financial_research_agent.agent.dispatch import ToolRegistry
from financial_research_agent.agent.hypotheses import initialize_research
from financial_research_agent.agent.report import build_research_report, validate_research_report
from financial_research_agent.agent.runner import ResearchRunner, StopReason
from financial_research_agent.models import ResearchGoal
from financial_research_agent.providers.llm import LLMError, LLMErrorCategory
from financial_research_agent.tools.market_data import MarketDataTool
from test_ollama import provider, response


QUESTION = f"Why did GOOGL underperform QQQ from {START} to {END}?"
GOAL = {
    "objective": QUESTION, "research_type": "causal_price_move", "company": None,
    "ticker": "GOOGL", "benchmark": "QQQ", "start_date": str(START), "end_date": str(END),
    "temporal_expression": f"{START} to {END}", "price_premise": "underperform", "clarification": None,
}


def _json_reply(payload):
    return response(json.dumps(payload))


def _truncated():
    return response(envelope={
        "done": True, "done_reason": "length", "eval_count": 1024, "prompt_eval_count": 780,
        "message": {"content": '{"hypotheses": [', "thinking": "private scratch text"},
    })


def _market(ending_price=94):
    class Prices(FixturePrices):
        def get_price_history(self, request):
            result = super().get_price_history(request)
            return result.model_copy(update={"source_url": HttpUrl(f"https://example.invalid/fixture/{request.ticker}")})

    return ToolRegistry(market_data=MarketDataTool(Prices(ending_price=ending_price)))


@pytest.mark.parametrize(("first_reply", "category"), [
    (_truncated, LLMErrorCategory.INVALID_RESPONSE),
    (lambda: _json_reply({"hypotheses": []}), LLMErrorCategory.SCHEMA_VALIDATION),
])
def test_hypotheses_get_one_corrective_generation_with_safe_telemetry(first_reply, category):
    client = provider(_json_reply(GOAL), _json_reply(_plan("market_data")), first_reply(),
                      _json_reply(SEEDS), _json_reply(_plan(arguments={}, gap="Causality remains unresolved.")), retries=2)
    run = ResearchRunner(client, _market()).run(QUESTION, as_of_date=END)
    assert run.stop_reason is StopReason.INSUFFICIENT_EVIDENCE
    perf = run.statistics.llm_performance
    assert [item.schema_name for item in perf[:4]] == [
        "GoalDraft", "ScopedPriceProposal", "InitialHypotheses", "InitialHypotheses",
    ]
    assert [item.output_token_limit for item in perf] == [512, 512, 1024, 1024, 512]
    assert perf[2].error_category is category and not perf[2].validation_passed
    assert perf[3].validation_passed
    if category is LLMErrorCategory.INVALID_RESPONSE:
        assert perf[2].termination_reason == "length" and perf[2].output_tokens == 1024
    assert all(call.kwargs["json"]["options"]["num_ctx"] == 4096 for call in client.session.post.call_args_list)
    assert "private scratch text" not in run.model_dump_json()
    assert len(run.state.hypotheses) == 2 and run.statistics.tool_calls == 1


def test_failed_hypotheses_preserve_the_verified_price_and_reference():
    client = provider(_json_reply(GOAL), _json_reply(_plan("market_data")), _truncated(), _truncated())
    run = ResearchRunner(client, _market()).run(QUESTION, as_of_date=END)
    assert run.stop_reason is StopReason.INSUFFICIENT_EVIDENCE
    assert run.statistics.llm_requests == 4 and run.statistics.tool_calls == 1
    assert [issue.code for issue in run.issues] == ["hypothesis_generation_failed"]
    assert not run.state.hypotheses
    report = build_research_report(run)
    assert report.metrics[0].relative_performance_percentage_points == pytest.approx(-5)
    assert report.supported_findings[0].citation_numbers == [1, 2]
    assert "could not generate usable causal hypotheses" in report.stop_explanation
    validate_research_report(report, run)


def test_corrective_generation_respects_request_cap():
    client = provider(_json_reply(GOAL), _json_reply(_plan("market_data")), _truncated())
    run = ResearchRunner(client, _market()).run(QUESTION, ResearchLimits(max_llm_requests=3), as_of_date=END)
    assert run.stop_reason is StopReason.BUDGET_EXHAUSTED
    assert client.session.post.call_count == 3
    assert run.statistics.tool_calls == 1 and run.statistics.llm_performance[-1].termination_reason == "length"
    assert build_research_report(run).metrics[0].relative_performance_percentage_points == pytest.approx(-5)


def test_corrective_generation_respects_runtime():
    clock = [0.0]
    budget = RunBudget(ResearchLimits(runtime_seconds=1), clock=lambda: clock[0])
    client = provider(_truncated())
    bounded = BudgetedLLM(client, budget)

    class ConsumeRemainingTime:
        def generate(self, prompt, schema):
            try:
                return bounded.generate(prompt, schema)
            except LLMError:
                clock[0] = 1.1
                raise

    goal = ResearchGoal.model_validate({key: value for key, value in GOAL.items() if key != "clarification"}
                                       | {"query": QUESTION})
    with pytest.raises(DeadlineExceeded):
        initialize_research(goal, ConsumeRemainingTime())
    assert client.session.post.call_count == 1 and budget.llm_requests == 1


def test_conflicting_relative_premise_ends_before_hypotheses():
    client = provider(_json_reply(GOAL), _json_reply(_plan("market_data")))
    run = ResearchRunner(client, _market(ending_price=106)).run(QUESTION, as_of_date=END)
    assert run.stop_reason is StopReason.NEEDS_CLARIFICATION
    assert run.quality.premise.conditional_valid is False and run.statistics.llm_requests == 2
    assert not run.state.hypotheses
