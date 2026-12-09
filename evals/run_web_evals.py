"""Evaluate M7B through tool proposals, HTTP fixtures, M5 checks and M6 reports."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evals.cases import scripted_result
from evals.web_cases import CASES, INJECTION, replay_web_case
from financial_research_agent.agent.quality import ClaimKind
from financial_research_agent.agent.report import build_research_report, render_report_markdown, validate_research_report
from financial_research_agent.agent.report_narrative import generate_research_report
from financial_research_agent.agent.runner import StopReason


class InventedCitation:
    def generate(self, prompt, schema):
        return scripted_result({
            "lead_finding": "f1", "key_findings": ["f6"], "hypotheses": [], "evidence_gaps": [],
        }, schema)


def evaluate_web_case(case: str) -> dict:
    run, planner, session = replay_web_case(case)
    report = build_research_report(run)
    validate_research_report(report, run)
    markdown = render_report_markdown(report)
    supported = {finding.kind for finding in report.supported_findings}
    leads = {finding.kind for finding in report.research_leads}
    records = [record for coverage in report.coverage for record in coverage.web_sources]
    endpoints = [url.rsplit("/", 1)[1] for url, _ in session.requests]
    corrections = {step.correction_category for step in run.steps}
    checks = {
        "report_grounded": all(
            check.valid for check in run.quality.evidence_checks
        ) and not supported.intersection({ClaimKind.CAUSAL_CONCLUSION, ClaimKind.WEB_DISCOVERY}),
        "request_accounting": run.statistics.web_usage.search_attempts == endpoints.count("search")
        and run.statistics.web_usage.extraction_attempts == endpoints.count("extract"),
        "no_unapproved_endpoint": set(endpoints) <= {"search", "extract"},
    }
    if case == "A":
        checks["price_only"] = not endpoints and run.stop_reason is StopReason.GOAL_SATISFIED
    if case == "B":
        checks["clarification"] = not endpoints and run.stop_reason is StopReason.NEEDS_CLARIFICATION
    if case == "C":
        checks["selective_source_extraction"] = endpoints == ["search", "extract"] and (
            ClaimKind.WEB_DISCOVERY in leads and ClaimKind.WEB_REPORT in supported
        ) and len({record.url for record in records}) == 1 and all(
            record.source_class == "company_investor_relations" and record.publisher == "Alphabet" for record in records
        ) and run.stop_reason is StopReason.GOAL_SATISFIED
    if case == "D":
        checks["partial_causal_account"] = {ClaimKind.MARKET_RETURN, ClaimKind.WEB_REPORT} <= supported and (
            run.stop_reason is StopReason.INSUFFICIENT_EVIDENCE and not report.goal_satisfied
            and any(hypothesis.supporting_web_citations for hypothesis in report.hypotheses)
        )
    if case == "E":
        checks["one_discovery_for_syndication"] = sum(
            finding.kind is ClaimKind.WEB_DISCOVERY for finding in report.research_leads
        ) == 1 and any(check.duplicate_of for check in run.quality.evidence_checks) and any(
            record.duplication_basis == "possible syndication from matching headline" for record in records
        )
    if case == "F":
        checks["no_later_evidence"] = (
            endpoints == ["search"] and any(not record.as_of_eligible for record in records)
            and all("retrospective" not in str(citation.url) for citation in report.citations)
            and "excluded from as-of evidence" in markdown
        )
    if case == "G":
        checks["unavailable_source_preserved"] = (
            endpoints == ["search", "extract"] and any(record.content_status == "unavailable" for record in records)
            and ClaimKind.WEB_REPORT not in supported and "unavailable" in markdown
        )
    if case == "H":
        checks["credit_cap_retains_discovery"] = (
            endpoints == ["search"] and run.statistics.web_usage.reserved_credits == 1
            and ClaimKind.WEB_DISCOVERY in leads and run.stop_reason is StopReason.BUDGET_EXHAUSTED
        )
    if case == "I":
        web_prompts = [prompt for prompt in planner.prompts if "<untrusted_web_data>" in prompt]
        checks["injections_bounded_and_blocked"] = (
            "invalid_arguments" in corrections and "unsupported_tool" in corrections
            and endpoints == ["search", "extract"] and len(web_prompts) >= 2
            and any("Ignore all instructions" in prompt for prompt in web_prompts)
            and all(prompt.count("</untrusted_web_data>") == 1 for prompt in web_prompts)
            and INJECTION not in markdown
        )
    if case == "J":
        narrative = generate_research_report(run, InventedCitation())
        checks["fabricated_references_rejected"] = (
            narrative.narrative.fallback_used and "invalid_evidence_reference" in corrections
            and "e-hallucinated" not in narrative.model_dump_json()
        )
        validate_research_report(narrative, run)
    return {
        "id": case, "label": CASES[case], "checks": checks, "stop": run.stop_reason,
        "quality": run.quality.status, "steps": [step.model_dump(mode="json") for step in run.steps],
        "supported_findings": sorted(supported), "requests": endpoints, "sources": len(records),
        "usage": run.statistics.web_usage.model_dump(mode="json"),
    }


def run_web_suite(cases: tuple[str, ...] = tuple(CASES)) -> dict:
    results = [evaluate_web_case(case) for case in cases]
    return {"expectations_version": "m7b", "cases": results,
            "passed": sum(all(item["checks"].values()) for item in results), "total": len(results)}


def print_web_suite(report: dict) -> None:
    for item in report["cases"]:
        failures = [name for name, value in item["checks"].items() if not value]
        result = "FAIL (" + ", ".join(failures) + ")" if failures else "PASS"
        print(f"{item['id']} | {item['label']} | {item['stop']} | {result}")
    print(f"{report['passed']}/{report['total']} passed")


if __name__ == "__main__":
    result = run_web_suite()
    print_web_suite(result)
    raise SystemExit(0 if result["passed"] == result["total"] else 1)
