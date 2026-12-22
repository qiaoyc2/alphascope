"""Offline company-event and planning-budget comparisons with optional loopback inference."""

from __future__ import annotations

import argparse
import json
from contextlib import nullcontext
from datetime import date, datetime, timezone

from evals.cases import _plan, scripted_result
from evals.web_cases import FixtureResponse
from examples.autonomous_research_demo import FixturePrices
from financial_research_agent.agent.budget import ResearchLimits
from financial_research_agent.agent.dispatch import ToolRegistry
from financial_research_agent.agent.report import build_research_report, validate_research_report
from financial_research_agent.agent.runner import ResearchRunner
from financial_research_agent.config import LLMSettings, WebSearchSettings, open_llm_provider
from financial_research_agent.execution import RunControl
from financial_research_agent.models import ObservationProvenance
from financial_research_agent.providers.tavily import TavilyProvider
from financial_research_agent.providers.web_search import source_id
from financial_research_agent.tools import ToolName
from financial_research_agent.tools.market_data import MarketDataTool
from financial_research_agent.tools.web_search import WebResearchTool


DAY = date(2026, 12, 9)
OLD_LIMITS = ResearchLimits(max_steps=5, max_tool_calls=5, max_llm_requests=8, runtime_seconds=180)
EXPANDED = ResearchLimits(max_steps=8, max_tool_calls=8, max_llm_requests=12, runtime_seconds=240)
EXPERIMENT = ResearchLimits(max_steps=16, max_tool_calls=16, max_llm_requests=24, runtime_seconds=480)
IR = "https://investor.nvidia.com/news/quarterly-results"
ESTIMATE = "https://financial-calendar.example.com/nvidia"
OLD_CALL = "https://financial-news.example.com/nvidia-2026"
ORCHID = "https://investors.orchid.com/events/annual-meeting"
ORCHID_OLD = "https://investors.orchid.com/events/past-meeting"
ORCHID_ESTIMATE = "https://financial-calendar.example.com/orchid"
ORCHID_OTHER = "https://financial-news.example.com/orchid"
ORCHID_CONTACT = "https://investors.orchid.com/contact"
SUMMIT = "https://ir.linden.com/events/strategy"
ARCHIVE = "https://ir.linden.com/events/archive"
CANCELLED = "https://investors.cedar.com/events/calls"
QUESTIONS = {
    "summit": ("When is Linden's next investor day?", "Linden"),
    "withdrawn": ("When is Cedar's next earnings call?", "Cedar"),
    "market": ("What was the adjusted closing price return for GOOGL from 2026-11-09 to 2026-12-08?", "Alphabet"),
    "nvidia": ("When is NVIDIA's next earnings call?", "NVIDIA"),
    "official": ("When is Orchid's next annual shareholder meeting?", "Orchid"),
    "ambiguous": ("When is Orchid's next annual shareholder meeting?", "Orchid"),
    "conflict": ("When is Orchid's next annual shareholder meeting?", "Orchid"),
    "estimates": ("When is Orchid's next annual shareholder meeting?", "Orchid"),
    "complex": ("When is Orchid's next annual shareholder meeting?", "Orchid"),
    "duplicate": ("When is Orchid's next annual shareholder meeting?", "Orchid"),
}


def row(url: str, title: str, content: str, day: str = "2026-12-02", *, excerpt: str | None = None) -> dict:
    return {"url": url, "title": title, "content": content, "published_date": day,
            "raw_content": content if excerpt is None else excerpt}


NVIDIA_IR = row(IR, "NVIDIA Announces Third Quarter Fiscal 2027 Financial Results",
                "NVIDIA held its earnings call on November 17, 2026. NVIDIA will hold its fourth quarter fiscal 2027 earnings call.",
                "2026-11-17")
NVIDIA_ESTIMATE = row(ESTIMATE, "NVIDIA Earnings Date and Call Schedule",
                      "NVIDIA's next earnings report is expected in late February 2027. The date is an unofficial estimate.")
NVIDIA_OLD = row(OLD_CALL, "NVIDIA to host Q4 fiscal 2026 earnings call on February 25",
                 "NVIDIA will hold a conference call on February 25 at 2 p.m. for fiscal 2026.", "2026-01-28")
