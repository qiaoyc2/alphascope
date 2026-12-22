"""Regression coverage for issuer schedules, qualified findings and bounded planning."""

from datetime import date

import pytest

from evals.m8c1 import (
    DAY, ESTIMATE, EXPANDED, IR, OLD_LIMITS, ORCHID, ORCHID_ESTIMATE, ORCHID_OLD,
    FixturePlanner, run_case, row,
)
from financial_research_agent.agent.budget import DeadlineExceeded, ResearchLimits, RunBudget
from financial_research_agent.agent.dispatch import ToolRegistry
from financial_research_agent.agent.event_timing import EventDateStatus, schedule_timing
from financial_research_agent.agent.quality import QualityStatus
from financial_research_agent.agent.report import ResearchReport, render_report_markdown
from financial_research_agent.agent.runner import ResearchRunner, StopReason
from financial_research_agent.config import WebSearchSettings
from financial_research_agent.execution import RunControl
from financial_research_agent.models import ResearchGoal
from financial_research_agent.providers.web_search import WebProviderError


def cited_urls(report, finding):
    return {str(citation.url) for citation in report.citations if citation.number in finding.citation_numbers}


def test_reconstruction_preserves_unofficial_reporting_window_and_reviewed_issuer_material():
    run, report, session = run_case("nvidia", EXPANDED)
    assert run.state.goal.event_reference_date == DAY
    assert not run.quality.goal_satisfied and run.quality.status is QualityStatus.PARTIAL
    assert run.stop_reason is StopReason.INSUFFICIENT_EVIDENCE
    findings = {url: finding for finding in report.supported_findings for url in cited_urls(report, finding)}
    assert set(findings) == {ESTIMATE, IR}
    assert "Unofficial estimate" in findings[ESTIMATE].statement
    assert "earnings release" in findings[ESTIMATE].statement and "late February 2027" in findings[ESTIMATE].statement
    assert "issuer material reviewed" in findings[IR].statement
    assert "confirmed upcoming earnings call date" in report.executive_summary
    assert not report.goal_satisfied and report.open_questions and not report.metrics
    assert report.research_limits == EXPANDED and len(session.requests) == 4
    assert report == ResearchReport.model_validate_json(report.model_dump_json())
    markdown = render_report_markdown(report)
    assert str(DAY) in markdown and "late February 2027" in markdown and IR in markdown


def test_future_earnings_announcement_is_supported_by_extracted_issuer_text(monkeypatch):
    from evals import m8c1

    monkeypatch.setitem(m8c1.QUESTIONS, "official", ("When is Orchid's next earnings call?", "Orchid"))
    monkeypatch.setattr(m8c1, "OFFICIAL", row(
        ORCHID, "Orchid Investor Relations Earnings Call", "Orchid will host its earnings call on February 26, 2027.",
    ))
    run, report, _ = run_case("official", EXPANDED)
    assert run.stop_reason is StopReason.GOAL_SATISFIED and report.goal_satisfied
    assert "2027-02-26" in report.executive_summary and "2026-12-02" not in report.executive_summary
    assert cited_urls(report, report.supported_findings[0]) == {ORCHID}


def test_issuer_meeting_beats_a_conflicting_estimate_and_is_extracted_first():
    run, report, session = run_case("conflict", EXPANDED)
    assert session.requests[1][1]["urls"] == [ORCHID, ORCHID_ESTIMATE]
    assert run.steps[1].correction_category == "event_extraction_priority"
    assert run.quality.goal_satisfied and run.statistics.planning_steps == 2
    official, estimate = report.supported_findings
    assert cited_urls(report, official) == {ORCHID} and "2027-03-18" in official.statement
    assert cited_urls(report, estimate) == {ORCHID_ESTIMATE} and "Unofficial estimate" in estimate.statement
    assert report.executive_finding_id == official.finding_id


def test_estimates_disagree_and_an_irrelevant_issuer_source_cannot_displace_them():
    run, report, session = run_case("estimates", EXPANDED)
    assert session.requests[1][1]["urls"] == [ORCHID_ESTIMATE, "https://financial-news.example.com/orchid"]
    assert run.quality.status is QualityStatus.PARTIAL and not report.goal_satisfied
    assert len(report.supported_findings) == 2
    assert any("estimates disagree" in question for question in report.open_questions)


def test_yearless_replay_remains_a_lead_and_does_not_count_as_partial_support():
    run, report, _ = run_case("ambiguous", EXPANDED)
    assert not report.supported_findings and not report.goal_satisfied
    assert run.quality.status is QualityStatus.INSUFFICIENT
    assert any(ORCHID_OLD in cited_urls(report, item) for item in report.research_leads)
    assert any("unambiguous future calendar date" in gap for gap in report.open_questions)


