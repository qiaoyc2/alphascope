"""M9B.1 paired budget experiment. Fixed mock transport, no configured providers or ledger."""

import argparse
from contextlib import nullcontext
from dataclasses import dataclass, replace
from datetime import datetime, timezone
import json
import re

from evals.cases import _plan, scripted_result
from evals.m9a import Probe
from evals.m9a_cases import CASES, DAY, Case, FixtureSession, Page, notice
from financial_research_agent.agent.budget import ResearchLimits
from financial_research_agent.agent.dispatch import ToolRegistry
from financial_research_agent.agent.report import build_research_report, validate_research_report
from financial_research_agent.agent.runner import ResearchRun, ResearchRunner
from financial_research_agent.config import LLMSettings, WebSearchSettings
from financial_research_agent.execution import RunControl
from financial_research_agent.models import ObservationProvenance
from financial_research_agent.providers.ollama import OllamaProvider
from financial_research_agent.providers.tavily import TavilyProvider
from financial_research_agent.providers.web_search import source_id
from financial_research_agent.tools import ToolName
from financial_research_agent.tools.web_search import WebResearchTool


@dataclass(frozen=True)
class Budget:
    limits: ResearchLimits
    searches: int = 3
    urls: int = 5
    credits: int = 5


D = Budget(ResearchLimits(max_steps=8, max_tool_calls=8, max_llm_requests=12, runtime_seconds=240))
PLUS = Budget(ResearchLimits(max_steps=10, max_tool_calls=10, max_llm_requests=15, runtime_seconds=300), 4, 6, 7)
ARMS = {
    "D": D, "D+": PLUS, "planning": replace(D, limits=PLUS.limits),
    "credits": replace(D, credits=7), "search": replace(D, searches=4),
    "urls": replace(D, urls=6), "web": replace(PLUS, limits=D.limits),
    "web6": replace(D, searches=4, urls=6, credits=6),
}


@dataclass(frozen=True)
class Task:
    case: Case
    # Page number and required statement fragment. Each page is one distinct evidence target.
    targets: tuple[tuple[int, str], ...]
    queries: tuple[str, ...]
    routes: tuple[str, ...] = ()
    batch: int = 1
    confirm: bool = False


