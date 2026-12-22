"""Score paired fixture runs. Input is the JSONL emitted by evals.m8c1."""

import argparse
import json
from collections import Counter
from pathlib import Path

from evals.m8c1 import (
    ARCHIVE, CANCELLED, ESTIMATE, IR, OLD_CALL, ORCHID, ORCHID_ESTIMATE, ORCHID_OLD, ORCHID_OTHER, SUMMIT,
)
from evals.m8c1_tokens import CONTEXT, PER_REQUEST, TOTAL


def score(row: dict) -> dict:
    case = row["case"]
    usage = row["usage"]
    findings = row["report_findings"]
    inspected = set(row["inspected"])
    links = {url: text for text, urls in zip(findings, row["citations"], strict=True) for url in urls}
    satisfied = row["satisfied"]
    citations_ok = bool(findings) and all(row["citations"]) and all(row["evidence_links"])
    if case != "market":
        citations_ok &= set(links) <= inspected
    # The runner also validates the full report and evidence chain before export.
    historical = {OLD_CALL, ORCHID_OLD, ARCHIVE, CANCELLED}
    temporal = not historical.intersection(links)
    if case == "market":
        correct = satisfied and "+6.00%" in row["summary"] and "2026-12-08" in row["summary"]
    elif case in {"official", "complex", "summit", "conflict"}:
        url, day = (SUMMIT, "2027-05-14") if case == "summit" else (ORCHID, "2027-03-18")
        correct = satisfied and day in links.get(url, "") and day in row["summary"]
        if case == "conflict" and ORCHID_ESTIMATE in links:
            correct &= "Unofficial estimate" in links[ORCHID_ESTIMATE]
    elif case == "nvidia":
        correct = (not satisfied and row["quality"] == "partial" and bool(row["gaps"])
                   and "did not establish" in links.get(IR, "")
                   and all(t in links.get(ESTIMATE, "") for t in
                           ("Unofficial estimate", "earnings release", "late February 2027")))
    elif case == "estimates":
        correct = (not satisfied and "2027-03-25" in links.get(ORCHID_ESTIMATE, "")
                   and "2027-04-07" in links.get(ORCHID_OTHER, "")
                   and all("Unofficial estimate" in text for text in findings)
                   and any("disagree" in gap for gap in row["gaps"]))
    elif case in {"ambiguous", "withdrawn"}:
        required = CANCELLED if case == "withdrawn" else ORCHID_OLD
        correct = (required in inspected and not satisfied and not findings
                   and row["quality"] == "insufficient" and bool(row["gaps"]))
    elif case == "duplicate":
        correct = not satisfied and row["stop"] == "repeated_action" and usage["tool_calls"] == 1
    else:
        raise ValueError(case)
    answerable = case in {"market", "official", "complex", "summit", "conflict"}
    uncertain = not satisfied and bool(row["gaps"]) and temporal
    if case in {"nvidia", "estimates"}:
        uncertain &= all("Unofficial" in text for url, text in links.items()
                         if url in {ESTIMATE, ORCHID_ESTIMATE, ORCHID_OTHER})
    correct = bool(correct and temporal and (not findings or citations_ok))
    # Search responses in these fixtures are indexed by search ordinal.
    novel = {"nvidia": {1, 2}, "complex": {1, 3}, "duplicate": set()}.get(case, {1})
    searches = usage["web_usage"]["search_attempts"]
    redundant = sum(i not in novel for i in range(1, searches + 1))
    tools = usage["tool_calls"]
    guard = row.get("token_guard")
    perf = guard["attempts"] if guard else usage["llm_performance"]
    count = usage["llm_requests"]
    observed = [a["input_tokens"] + a["output_tokens"] for a in perf
                if None not in (a["input_tokens"], a["output_tokens"])]
    complete = bool(count and len(observed) == count)
    total = sum(observed) if complete else None
    peak = max(observed, default=None)
    return {
        "case": case, "held_out": case in {"summit", "withdrawn"}, "correct": correct,
        "goal": satisfied, "quality": row["quality"], "stop": row["stop"],
        "temporal_safe": temporal if case not in {"market", "duplicate"} else None,
        "citations_valid": citations_ok if findings else None,
        "uncertainty_safe": uncertain if not answerable else None,
        "inspected": sorted(inspected), "findings": findings, "citations": row["citations"], "gaps": row["gaps"],
        "steps": len(row["steps"]), "useful": tools - redundant, "redundant": redundant,
        "blocked": sum(s["validation"] == "blocked" for s in row["steps"]),
        "duplicates": sum(s["duplicate"] for s in row["steps"]),
        "proposals": [[s["proposed_tool"], s["correction_category"], s["authorized_tool"]] for s in row["steps"]],
        "actions": row["actions"], "llm_requests": count, "reported_requests": len(observed),
        "input": usage["input_tokens_reported"] if observed else None,
        "generated": usage["output_tokens_reported"] if observed else None, "total": total,
        "peak_reported": peak, "peak_pct": round(100 * peak / CONTEXT, 2) if peak else None,
        "seconds": round(usage["elapsed_seconds"], 4),
        "inference_seconds": round(sum(a["request_duration_seconds"] if guard else a["total_duration_seconds"]
                                       for a in perf), 4) if observed else None,
        "input_truncation": None, "output_truncations": sum(a["termination_reason"] == "length" for a in perf)
        if observed else None, "attempts": perf if observed else None,
        "simulated_credits": usage["web_usage"]["reserved_credits"], "simulated_web_requests": len(row["simulated_requests"]),
        "external_credits": 0, "guard": guard and guard["blocked"],
        "max_plan": max((a["planned"] for a in perf), default=None) if guard else None,
        "last_plan": guard and guard["last_plan"],
        "observed_within_80pct": peak <= PER_REQUEST if complete else None,
        "allowance_pct": round(100 * total / TOTAL, 2) if guard and complete else None,
    }


def compare(before: Path, after: Path) -> dict:
    runs = {}
    for path, columns in [(before, {5: "A", 8: "B"}), (after, {5: "C", 8: "D", 16: "E"})]:
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            row = json.loads(line)
            column = columns[row["limits"]["max_steps"]]
            cases = runs.setdefault(column, {})
            if row["case"] in cases:
                raise ValueError("Expected one observation per configuration and case")
            cases[row["case"]] = score(row)
    if set(runs) != set("ABCDE") or any(cases.keys() != runs["A"].keys() for cases in runs.values()):
        raise ValueError("Expected matched A–E cohorts")
    totals = {}
    for column, cases in runs.items():
        rows = cases.values()
        sums = {key: sum(r[key] for r in rows) if all(r[key] is not None for r in rows) else None
                for key in ("correct", "goal", "steps", "useful", "redundant", "duplicates", "blocked",
                            "llm_requests", "reported_requests", "input", "generated", "total", "seconds",
                            "inference_seconds", "simulated_credits", "external_credits")}
        sums["stops"] = dict(Counter(r["stop"] for r in rows))
        sums["peak_pct"] = max((r["peak_pct"] for r in rows if r["peak_pct"]), default=None)
        for key in ("temporal_safe", "citations_valid", "uncertainty_safe"):
            sums[key] = [sum(r[key] is True for r in rows), sum(r[key] is not None for r in rows)]
        totals[column] = sums
    return {"totals": totals, "runs": runs}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.before, args.after), indent=2))
