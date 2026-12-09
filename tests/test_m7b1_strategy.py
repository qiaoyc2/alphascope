from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from evals.cases import END, START, _plan, scripted_result
from evals.web_cases import (
    ISSUER, PRIMARY_ANNOUNCEMENT, FixtureResponse, WebFixtureSession, WebPlannerFixture, replay_web_case,
)
from financial_research_agent.agent.budget import ResearchLimits
from financial_research_agent.agent.dispatch import ToolRegistry
from financial_research_agent.agent.hypotheses import initialize_research
from financial_research_agent.agent.planning import FactualWebProposal
from financial_research_agent.agent.quality import ClaimKind
from financial_research_agent.agent.report import build_research_report, render_report_markdown, validate_research_report
from financial_research_agent.agent.runner import ResearchRunner, StopReason
from financial_research_agent.agent.web_evidence import WebLeadRole
from financial_research_agent.config import WebSearchSettings
from financial_research_agent.models import ResearchGoal, ResearchState, ResearchType
from financial_research_agent.providers.tavily import TavilyProvider
from financial_research_agent.providers.web_search import source_id
from financial_research_agent.tools import ToolName
from financial_research_agent.tools.planning import action_signature, validate_tool_arguments
from financial_research_agent.tools.web_search import WebResearchTool


def test_relative_hypotheses_keep_testable_checks_and_deduplicate_focus():
    class Proposer:
        def generate(self, prompt, schema):
            assert "counterevidence_to_seek" in prompt and "Volatility by itself" in prompt
            issuer = {
                "statement": "An issuer revenue forecast cut could have reduced expected earnings.",
                "research_gaps": ["Compare guidance with the earlier forecast."],
                "support_to_seek": "A materially lower new revenue outlook.",
                "counterevidence_to_seek": "Unchanged guidance and unchanged analyst estimates.",
                "search_focus": "revenue guidance revision",
            }
            benchmark = {
                "statement": "A high-weight benchmark holding could have contributed disproportionately.",
                "research_gaps": ["Check published constituent weights and returns."],
                "support_to_seek": "Large positive return contributions from other holdings.",
                "counterevidence_to_seek": "Other large holdings contributed little to the index return.",
                "search_focus": "benchmark constituent performance attribution",
            }
            return scripted_result({"hypotheses": [
                issuer, {**issuer, "statement": "Lower revenue forecasts might have weighed on the stock."}, benchmark,
            ]}, schema)

    goal = ResearchGoal(query="Why did ABC underperform XYZ?", objective="Assess relative movement.",
                        ticker="ABC", benchmark="XYZ", research_type=ResearchType.CAUSAL_PRICE_MOVE)
    state, _ = initialize_research(goal, Proposer())
    assert len(state.hypotheses) == 2
    assert all(item.support_to_seek and item.counterevidence_to_seek and item.research_gaps for item in state.hypotheses)


def test_query_paraphrases_cannot_use_a_new_credit_but_a_new_target_can():
    state = ResearchState(goal=ResearchGoal(
        query="Why did ABC underperform XYZ?", objective="Compare returns and evidence.", start_date=START, end_date=END,
        as_of_date=END,
    ))

    def signature(query, topic="general"):
        args = validate_tool_arguments(ToolName.WEB_SEARCH, {"query": query, "topic": topic}, state)
        assert args["start_date"] == str(START) and args["end_date"] == str(END)
        return action_signature(ToolName.WEB_SEARCH, args)

    assert signature("ABC earnings outlook news August 2026") == signature("Financial reporting on ABC guidance and profits", "news")
    assert signature("ABC earnings outlook") != signature("ABC antitrust lawsuit")


def test_comparison_echo_is_refocused_from_the_selected_gap(monkeypatch):
    def echo(self, prompt):
        if self.plan_calls == 1:
            return _plan("web_search", {"query": "GOOGL QQQ underperformance August 2026 to October 2026"},
                         gap="Infrastructure investment announcement")
        if self.plan_calls == 2:
            return _plan("web_extract", {"source_ids": [source_id(ISSUER)]})
        return _plan(arguments={}, gap="Causal mechanism remains unverified.")

    monkeypatch.setattr(WebPlannerFixture, "_plan", echo)
    run, _, session = replay_web_case("D")
    first_search = session.requests[0][1]
    assert first_search["query"] == "GOOGL infrastructure investment announcement"
    assert first_search["end_date"] == str(END)
    assert any(step.correction_category == "web_query_focus" for step in run.steps)
    assert run.stop_reason is StopReason.INSUFFICIENT_EVIDENCE


