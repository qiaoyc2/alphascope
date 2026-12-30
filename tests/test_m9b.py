"""M9B recovery decisions, authorization, accounting and replay. No network or configured providers."""

from dataclasses import replace

import pytest

from evals import m9b
from evals.m9b_cases import CASES, REFINE, RETAINED, Transport
from financial_research_agent.agent.budget import ResearchLimits
from financial_research_agent.agent.planning import ranked_leads
from financial_research_agent.agent.recovery import (
    refinement, reviewed_document, same_lookup, single_lookup, web_progress,
)
from financial_research_agent.agent.runner import ResearchRun
from financial_research_agent.config import WebSearchSettings
from financial_research_agent.models import ObservationProvenance
from financial_research_agent.tools import ToolName
from financial_research_agent.tools.planning import action_fingerprint


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("unexpected network request or real credit reservation")

    monkeypatch.setattr("requests.Session.send", deny)
    monkeypatch.setattr("socket.getaddrinfo", deny)
    monkeypatch.setattr("financial_research_agent.tools.web_search._reserve_local_monthly", deny)


@pytest.mark.parametrize("key", CASES)
def test_trajectory(key):
    run, views = m9b.run_trial(CASES[key])
    row = m9b.score(key, run, views)
    assert row["passed"], row
    assert row["tools"] == len(run.state.completed_actions) == sum(step.tool_executed for step in run.steps)
    assert all(len(view) <= 4 for view in views)
    assert all(obs.provenance == ObservationProvenance.SIMULATED_FIXTURE for obs in run.state.observations)
    usage = run.statistics.web_usage
    assert sum(a.reserved_credits for a in usage.attempts) == row["reserved"]
    assert len(usage.attempts) == row["tools"]
    if key in RETAINED:
        assert row["retained_use"] and CASES[key].case.primary in row["views"][2]
    if key in REFINE:
        assert row["refined"] and row["searches"] == 2
    assert ResearchRun.model_validate_json(run.model_dump_json()) == run


def test_trace_identifies_the_original_proposal_and_separately_authorized_replacement():
    run, _ = m9b.run_trial(CASES["Q"])
    step = run.steps[2]
    assert step.raw_proposal.tool == ToolName.WEB_SEARCH and not step.raw_valid
    assert step.correction_category == "retained_source" and "inaccessible" in step.note
    assert step.authorized_tool == ToolName.WEB_EXTRACT and step.tool_executed
    action = run.state.completed_actions[2]
    assert step.action_id == action.action_id
    assert step.fingerprint == action_fingerprint(step.authorized_tool, action.arguments)
    assert step.remaining_budget.tool_calls == 5


def test_bad_id_never_repaired_and_partial_document_never_promoted():
    run, _ = m9b.run_trial(CASES["invalid"])
    step = run.steps[1]
    assert step.validation == "blocked" and step.correction_category == "invalid_arguments"
    assert not step.tool_executed and not step.action_id and run.steps[2].tool_executed
    run, _ = m9b.run_trial(CASES["O"])
    assert len(run.steps) == 2 and run.steps[-1].tool_executed
    assert not run.quality.goal_satisfied and run.quality.supported_findings
    assert not reviewed_document(run.state, run.quality.model_copy(update={"supported_findings": []}), [])


@pytest.mark.parametrize("key,expected", [
    ("auth", "provider_error"), ("empty", "empty_search"), ("cancel", "inaccessible"), ("B", "admitted"),
])
def test_classification(key, expected):
    run, _ = m9b.run_trial(CASES[key])
    progress = web_progress(run.state, run.quality, ranked_leads(run.state, run.quality))
    assert progress.outcome == expected


@pytest.mark.parametrize("limit,count", [("max_steps", 3), ("max_tool_calls", 3), ("max_llm_requests", 4)])
@pytest.mark.parametrize("challenge", ["duplicate", "search"])
def test_no_search_without_capacity_for_followup(limit, count, challenge):
    trial = replace(CASES["nv-yes"], challenge=challenge)
    run, _ = m9b.run_trial(trial, limits=ResearchLimits(**{limit: count}))
    assert run.statistics.web_usage.search_attempts == 1
    assert run.statistics.tool_calls == 2 and not run.quality.goal_satisfied


def test_url_cap_and_non_event_last_credit(monkeypatch):
    monkeypatch.setattr(m9b, "WebSearchSettings", lambda **kw: WebSearchSettings(max_extract_urls=1, **kw))
    run, _ = m9b.run_trial(CASES["nv-yes"])
    assert run.statistics.web_usage.search_attempts == run.statistics.web_usage.extraction_urls == 1
    monkeypatch.setattr(m9b, "WebSearchSettings", WebSearchSettings)
    run, _ = m9b.run_trial(replace(CASES["filing-gap"], credits=3))
    assert run.statistics.web_usage.reserved_credits == 2 and not run.quality.supported_findings


