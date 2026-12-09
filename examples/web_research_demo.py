"""Run the existing AlphaScope research pipeline with web evidence."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evals.cases import END, START
from evals.web_cases import CASES, replay_web_case
from examples.autonomous_research_demo import build_tools
from financial_research_agent.agent.budget import ResearchLimits
from financial_research_agent.agent.report import build_research_report, render_report_markdown
from financial_research_agent.agent.report_export import export_research_report
from financial_research_agent.agent.runner import ResearchRunner
from financial_research_agent.config import load_llm_settings, open_llm_provider
from financial_research_agent.tools import ToolName


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticker", default="GOOGL")
    parser.add_argument("--benchmark", default="QQQ")
    parser.add_argument("--start", type=date.fromisoformat, default=START)
    parser.add_argument("--end", type=date.fromisoformat, default=END)
    parser.add_argument("--as-of", type=date.fromisoformat)
    parser.add_argument("--question", help="Use this focused public question in live mode.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fixture", choices=CASES, help="Run an offline scenario. Defaults to D.")
    mode.add_argument("--live", action="store_true", help="Use configured free-only Tavily and local Ollama.")
    parser.add_argument("--json", action="store_true", help="Show the metadata-only validation trace.")
    parser.add_argument("--report", action="store_true", help="Print the deterministic M6 Markdown report.")
    parser.add_argument("--save-report", action="store_true", help="Save a report under the ignored outputs directory.")
    args = parser.parse_args(argv)
    if args.start >= args.end:
        parser.error("choose a start date before the end date")
    if args.report and args.json:
        parser.error("choose either --report or --json")
    if args.live:
        tools = build_tools("live-market")
        if tools.web is None:
            parser.error("live web research requires enabled Tavily, a local API key, and verified free-only access")
        question = args.question or (
            f"Why did {args.ticker.upper()} underperform {args.benchmark.upper()} from {args.start} to {args.end}?"
        )
        with open_llm_provider(load_llm_settings()) as provider:
            run = ResearchRunner(provider, tools).run(
                question, ResearchLimits(max_steps=6, max_tool_calls=5, max_llm_requests=9),
                as_of_date=args.as_of,
            )
    else:
        if (args.question or args.as_of or args.ticker.upper() != "GOOGL" or args.benchmark.upper() != "QQQ"):
            parser.error("offline fixtures supply their own question, GOOGL/QQQ scope, and cutoff")
        run, _, _ = replay_web_case(args.fixture or "D", start=args.start, end=args.end)
    report = build_research_report(run)
    if args.save_report:
        output = Path(__file__).resolve().parents[1] / "outputs" / "web-research"
        destination = export_research_report(report, output, format="md")
        print(f"Report saved to {destination}", file=sys.stderr)
    if args.report:
        print(render_report_markdown(report), end="")
        return 0
    records = [record for coverage in report.coverage for record in coverage.web_sources]
    usage = run.statistics.web_usage
    queries = [action.arguments for action in run.state.completed_actions if action.tool_name == ToolName.WEB_SEARCH]
    if args.json:
        print(json.dumps({
            "mode": "live" if args.live else "offline fixture", "question": report.question,
            "queries": queries, "sources": [record.model_dump(mode="json") for record in records],
            "evidence_ids": [item.evidence_id for item in run.state.evidence],
            "statistics": run.statistics.model_dump(mode="json"), "steps": [step.model_dump(mode="json") for step in run.steps],
            "limitations": report.open_questions, "status": run.stop_reason,
        }, indent=2, ensure_ascii=True))
        return 0
    print(("Live" if args.live else "Offline fixture") + f" | {report.question}")
    for request in queries:
        print(f"Search: {request['query']} | {request['start_date']} to {request['end_date']}")
    for record in records:
        day = record.publication.day if record.publication else "unknown date"
        print(f"{record.stage} | {record.title} | {record.publisher or record.domain} | {day} | "
              f"{record.source_class} | {record.content_status} | {record.url}")
    print("Evidence IDs: " + (", ".join(item.evidence_id for item in run.state.evidence) or "none"))
    print(f"Credits reserved {usage.reserved_credits}; provider-reported {usage.reported_credits}; "
          f"LLM requests {run.statistics.llm_requests}")
    print(f"Status: {run.stop_reason}")
    for gap in report.open_questions:
        print(f"Open: {gap}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