OFFICIAL = row(ORCHID, "Orchid Investor Relations — Annual Shareholder Meeting",
               "Orchid will hold its annual shareholder meeting on March 18, 2027.")
AMBIGUOUS = row(ORCHID_OLD, "Orchid Investor Relations — Annual Shareholder Meeting Replay",
                "Orchid held its annual shareholder meeting on March 18. Fiscal year 2027 results were discussed.",
                "2026-03-19")
THIRD_PARTY = row(ORCHID_ESTIMATE, "Orchid Annual Shareholder Meeting Estimate",
                  "Orchid's next annual shareholder meeting is estimated to be March 25, 2027.")
OTHER_ESTIMATE = row(ORCHID_OTHER, "Orchid Annual Shareholder Meeting Forecast",
                     "Orchid's next annual shareholder meeting is projected for April 7, 2027.")
CONTACT = row(ORCHID_CONTACT, "Orchid Investor Relations Contact",
              "Orchid published contact details for its investor relations team.")


class FixtureSession:
    def __init__(self, case: str):
        self.case = case
        self.requests = []
        self.seen = {}

    def post(self, url, *, json, **_options):
        self.requests.append((url, json))
        if url == "https://api.tavily.com/search":
            count = sum(path.endswith("/search") for path, _ in self.requests)
            if self.case == "nvidia":
                results = [NVIDIA_ESTIMATE, NVIDIA_OLD] if count == 1 else [NVIDIA_IR, NVIDIA_ESTIMATE]
            elif self.case == "complex":
                results = [[AMBIGUOUS], [], [OFFICIAL]][min(count, 3) - 1]
            else:
                results = {
                    "summit": [
                        row(ARCHIVE, "Linden Investor Day Replay", "Linden held its investor day on May 14, 2026."),
                        row(SUMMIT, "Linden Investor Day", "Linden will host its investor day on 14 May 2027."),
                    ],
                    "withdrawn": [row(CANCELLED, "Cedar Earnings Call Notice",
                                      "Cedar cancelled its earnings call scheduled for January 20, 2027.")],
                    "official": [OFFICIAL], "ambiguous": [AMBIGUOUS], "conflict": [THIRD_PARTY, OFFICIAL],
                    "estimates": [CONTACT, THIRD_PARTY, OTHER_ESTIMATE], "duplicate": [],
                }[self.case]
            self.seen.update((item["url"], item) for item in results)
        elif url == "https://api.tavily.com/extract":
            results = [self.seen[item] for item in json["urls"]]
            return FixtureResponse({"results": results, "failed_results": [], "usage": {"credits": 1}})
        else:
            raise AssertionError("Unexpected destination in fixture transport")
        return FixtureResponse({"results": results, "usage": {"credits": 1}})


class FixturePlanner:
    def __init__(self, case: str):
        self.case = case
        self.step = 0

    def generate(self, _prompt, schema):
        question, company = QUESTIONS[self.case]
        if schema.__name__ == "GoalDraft":
            market = self.case == "market"
            payload = dict(objective=question, research_type="price_comparison" if market else "other",
                           company=company, ticker="GOOGL" if market else None,
                           benchmark=None, temporal_expression=None, start_date=None, end_date=None,
                           price_premise=None, clarification=None)
        else:
            self.step += 1
            payload = self.proposal()
        return scripted_result(payload, schema)

    def proposal(self):
        case, step = self.case, self.step
        question, _ = QUESTIONS[case]
        if case == "market":
            return _plan("market_data", dict(ticker="GOOGL", start_date="2026-11-09", end_date="2026-12-08"))
        if step == 1 or case == "duplicate" or (case == "complex" and step == 3):
            return _plan("web_search", {"query": question})
        if case == "nvidia":
            if step == 2:
                return self.extract(ESTIMATE, OLD_CALL)
            if step == 3:
                return _plan("web_search", {"query": "NVIDIA investor relations upcoming earnings call"})
            if step == 4:
                return self.extract(IR)
        if case == "complex":
            if step in (2, 6):
                return self.extract({2: ORCHID_OLD, 6: ORCHID}[step])
            if step in (4, 5):
                return _plan("web_search", {"query": {4: "Orchid AGM scheduling outlook",
                                                      5: "Orchid investor relations proxy webcast calendar"}[step]})
        if step == 2:
            return self.extract(*{
                "summit": (ARCHIVE, SUMMIT), "withdrawn": (CANCELLED,),
                "official": (ORCHID,), "ambiguous": (ORCHID_OLD,), "conflict": (ORCHID_ESTIMATE,),
                "estimates": (ORCHID_ESTIMATE, ORCHID_OTHER),
            }[case])
        return _plan(arguments={}, gap="A confirmed date needs an issuer schedule.")

    @staticmethod
    def extract(*urls):
        return _plan("web_extract", {"source_ids": [source_id(url) for url in urls]})