def test_scope_and_channel_guards():
    run, _ = m9b.run_trial(CASES["nv-yes"])
    state = run.state
    first = state.completed_actions[0].arguments
    assert same_lookup(state, first)
    assert not same_lookup(state, {**first, "include_domains": ["example.com"]})
    assert not same_lookup(state, {**first, "query": "NVIDIA shareholder meeting"})
    assert not same_lookup(state, {**first, "query": "NVIDIA earnings call Q2 FY2027"})
    assert not same_lookup(state, {**first, "end_date": "2026-12-01"})
    assert not refinement(state)  # issuer channel already attempted
    goal = state.goal.model_copy(update={"query": state.goal.query + " Also find the merger filing."})
    assert not single_lookup(state.model_copy(update={"goal": goal}))


def test_fixture_never_unlocks_by_ordinal_or_before_discovery():
    trial = CASES["nv-yes"]
    session = Transport(trial)
    plain = {"query": trial.case.question, "max_results": 5}
    assert session.search(plain) == session.search(plain) == [trial.case.pages[0]]
    focused = {**plain, "query": trial.case.question + " investor relations"}
    assert trial.case.target in session.search(focused)
    assert trial.case.target not in session.search({**focused, "max_results": 1})
    assert not session.search({**focused, "end_date": "2026-01-01"})
    assert not session.search({**focused, "include_domains": ["unrelated.example.com"]})
    with pytest.raises(KeyError):
        session.post("https://api.tavily.com/extract", json={"urls": [trial.case.target.url]})


def override_proposal(monkeypatch, number, payload):
    generate = m9b.Challenge.generate_with_budget

    def scripted(self, prompt, schema, *, before_attempt):
        result = generate(self, prompt, schema, before_attempt=before_attempt)
        if len(self.views) == number:
            return m9b.scripted_result(payload, schema)
        return result

    monkeypatch.setattr(m9b.Challenge, "generate_with_budget", scripted)


def test_empty_intervening_search_preserves_the_inspection_gap(monkeypatch):
    trial = replace(CASES["nv-yes"], challenge="search")
    override_proposal(monkeypatch, 4, m9b._plan("web_search", {"query": trial.case.question}))
    override_proposal(monkeypatch, 5, m9b._plan("web_extract", {
        "source_ids": [m9b.source_id(trial.case.target.url)],
    }))
    run, _ = m9b.run_trial(trial)
    assert run.steps[3].correction_category == "source_refinement"
    assert run.statistics.web_usage.reserved_credits == 5 and run.quality.goal_satisfied


def test_stop_after_discovery_uses_only_a_concrete_primary(monkeypatch):
    override_proposal(monkeypatch, 2, m9b._plan(arguments={}, gap="No document selected."))
    run, _ = m9b.run_trial(CASES["B"])
    assert run.steps[1].correction_category == "retained_source" and run.quality.goal_satisfied
    run, _ = m9b.run_trial(CASES["empty"])
    assert run.statistics.tool_calls == 1 and not run.quality.supported_findings


@pytest.mark.parametrize("kind", ["missing-purpose", "unknown-batch", "url"])
def test_failure_does_not_launder_malformed_proposal(monkeypatch, kind):
    trial = CASES["Q"]
    if kind == "missing-purpose":
        proposal = m9b._plan("web_search", {"query": trial.case.question + " latest details"})
        proposal["purpose"] = None
    else:
        ids = [m9b.source_id(trial.case.pages[0].url), "web-" + "0" * 24]
        proposal = m9b._plan("web_extract", {"source_ids": ids if kind == "unknown-batch" else ["http://127.0.0.1"]})
    override_proposal(monkeypatch, 3, proposal)
    run, _ = m9b.run_trial(trial)
    assert run.steps[2].validation == "blocked" and not run.steps[2].tool_executed
    assert run.steps[3].tool_executed and run.quality.goal_satisfied


@pytest.mark.parametrize("extra", [" and the latest amendment", " from 2025", " and compare the yields"])
def test_document_stop_respects_other_gaps(extra):
    run, _ = m9b.run_trial(CASES["O"])
    goal = run.state.goal.model_copy(update={"query": run.state.goal.query + extra})
    assert not reviewed_document(run.state.model_copy(update={"goal": goal}), run.quality, [])


def test_first_event_search_must_leave_room_to_inspect():
    run, _ = m9b.run_trial(CASES["B"], limits=ResearchLimits(max_steps=1))
    assert run.stop_reason == "budget_exhausted" and not run.statistics.web_usage.attempts
