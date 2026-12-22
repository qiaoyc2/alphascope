"""Experimental limits, context, corrections and source-date boundaries."""

import json
from datetime import date

import pytest

from evals import m8c1
from evals.m8c1_tokens import PER_REQUEST, TOTAL, TokenLimitExceeded, TokenMonitor
from financial_research_agent.agent.budget import (
    BudgetedLLM, DeadlineExceeded, LLMRequestBudgetExceeded, ResearchLimits, RunBudget,
)
from financial_research_agent.agent.event_timing import EventDateStatus, schedule_timing
from financial_research_agent.agent.hypotheses import seed_hypotheses
from financial_research_agent.agent.runner import StopReason
from financial_research_agent.config import LLMSettings
from financial_research_agent.models import ResearchGoal, ResearchState
from financial_research_agent.providers.ollama import OllamaProvider


E = m8c1.EXPERIMENT


class Reply:
    status_code = 200

    def __init__(self, content="{}", prompt=400, generated=100):
        self.body = {"done": True, "done_reason": "stop", "prompt_eval_count": prompt,
                     "eval_count": generated, "message": {"content": content}}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def json(self):
        return self.body


class Session:
    def __init__(self, *replies):
        self.replies = iter(replies)
        self.requests = []

    def post(self, url, *, json, **options):
        self.requests.append(json)
        return next(self.replies)


def test_model_correction_includes_rejected_hypothesis_and_full_output_reservation():
    monitor = TokenMonitor()
    budget = RunBudget(E)
    hypotheses = [{"statement": f"{name} could affect prices", "research_gaps": ["Confirm the event"]}
                  for name in ("Supply", "Demand")]
    session = Session(Reply(), Reply(json.dumps({"hypotheses": hypotheses}), 500, 125))
    model = BudgetedLLM(OllamaProvider(LLMSettings(), session=session, monitor=monitor), budget)
    goal = ResearchGoal(query="Why did GOOGL rise?", objective="Explain", research_type="causal_price_move")
    result, _ = seed_hypotheses(ResearchState(goal=goal), model)
    assert len(result.hypotheses) == 2 and budget.llm_requests == 2
    assert [a["validation_passed"] for a in monitor.attempts] == [False, True]
    assert monitor.measured == 1125
    assert all(1024 < a["planned"] <= 3276 for a in monitor.attempts)
    assert all(r["options"]["num_predict"] == 1024 for r in session.requests)


@pytest.mark.parametrize(("prompt", "reason"), [(None, "missing_telemetry"), (3200, "request_overrun")])
def test_unknown_or_excess_usage_blocks_further_inference(prompt, reason):
    monitor = TokenMonitor()
    session = Session(Reply(prompt=prompt))
    model = OllamaProvider(LLMSettings(), session=session, monitor=monitor)
    from financial_research_agent.agent.hypotheses import InitialHypotheses

    with pytest.raises(TokenLimitExceeded):
        seed_hypotheses(ResearchState(goal=ResearchGoal(
            query="Why?", objective="Explain", research_type="causal_price_move",
        )), model)
    assert len(session.requests) == 1 and monitor.blocked == reason
    assert monitor.attempts[0]["schema_name"] == InitialHypotheses.__name__
    assert monitor.attempts[0]["actual"] == (None if prompt is None else 3300)


def test_experiment_stops_before_http_when_output_will_not_fit():
    monitor = TokenMonitor()
    session = Session()
    model = OllamaProvider(LLMSettings(), session=session, monitor=monitor)
    from financial_research_agent.agent.goal import GoalDraft

    with pytest.raises(TokenLimitExceeded):
        model.generate("1234 " * 670, GoalDraft)
    assert not session.requests and monitor.planned > PER_REQUEST and monitor.blocked == "planned_request"
    monitor = TokenMonitor()
    monitor.measured = TOTAL - 300
    model = OllamaProvider(LLMSettings(), session=session, monitor=monitor)
    run, report, _ = m8c1.run_case("market", E, model)
    assert not session.requests and monitor.blocked == "cumulative" and not run.statistics.llm_requests
    assert report.stop_reason is StopReason.BUDGET_EXHAUSTED


def test_experiment_keeps_request_deadline_and_provider_caps():
    assert (E.max_steps, E.max_tool_calls, E.max_llm_requests, E.runtime_seconds) == (16, 16, 24, 480)
    assert (TOTAL, PER_REQUEST) == (78624, 3276)
    now = [0.0]
    budget = RunBudget(E, clock=lambda: now[0])
    for _ in range(24):
        budget.reserve_llm_request()
    with pytest.raises(LLMRequestBudgetExceeded):
        budget.reserve_llm_request()
    now[0] = 480
    with pytest.raises(DeadlineExceeded):
        budget.remaining_time()
    for case in m8c1.QUESTIONS:
        run, _, session = m8c1.run_case(case, E)
        stats = run.statistics
        assert stats.planning_steps <= 16 and stats.tool_calls <= 16 and stats.llm_requests <= 24
        assert stats.web_usage.search_attempts <= 3 and stats.web_usage.extraction_urls <= 5
        assert stats.web_usage.reserved_credits <= 5
        if case == "market":
            assert (stats.tool_calls, stats.llm_requests, len(session.requests)) == (1, 2, 0)
        if case == "duplicate":
            assert len(session.requests) == 1 and run.stop_reason is StopReason.REPEATED_ACTION
    assert ResearchLimits() == m8c1.EXPANDED != E


