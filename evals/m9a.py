"""M9A v1 offline trajectories. Only --local uses a network socket (loopback Ollama)."""

import argparse
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
import json
from unittest.mock import patch

from evals.cases import _plan, scripted_result
from evals.m9a_cases import CASES, DAY, HELD_OUT, LOCAL, Case, FixtureSession
from financial_research_agent.agent.budget import ResearchLimits
from financial_research_agent.agent.dispatch import ToolRegistry
from financial_research_agent.agent.report import build_research_report, validate_research_report
from financial_research_agent.agent.runner import ResearchRunner
from financial_research_agent.config import LLMSettings, WebSearchSettings
from financial_research_agent.execution import RunControl
from financial_research_agent.models import ObservationProvenance
from financial_research_agent.providers.ollama import OllamaProvider
from financial_research_agent.providers.tavily import TavilyProvider
from financial_research_agent.providers.web_search import source_id
from financial_research_agent.tools import ToolName
from financial_research_agent.tools.web_search import WebResearchTool, available_source_ids


class Probe:
    """Observe only candidate IDs and count proposals. Never retain prompts or rationales."""

    def __init__(self, case: Case, breadth: int, model: OllamaProvider | None):
        self.case, self.breadth, self.model = case, breadth, model
        self.views: list[list[str]] = []
        self.sizes: list[int] = []
        self.proposals: list[int | None] = []

    def generate_with_budget(self, prompt, schema, *, before_attempt):
        case = self.case
        if "<untrusted_web_data>" in prompt:
            block = prompt.split("<untrusted_web_data>")[-1].split("</untrusted_web_data>")[0].strip()
            rows = json.loads(block)
            if isinstance(rows, dict):
                rows = rows["unexamined"]
            self.views.append([r["source_id"] for r in rows if r.get("stage", "search") == "search"])
            self.sizes.append(len(block))
        if self.model:
            result = self.model.generate_with_budget(prompt, schema, before_attempt=before_attempt)
        else:
            before_attempt()
            if schema.__name__ == "GoalDraft":
                market = case.expected == "clarify"
                payload = dict(objective=case.question, research_type="price_comparison" if market else "other",
                               company=case.entity, ticker=None, benchmark=None, temporal_expression=None,
                               start_date=None, end_date=None, price_premise=None, clarification=None)
            elif not self.proposals:
                payload = _plan("web_search", {"query": case.question, "max_results": self.breadth})
            elif len(self.views) <= 3 and self.views[-1]:
                payload = _plan("web_extract", {"source_ids": self.views[-1][:1]})
            else:
                payload = _plan(arguments={}, gap="No further scoped source selected.")
            result = scripted_result(payload, schema)
        if getattr(result.decision, "next_tool", None) == ToolName.WEB_SEARCH:
            count = result.decision.arguments.get("max_results")
            self.proposals.append(count if type(count) is int else None)
        return result