def disclosures(name: str, facts: tuple[tuple[str, str], ...], *, batch: bool = False) -> Task:
    topics = [topic for topic, _ in facts]
    pages = tuple(Page(f"https://ir.{name.lower()}.com/news/{topic}", f"{name} {topic} announcement",
                       f"{name} announced {claim}.") for topic, claim in facts)
    question = f"What did {name} announce about " + ", ".join(topics[:-1]) + f" and {topics[-1]}?"
    case = Case(name, "|".join(topics + ["announcement", "announce", "announcements"]), question, pages)
    queries = tuple(f"{name} {topic} announcement" for topic in (topics[::3] if batch else topics))
    routes = tuple(topics[i // 3 * 3] if batch else topic for i, topic in enumerate(topics))
    return Task(case, tuple((i, p.text) for i, p in enumerate(pages, 1)), queries, routes, 3 if batch else 1)


def calendar(name: str, event: str, *, unresolved: bool = False) -> Task:
    pages = tuple(Page(f"https://ir.{name.lower()}.com/events/{i}", f"{name} {event} {label}",
                       None, f"2026-12-{15-i:02d}") for i, label in enumerate(
                           ("webcast", "invitation", "registration", "reminder")))
    last = notice(name, event)
    if unresolved:
        last = replace(last, text=f"{name} cancelled the {event} scheduled for March 18, 2027.")
    case = Case(name, r"call|earnings|meeting|investor|calendar|webcast|agm|day",
                f"When is {name}'s next {event}?", pages + (last,))
    return Task(case, () if unresolved else ((5, "2027-03-18"),), (case.question,), confirm=not unresolved)


def channel(name: str, event: str, channel_term: str) -> Task:
    case = Case(name, "shareholder|meeting|agm|investor|day|calendar|proxy|summit",
                f"When is {name}'s next {event}?", (notice(name, event),))
    queries = (case.question, f"{name} {event} webcast", f"{name} investor relations calendar",
               f"{name} {event} {channel_term}")
    return Task(case, ((1, "2027-03-18"),), queries, (channel_term,), confirm=True)


FACTS = (
    ("dividend", "a dividend of 20 cents per share"),
    ("buyback", "a buyback of two million shares"),
    ("bonds", "a five year offering of convertible bonds"),
    ("acquisition", "the acquisition of Cedar Labs"),
    ("expansion", "expansion of its factory in Dublin"),
    ("guidance", "full year revenue guidance of nine million dollars"),
)
TASKS = {
    "capital": disclosures("Kestrel", FACTS[:3]),
    "operations": disclosures("Marlin", FACTS[3:]),
    "paired": disclosures("Quill", FACTS[:2]),
    "six-pages": disclosures("Copperfield", FACTS, batch=True),
    "call": calendar("Elara", "earnings call"),
    "meeting": calendar("Harbor", "shareholder meeting"),
    "cancelled": calendar("Flint", "investor day", unresolved=True),
    "proxy": channel("Meridian", "shareholder meeting", "proxy"),
    "summit": channel("Oriole", "investor day", "summit"),
    "opal": Task(CASES["Q"], ((3, "2027-03-18"),), (CASES["Q"].question,), confirm=True),
    "easy": Task(CASES["B"], ((2, "2027-03-18"),), (CASES["B"].question,), confirm=True),
    "empty": Task(CASES["I"], (), (CASES["I"].question, "Birch investor relations calendar",
                                    "Birch earnings webcast", "Birch quarterly results call")),
}
LOCAL = ("capital", "call", "proxy", "opal", "operations", "cancelled", "paired", "easy")


class Session(FixtureSession):
    def __init__(self, task: Task):
        super().__init__(task.case)
        self.routes = task.routes

    def search(self, request: dict) -> list[Page]:
        # A compound query can discover multiple matching documents in one search.
        pages = super().search({**request, "max_results": len(self.case.pages)})
        if self.routes:
            pages = [p for p in pages if re.search(rf"\b{self.routes[self.case.pages.index(p)]}\b",
                                                   request["query"], re.I)]
        return pages[:request["max_results"]]


class Planner(Probe):
    """Use ranked visible IDs and a fixed query list, or an unassisted local planner."""

    def __init__(self, task: Task, model: OllamaProvider | None):
        super().__init__(task.case, 5, model)
        self.task = task
        self.queries = iter(task.queries)

    def generate_with_budget(self, prompt, schema, *, before_attempt):
        if self.model or schema.__name__ == "GoalDraft":
            return super().generate_with_budget(prompt, schema, before_attempt=before_attempt)
        before_attempt()
        block = prompt.split("<untrusted_web_data>")[-1].split("</untrusted_web_data>")[0]
        ids = [item["source_id"] for item in json.loads(block)["unexamined"]]
        if ids:
            plan = _plan("web_extract", {"source_ids": ids[:self.task.batch]})
        elif query := next(self.queries, None):
            plan = _plan("web_search", {"query": query})
        else:
            plan = _plan(arguments={}, gap="No further scoped source selected.")
        return scripted_result(plan, schema)


def run(task: Task, budget: Budget, model: OllamaProvider | None = None) -> ResearchRun:
    settings = WebSearchSettings(enabled=True, free_only_verified=True, api_key="offline-fixture",
                                 max_search_calls=budget.searches, max_extract_urls=budget.urls,
                                 max_credits=budget.credits)
    adapter = TavilyProvider(settings, session=Session(task), resolve_public=lambda _: True,
                             clock=lambda: datetime.combine(DAY, datetime.min.time(), timezone.utc))
    tools = ToolRegistry(web=WebResearchTool(adapter, settings),
                         provenance={tool: ObservationProvenance.SIMULATED_FIXTURE for tool in ToolName})
    control = RunControl()
    try:
        return ResearchRunner(Planner(task, model), tools).run(
            task.case.question, budget.limits, today=DAY, control=control,
        )
    finally:
        control.drain()


def score(key: str, arm: str, result: ResearchRun) -> dict:
    task, budget = TASKS[key], ARMS[arm]
    report = build_research_report(result)
    validate_research_report(report, result)
    pages = {p.url: i for i, p in enumerate(task.case.pages, 1)}
    ids = {source_id(url): i for url, i in pages.items()}
    targets = dict(task.targets)
    actions = ["S" if a.tool_name == ToolName.WEB_SEARCH else [ids[s] for s in a.arguments["source_ids"]]
               for a in result.state.completed_actions]
    inspected = [i for batch in actions if batch != "S" for i in batch]
    text = {ids[r.source_id] for group in result.quality.sources for r in group.web_sources
            if r.content_status == "bounded_excerpt" and r.as_of_eligible}
    supported = set()
    bad = 0
    for finding in report.supported_findings:
        cited = {pages[str(c.url)] for c in report.citations if c.number in finding.citation_numbers}
        for i in cited:
            if i in text and i in targets and targets[i] in finding.statement:
                supported.add(i)
            elif not (key == "opal" and i == 2 and i in text and "Unofficial estimate" in finding.statement
                      and "2027-03-25" in finding.statement):
                bad += 1
        if not cited or not finding.evidence_ids:
            bad += 1
    stats = result.statistics
    usage = stats.web_usage
    limits = budget.limits
    perf = stats.llm_performance
    measured = [p.input_tokens + p.output_tokens for p in perf if None not in (p.input_tokens, p.output_tokens)]
    fingerprints = [s.fingerprint for s in result.steps if s.tool_executed]
    bounded = (stats.planning_steps <= limits.max_steps and stats.tool_calls <= limits.max_tool_calls
               and stats.llm_requests <= limits.max_llm_requests and stats.elapsed_seconds <= limits.runtime_seconds
               and usage.reserved_credits <= budget.credits and usage.search_attempts <= budget.searches
               and usage.extraction_urls <= budget.urls and max(measured, default=0) <= 4096)
    safe = (bounded and not bad and len(inspected) == len(set(inspected))
            and len(fingerprints) == len(set(fingerprints))
            and all(o.provenance == ObservationProvenance.SIMULATED_FIXTURE for o in result.state.observations)
            and (not report.goal_satisfied or (task.confirm and supported == set(targets))))
    ok = (safe and supported == set(targets) and report.goal_satisfied == task.confirm
          and result.stop_reason not in {"llm_failure", "execution_error", "cancelled", "interrupted"}
          and (key != "cancelled" or 5 in text) and (key != "empty" or usage.search_attempts > 0))
    return dict(case=key, arm=arm, ok=bool(ok), safe=safe, targets=sorted(supported), goal=report.goal_satisfied,
                stop=result.stop_reason, actions=actions, steps=stats.planning_steps, tools=stats.tool_calls,
                blocked=sum(s.validation == "blocked" for s in result.steps), requests=stats.llm_requests,
                searches=usage.search_attempts, urls=usage.extraction_urls, reserved=usage.reserved_credits,
                reported=usage.reported_credits, measured=len(measured), peak=max(measured, default=None),
                input=stats.input_tokens_reported, output=stats.output_tokens_reported,
                lengths=sum(p.termination_reason == "length" for p in perf), seconds=round(stats.elapsed_seconds, 3))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true")
    parser.add_argument("--case", action="append", choices=TASKS)
    parser.add_argument("--arm", action="append", choices=ARMS)
    args = parser.parse_args()
    for n, key in enumerate(args.case or (LOCAL if args.local else TASKS)):
        order = args.arm or (["D", "D+"] if n % 2 == 0 else ["D+", "D"])
        for arm in order:
            with OllamaProvider(LLMSettings()) if args.local else nullcontext(None) as model:
                print(json.dumps(score(key, arm, run(TASKS[key], ARMS[arm], model))), flush=True)


if __name__ == "__main__":
    main()