def test_first_relative_plan_sees_only_the_required_market_tool():
    run, planner, _ = replay_web_case("D")
    first_plan = planner.prompts[1]
    assert "The stated price premise has not been measured" in first_plan
    assert '"available_tools":["market_data"]' in first_plan
    assert '"web_search"' not in first_plan and "<untrusted_web_data>" not in first_plan
    assert run.steps[0].authorized_tool is ToolName.MARKET_DATA
    assert "Return exactly two distinct conditional mechanisms" in planner.prompts[2]


def test_factual_web_format_rejects_unavailable_hypothesis_references():
    proposal = _plan("web_search", {"query": "Alphabet earnings call date"})
    assert FactualWebProposal.model_validate(proposal).hypothesis_ids == []
    with pytest.raises(ValidationError):
        FactualWebProposal.model_validate({**proposal, "hypothesis_ids": ["H1"]})


def test_unproductive_search_replans_and_extracts_only_the_matching_release():
    class Results(WebFixtureSession):
        def post(self, url, *, json, headers, **kwargs):
            if url.endswith("/search") and not self.requests:
                self.requests.append((url, json))
                return FixtureResponse({"results": [
                    {"url": "https://www.example.com/blocked", "title": "Access Denied", "published_date": "2026-10-06"},
                    {"url": "https://abc.xyz/investor/faqs-and-general-information", "title": "Alphabet investor FAQs",
                     "published_date": "2026-10-06", "content": "Alphabet corporate information"},
                ]})
            return super().post(url, json=json, headers=headers, **kwargs)

    class Planner(WebPlannerFixture):
        def _plan(self, prompt):
            if self.plan_calls == 1:
                return _plan("web_search", {"query": "Alphabet investor events"}, gap="Identify the scheduled call.")
            if self.plan_calls == 2:
                assert "No gap-specific source" in prompt and "Alphabet investor events" in prompt
                return _plan("web_search", {"query": "Alphabet quarterly earnings call date announcement"},
                             gap="Find the dated press release naming the conference call.")
            assert '"lead_role":"direct"' in prompt
            return _plan("web_extract", {"source_ids": [source_id(PRIMARY_ANNOUNCEMENT)]})

    question = f"Find the Alphabet third quarter earnings call date announcement from {START} to {END}."
    session = Results("C", date(2026, 10, 6))
    settings = WebSearchSettings(enabled=True, free_only_verified=True, api_key="offline-mock-token")
    provider = TavilyProvider(settings, session=session, resolve_public=lambda _: True)
    registry = ToolRegistry(web=WebResearchTool(provider, settings))
    run = ResearchRunner(Planner("C", question, START, END), registry).run(question, ResearchLimits(), as_of_date=END)
    assert run.stop_reason is StopReason.GOAL_SATISFIED
    assert [url.rsplit("/", 1)[1] for url, _ in session.requests] == ["search", "search", "extract"]
    assert session.requests[-1][1]["urls"] == [PRIMARY_ANNOUNCEMENT]
    report = build_research_report(run)
    assert [item.kind for item in report.supported_findings] == [ClaimKind.WEB_REPORT]
    assert all(item.kind is ClaimKind.WEB_DISCOVERY and item.citation_numbers for item in report.research_leads)
    roles = {item.lead_role for group in report.coverage for item in group.web_sources}
    assert {WebLeadRole.DIRECT, WebLeadRole.ADMIN, WebLeadRole.INACCESSIBLE} <= roles
    assert "## Research leads" in render_report_markdown(report)
    validate_research_report(report, run)


@pytest.mark.parametrize("scenario", ["D", "G"])
def test_research_leads_do_not_become_substantive_claims(scenario):
    run, _, _ = replay_web_case(scenario)
    report = build_research_report(run)
    assert report.research_leads
    assert all(finding.kind is not ClaimKind.WEB_DISCOVERY for finding in report.supported_findings)
    assert all(finding.kind is not ClaimKind.CAUSAL_CONCLUSION for finding in report.supported_findings)
    assert not report.goal_satisfied
    validate_research_report(report, run)