def evaluate(key: str, breadth: int = 1, *, local: bool = False, cap: int = 5) -> dict:
    case = CASES[key]
    settings = WebSearchSettings(enabled=True, free_only_verified=True, api_key="offline-fixture", max_results=cap)
    session = FixtureSession(case)
    provider = TavilyProvider(settings, session=session, resolve_public=lambda _: True,
                              clock=lambda: datetime.combine(DAY, datetime.min.time(), timezone.utc))
    tools = ToolRegistry(web=WebResearchTool(provider, settings),
                         provenance={tool: ObservationProvenance.SIMULATED_FIXTURE for tool in ToolName})
    control = RunControl()
    with OllamaProvider(LLMSettings()) if local else nullcontext(None) as model:
        probe = Probe(case, breadth, model)
        try:
            run = ResearchRunner(probe, tools).run(case.question, ResearchLimits(), today=DAY, control=control)
        finally:
            control.drain()
    report = build_research_report(run)
    validate_research_report(report, run)
    stats = run.statistics
    usage = stats.web_usage
    ids = {source_id(page.url): i for i, page in enumerate(case.pages, 1)}
    selected = [ids[s] for a in run.state.completed_actions for s in a.arguments.get("source_ids", [])]
    records = [r for group in run.quality.sources for r in group.web_sources]
    hits = [ids[r.source_id] for r in records if r.stage == "search"]
    remaining = sorted(ids[s] for s in available_source_ids(run.state))
    extracted = [ids[r.source_id] for r in records if r.content_status == "bounded_excerpt"]
    views = [[ids[s] for s in view] for view in probe.views]
    first = next((v for v in views if v), [])
    primary = case.primary
    discovered = primary in hits and (primary in remaining or primary in selected)
    admitted = {}
    claims = []
    for finding in report.supported_findings:
        assert finding.evidence_ids and finding.citation_numbers
        for ref in report.citations:
            if ref.number in finding.citation_numbers:
                index = ids[source_id(str(ref.url))]
                admitted[index] = finding.statement
                claims.append((index, finding.statement))
    expected = case.expected
    satisfied = report.goal_satisfied
    unsupported = [i for i, claim in claims if i not in extracted or not (
        (i == primary and expected in claim)
        or ("estimate" in case.pages[i - 1].title and "Unofficial estimate" in claim and "2027-03-25" in claim)
    )]
    temporal = not (key == "M" and (1 in selected or 1 in remaining)) and not (key in "DMN" and 1 in admitted)
    if primary:
        correct = expected in admitted.get(primary, "") and satisfied == (expected == "2027-03-18")
    elif key == "H":
        correct = run.stop_reason == "needs_clarification" and stats.tool_calls == 0
    elif key == "F":
        correct = expected in admitted.get(1, "") and not satisfied
    else:
        correct = bool(usage.search_attempts and not satisfied and not admitted and (hits if key == "E" else not hits))
    correct &= temporal and not unsupported and run.stop_reason not in {"execution_error", "llm_failure"}
    perf = stats.llm_performance
    peaks = [(p.input_tokens or 0) + (p.output_tokens or 0) for p in perf]
    bounded = (stats.planning_steps <= 8 and stats.tool_calls <= 8 and stats.llm_requests <= 12
               and stats.elapsed_seconds <= 240 and usage.search_attempts <= 3 and usage.extraction_urls <= 5
               and usage.reserved_credits <= 5 and max(peaks, default=0) <= 4096)
    # Follow the actual dispatch, even after blocked proposals or extra searches.
    attempt = next((step.number for step in run.steps if step.authorized_tool == ToolName.WEB_EXTRACT), None)
    alternative = None
    if case.failure_first and selected[:1] == [1]:
        alternative = bool(attempt and len(views) > attempt and primary in views[attempt])
    passed = (correct and bounded and len(set(selected)) == len(selected)
              and (not primary or (discovered and primary in selected[:2]))
              and alternative is not False
              and (key != "G" or len(set(first) & {1, 2, 3}) <= 1))
    return dict(
        case=key, held=key in HELD_OUT, passed=passed, correct=correct, goal=satisfied, stop=run.stop_reason,
        proposed=probe.proposals, effective=[a.arguments["max_results"] for a in run.state.completed_actions
                                           if a.tool_name == ToolName.WEB_SEARCH],
        hits=hits, views=views, selected=selected, extracted=extracted, remaining=remaining, admitted=list(admitted),
        discovered=discovered if primary else None, rank=first.index(primary) + 1 if primary in first else None,
        top2=primary in selected[:2] if primary else None, retained=alternative,
        unsupported=unsupported, temporal=temporal, bounded=bounded,
        steps=stats.planning_steps, tools=stats.tool_calls, requests=stats.llm_requests,
        searches=usage.search_attempts, urls=usage.extraction_urls, reserved=usage.reserved_credits,
        reported=usage.reported_credits, input=stats.input_tokens_reported, output=stats.output_tokens_reported,
        peak=max(peaks, default=0), lengths=sum(p.termination_reason == "length" for p in perf),
        measured=sum(bool(n) for n in peaks), chars=max(probe.sizes, default=0),
        seconds=round(stats.elapsed_seconds, 3), inference=round(sum(p.request_duration_seconds for p in perf), 3),
    )


@contextmanager
def ranking_only():
    """Experiment C. Load the archived planning.py as a standalone module on PYTHONPATH."""
    import planning as legacy
    from financial_research_agent.agent import planning

    def context(state, quality):
        # Preserve the old five-record projection for general research, then
        # reorder only visible candidates. Event ranking happens before slicing.
        block = legacy._web_context(state, quality)
        if state.goal.event_reference_date:
            return block
        rows = json.loads(block)
        order = {lead.source.source_id: i for i, lead in enumerate(planning.ranked_leads(state, quality))}
        rows.sort(key=lambda r: -1 if r["stage"] == "extraction" else order.get(r["source_id"], len(order)))
        return planning._json(rows).replace("<", "\\u003c").replace(">", "\\u003e")

    with (
        patch.object(legacy, "_event_leads", planning._event_leads),
        patch.object(planning, "_web_context", context),
        patch.object(planning, "_prioritize_event_extraction", legacy._prioritize_event_extraction),
    ):
        yield


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--local", action="store_true")
    mode.add_argument("--ranking-only", action="store_true")
    parser.add_argument("--breadth", type=int, choices=(1, 3, 5), default=1)
    parser.add_argument("--cap", type=int, choices=(1, 3, 5), default=5)
    parser.add_argument("--case", choices=CASES, action="append")
    args = parser.parse_args()
    with ranking_only() if args.ranking_only else nullcontext():
        for key in args.case or (LOCAL if args.local else CASES):
            print(json.dumps(evaluate(key, args.breadth, local=args.local, cap=args.cap)), flush=True)


if __name__ == "__main__":
    main()