def run_case(case, limits, model=None, *, control=None, observer=None):
    question, _ = QUESTIONS[case]
    settings = WebSearchSettings(enabled=True, free_only_verified=True, api_key="offline-fixture")
    session = FixtureSession(case)
    adapter = TavilyProvider(settings, session=session, resolve_public=lambda _: True,
                             clock=lambda: datetime.combine(DAY, datetime.min.time(), timezone.utc))
    tools = ToolRegistry(market_data=MarketDataTool(FixturePrices(ending_price=106)),
                         web=WebResearchTool(adapter, settings),
                         provenance={tool: ObservationProvenance.SIMULATED_FIXTURE for tool in ToolName})
    run = ResearchRunner(model or FixturePlanner(case), tools).run(
        question, limits, today=DAY, control=control, observer=observer,
    )
    report = build_research_report(run)
    validate_research_report(report, run)
    return run, report, session


def metrics(case, limits, model):
    control = RunControl()
    try:
        run, report, session = run_case(case, limits, model, control=control)
    finally:
        control.drain()
    stats = run.statistics
    monitor = getattr(model, "monitor", None)
    return {
        "token_guard": ({"attempts": monitor.attempts, "blocked": monitor.blocked,
                         "last_plan": monitor.planned} if monitor else None),
        "case": case, "limits": limits.model_dump(), "satisfied": run.quality.goal_satisfied,
        "quality": run.quality.status, "stop_detail": run.stop_detail, "stop": run.stop_reason, "summary": report.executive_summary,
        "citations": [[str(c.url) for c in report.citations if c.number in finding.citation_numbers]
                      for finding in report.supported_findings],
        "report_findings": [finding.statement for finding in report.supported_findings],
        "evidence_links": [finding.evidence_ids for finding in run.quality.supported_findings],
        "inspected": [r.url for group in run.quality.sources for r in group.web_sources if r.stage == "extraction"],
        "findings": [item.statement for item in run.quality.supported_findings], "gaps": run.quality.gaps,
        "steps": [step.model_dump(mode="json", exclude={"llm_performance"}) for step in run.steps],
        "actions": [{"tool": action.tool_name, "arguments": action.arguments} for action in run.state.completed_actions],
        "simulated_requests": [{"kind": url.rsplit("/", 1)[-1], "request": request}
                               for url, request in session.requests],
        "usage": stats.model_dump(mode="json"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", choices=("old", "expanded", "both", "experiment", "corrected"), default="both")
    parser.add_argument("--model", choices=("scripted", "local"), default="scripted")
    parser.add_argument("--case", choices=QUESTIONS, action="append")
    args = parser.parse_args()
    budgets = {"old": [OLD_LIMITS], "expanded": [EXPANDED], "both": [OLD_LIMITS, EXPANDED],
               "experiment": [EXPERIMENT], "corrected": [OLD_LIMITS, EXPANDED, EXPERIMENT]}[args.budget]
    for limits in budgets:
        for case in args.case or QUESTIONS:
            if args.model == "scripted":
                context = nullcontext(None)
            elif limits == EXPERIMENT:
                from evals.m8c1_tokens import TokenMonitor
                from financial_research_agent.providers.ollama import OllamaProvider

                context = OllamaProvider(LLMSettings(), monitor=TokenMonitor())
            else:
                context = open_llm_provider(LLMSettings())
            with context as model:
                print(json.dumps(metrics(case, limits, model), ensure_ascii=True), flush=True)


if __name__ == "__main__":
    main()
