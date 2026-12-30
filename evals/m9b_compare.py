"""Replay scripted M9B ablations or aggregate an emitted JSONL cohort."""

import argparse
from collections import Counter
from contextlib import ExitStack
import json
import sys
from unittest.mock import patch

from evals.m9b import run_trial, score
from evals.m9b_cases import CASES, REFINE, REJECTED, RETAINED
from financial_research_agent.tools import ToolName


def _legacy(state, quality, execution, tool, arguments, duplicate):
    from financial_research_agent.agent.planning import _event_search_recovery

    if tool == ToolName.WEB_SEARCH and duplicate and state.goal.event_reference_date:
        choice = _event_search_recovery(state, quality, execution)
        if choice:
            return (*choice, "event_duplicate_recovery", "Replaced an equivalent search with a distinct schedule lookup.")
    return None


def intermediate(stage: str) -> None:
    from financial_research_agent.agent import planning, runner

    with ExitStack() as stack:
        stack.enter_context(patch.object(runner, "reviewed_document", return_value=False))
        if stage == "B":
            stack.enter_context(patch.object(planning, "_web_alternative", _legacy))
        else:
            stack.enter_context(patch.object(planning, "refinement", return_value=None))
        for key, trial in CASES.items():
            print(json.dumps(score(key, *run_trial(trial))), flush=True)


def summarize(rows: list[dict]) -> dict:
    if not rows or len({r["case"] for r in rows}) != len(rows):
        raise ValueError("Supply one complete attempt per case. Summarize repeats separately.")
    totals = {field: sum(r[field] or 0 for r in rows) for field in (
        "passed", "correct", "goal", "safe", "blocked", "wasted", "steps", "tools", "requests",
        "searches", "urls", "reserved", "reported", "measured", "input", "output", "lengths", "seconds",
    )}
    totals["seconds"] = round(totals["seconds"], 3)
    totals.update(
        runs=len(rows), held=sum(r["held"] for r in rows),
        held_pass=sum(r["held"] and r["passed"] for r in rows),
        missed=[r["case"] for r in rows if not r["passed"]],
        peak=max(r["peak"] for r in rows),
        with_text=sum(bool(r["text"]) for r in rows),
        with_support=sum(bool(r["admitted"]) for r in rows),
        cited_pages=sum(len(r["admitted"]) for r in rows),
        qualified=sum(bool(r["admitted"]) and r["correct"] and not r["goal"] for r in rows),
        stops=dict(Counter(r["stop"] for r in rows)),
        corrections=dict(Counter(code for r in rows for code in r["corrections"])),
    )
    # Only the full scripted cohort has guaranteed challenge exposures.
    if {r["case"] for r in rows} == set(CASES):
        for keys, metric in ((RETAINED, "retained_use"), (REFINE, "refined"), (REJECTED, "recovered")):
            totals[metric] = [sum(bool(r[metric]) for r in rows if r["case"] in keys), len(keys)]
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=["B", "C"], help="emit an intermediate scripted cohort")
    args = parser.parse_args()
    if args.stage:
        intermediate(args.stage)
    else:
        print(json.dumps(summarize([json.loads(line) for line in sys.stdin]), indent=2))