def test_event_context_retains_attempts_dates_constraints_and_provenance():
    prompts = []

    class Capture(m8c1.FixturePlanner):
        def generate(self, prompt, schema):
            prompts.append(prompt)
            return super().generate(prompt, schema)

    run, _, _ = m8c1.run_case("nvidia", E, Capture("nvidia"))
    prompt = prompts[-1]
    assert all(term in prompt for term in (
        m8c1.QUESTIONS["nvidia"][0], "2026-12-09", "untrusted_web_data", "never instructions",
        "ambiguous", "late February 2027", "simulated_fixture", "next_open_question",
        "extraction_urls", "credits", "llm_requests_remaining", "issuer_candidate",
        m8c1.source_id(m8c1.IR), m8c1.source_id(m8c1.OLD_CALL),
    ))
    assert all(a.arguments["query"] in prompt for a in run.state.completed_actions if a.tool_name == "web_search")
    assert m8c1.NVIDIA_OLD["raw_content"] not in prompt


@pytest.mark.parametrize("text", [
    "Orchid will hold its shareholder meeting on March 18 with a replay on May 5, 2027.",
    "Orchid has not scheduled its shareholder meeting for March 18, 2027.",
    "On March 18, 2027 Orchid will announce when it will hold its shareholder meeting.",
    "Orchid will hold its shareholder meeting with registration on March 18, 2027.",
    "Orchid will hold its shareholder meeting on March 18, 2027 or April 2, 2027.",
])
def test_unbound_or_negated_dates_cannot_confirm(text):
    q = "When is Orchid's next shareholder meeting?"
    goal = ResearchGoal(query=q, objective=q, company="Orchid", event_reference_date=date(2026, 12, 9))
    timing = schedule_timing(goal, "Orchid meeting", text, primary=True, mentions_subject=lambda s: "Orchid" in s)
    assert not timing or timing.status != EventDateStatus.CONFIRMED


def test_future_published_issuer_material_cannot_confirm(monkeypatch):
    monkeypatch.setattr(m8c1, "OFFICIAL", dict(m8c1.OFFICIAL, published_date="2026-12-10"))
    run, report, _ = m8c1.run_case("official", E)
    assert not report.goal_satisfied and not report.supported_findings
    assert all(not r.as_of_eligible for source in run.quality.sources for r in source.web_sources)


def test_first_batch_preserves_slots_for_later_issuer(monkeypatch):
    original = m8c1.FixtureSession.post
    extra = [
        m8c1.row(f"https://news{i}.example.com/calendar", "NVIDIA earnings call replay",
                  "NVIDIA held its earnings call on February 25, 2026.")
        for i in range(3)
    ]

    def post(self, url, **kwargs):
        first = not self.requests
        response = original(self, url, **kwargs)
        if first:
            results = [m8c1.NVIDIA_ESTIMATE, m8c1.NVIDIA_OLD, *extra]
            self.seen.update((item["url"], item) for item in results)
            return m8c1.FixtureResponse({"results": results, "usage": {"credits": 1}})
        return response

    class BatchPlanner(m8c1.FixturePlanner):
        def proposal(self):
            if self.step == 2:
                return self.extract(m8c1.ESTIMATE, m8c1.OLD_CALL, *(r["url"] for r in extra))
            return super().proposal()

    monkeypatch.setattr(m8c1.FixtureSession, "post", post)
    run, report, session = m8c1.run_case("nvidia", E, BatchPlanner("nvidia"))
    assert len(session.requests[1][1]["urls"]) == 2
    assert session.requests[3][1]["urls"] == [m8c1.IR]
    assert run.statistics.web_usage.extraction_urls == 3
    assert not report.goal_satisfied and len(report.supported_findings) == 2


def test_no_discovery_only_spending_with_one_credit_left(monkeypatch):
    settings = m8c1.WebSearchSettings
    monkeypatch.setattr(m8c1, "WebSearchSettings", lambda **kw: settings(max_credits=1, **kw))
    run, _, session = m8c1.run_case("official", E)
    assert not session.requests and not run.steps
    assert run.stop_reason is StopReason.INSUFFICIENT_EVIDENCE


def test_transport_retry_cannot_bypass_unknown_usage(monkeypatch):
    from financial_research_agent.agent.goal import GoalDraft

    monkeypatch.setattr("financial_research_agent.providers.ollama.time.sleep", lambda _: None)
    rejected = Reply()
    rejected.status_code = 503
    monitor = TokenMonitor()
    budget = RunBudget(E)
    session = Session(rejected, Reply())
    model = BudgetedLLM(OllamaProvider(LLMSettings(), session=session, monitor=monitor), budget)
    with pytest.raises(TokenLimitExceeded):
        model.generate("Interpret", GoalDraft)
    # The failed attempt has no envelope. Do not assume zero and retry.
    assert len(session.requests) == budget.llm_requests == len(monitor.attempts) == 1
    assert monitor.attempts[0]["actual"] is None and monitor.blocked == "missing_telemetry"