@pytest.mark.parametrize(("title", "excerpt", "expected"), [
    ("Orchid meeting", "Orchid held its shareholder meeting on March 18, 2026.", EventDateStatus.HISTORICAL),
    ("Orchid fiscal 2027 meeting", "Orchid will hold its annual shareholder meeting on February 28 at 2 p.m.",
     EventDateStatus.AMBIGUOUS),
    ("Orchid FY2027 meeting", "Orchid held its annual shareholder meeting on October 30, 2026.",
     EventDateStatus.HISTORICAL),
    ("Orchid meeting", "Orchid will hold its annual shareholder meeting on December 9, 2026.",
     EventDateStatus.AMBIGUOUS),
    ("Orchid meeting", "Orchid will hold its annual shareholder meeting on 2027-03-18. The notice was published on December 3, 2026.",
     EventDateStatus.CONFIRMED),
    ("Orchid meeting", "Orchid will not hold its annual shareholder meeting on March 18, 2027.",
     EventDateStatus.AMBIGUOUS),
    ("Orchid meeting", "Orchid will hold its annual shareholder meeting on 03/04/2027.",
     EventDateStatus.AMBIGUOUS),
    ("Orchid meeting", "Orchid will hold its annual shareholder meeting on March 18, 2027. "
     "Orchid will hold its annual shareholder meeting on April 7, 2027.", EventDateStatus.AMBIGUOUS),
])
def test_event_date_policy(title, excerpt, expected):
    question = "When is Orchid's next annual shareholder meeting?"
    goal = ResearchGoal(query=question, objective=question, company="Orchid", event_reference_date=DAY)
    timing = schedule_timing(goal, title, excerpt, primary=True, mentions_subject=lambda text: "Orchid" in text)
    assert timing.status is expected
    if expected is EventDateStatus.CONFIRMED:
        assert timing.start == timing.end == date(2027, 3, 18)
    else:
        assert timing.start is None


def test_third_party_host_with_an_issuer_name_and_ir_path_cannot_confirm(monkeypatch):
    from evals import m8c1

    counterfeit = "https://orchid.com.investor-calendar.example.com/investors/annual-meeting"
    monkeypatch.setattr(m8c1, "ORCHID", counterfeit)
    monkeypatch.setattr(m8c1, "OFFICIAL", {**m8c1.OFFICIAL, "url": counterfeit, "publisher": "Orchid"})
    run, report, _ = run_case("official", EXPANDED)
    assert not report.goal_satisfied and not report.supported_findings
    assert not any(record.issuer_candidate for group in run.quality.sources for record in group.web_sources)


def test_requested_calendar_period_limits_the_event_date():
    question = "When is Orchid's next annual shareholder meeting in March 2027?"
    goal = ResearchGoal(query=question, objective=question, company="Orchid", event_reference_date=DAY)
    timing = schedule_timing(
        goal, "Orchid meeting", "Orchid will hold its annual shareholder meeting on April 7, 2027.",
        primary=True, mentions_subject=lambda text: "Orchid" in text,
    )
    assert timing.status is EventDateStatus.AMBIGUOUS and timing.start is None


def test_market_early_stop_and_complex_sixth_step_with_explicit_override():
    market, _, _ = run_case("market", EXPANDED)
    assert market.stop_reason is StopReason.GOAL_SATISFIED and market.statistics.planning_steps == 1
    original, _, _ = run_case("complex", OLD_LIMITS)
    expanded, report, _ = run_case("complex", EXPANDED)
    assert original.statistics.limits == OLD_LIMITS
    assert original.stop_reason is StopReason.BUDGET_EXHAUSTED and not original.quality.goal_satisfied
    assert original.quality.status is QualityStatus.INSUFFICIENT
    assert expanded.stop_reason is StopReason.GOAL_SATISFIED and expanded.statistics.planning_steps == 6
    assert sum(step.duplicate for step in expanded.steps) == 1
    assert expanded.statistics.web_usage.reserved_credits == 5
    assert cited_urls(report, report.supported_findings[0]) == {ORCHID}


def test_duplicate_proposals_remain_bounded():
    run, _, session = run_case("duplicate", EXPANDED)
    assert run.stop_reason is StopReason.REPEATED_ACTION and len(session.requests) == 1
    assert sum(step.duplicate for step in run.steps) == 2 and run.statistics.planning_steps == 3


def test_duplicate_search_recovers_by_inspecting_an_unexamined_schedule_lead():
    class RepeatedSearch(FixturePlanner):
        def proposal(self):
            if self.step == 2:
                return self._duplicate()
            return super().proposal()

        def _duplicate(self):
            self.step = 1
            proposal = self.proposal()
            self.step = 2
            return proposal

    run, report, session = run_case("nvidia", EXPANDED, RepeatedSearch("nvidia"))
    assert run.steps[1].correction_category == "event_duplicate_recovery"
    assert session.requests[1][0].endswith("/extract")
    assert session.requests[1][1]["urls"] == [ESTIMATE]
    assert any(cited_urls(report, finding) == {ESTIMATE} for finding in report.supported_findings)


def test_selected_defaults_preserve_web_caps_and_deadlines():
    limits = ResearchLimits()
    assert limits == EXPANDED
    settings = WebSearchSettings()
    assert (settings.max_search_calls, settings.max_extract_urls, settings.max_credits, settings.max_monthly_credits) == (
        3, 5, 5, 1000,
    )
    now = [0.0]
    budget = RunBudget(limits, clock=lambda: now[0])
    monthly_requests = []
    for _ in range(3):
        budget.reserve_web_request("web_search", 0, 1, settings, lambda credits: not monthly_requests.append(credits))
    assert not budget.web_available("web_search", 1, settings)
    budget.reserve_web_request("web_extract", 5, 1, settings, lambda credits: not monthly_requests.append(credits))
    assert not budget.web_available("web_extract", 1, settings, urls=1)
    with pytest.raises(WebProviderError):
        budget.reserve_web_request("web_extract", 1, 1, settings, None)
    assert monthly_requests == [1, 1, 1, 1]
    now[0] = limits.runtime_seconds
    with pytest.raises(DeadlineExceeded):
        budget.reserve_llm_request()


def test_pre_cancelled_run_uses_defaults_and_does_not_start_a_model_request():
    control = RunControl()
    control.cancelled.set()
    run = ResearchRunner(FixturePlanner("market"), ToolRegistry()).run("What was GOOGL's return?", control=control)
    assert run.stop_reason is StopReason.CANCELLED
    assert run.statistics.limits == EXPANDED and run.statistics.llm_requests == 0 and not run.steps
