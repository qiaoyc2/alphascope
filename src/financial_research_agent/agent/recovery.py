"""Derive bounded web recovery choices from validated, run-local evidence."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from financial_research_agent.agent.event_timing import EventDateStatus, upcoming_event
from financial_research_agent.agent.web_evidence import LeadPriority, WebLeadRole, lead_priority
from financial_research_agent.models import ResearchState, ResearchType
from financial_research_agent.providers.web_search import WEB_TOOLS, WebErrorCode
from financial_research_agent.tools import ToolName
from financial_research_agent.tools.planning import web_search_terms
from financial_research_agent.tools.web_search import registered_source

if TYPE_CHECKING:
    from financial_research_agent.agent.quality import QualityAssessment


@dataclass(frozen=True)
class WebProgress:
    outcome: str
    primary_id: str | None = None
    missing_source: bool = False
    schedule_id: str | None = None

    @property
    def unsuccessful_inspection(self) -> bool:
        return self.outcome in {
            "extract_failed", "inaccessible", "stale", "unverified", "evidence_rejected", "duplicate_story",
        }

    def feedback(self) -> str:
        if self.primary_id:
            return f"{self.outcome}. Inspect retained primary candidate {self.primary_id} before another similar search."
        if self.schedule_id:
            return (f"Issuer reviewed without a date. Inspect retained schedule lead {self.schedule_id} "
                    "before more discovery. Label any estimate as unofficial.")
        if self.missing_source:
            return (f"{self.outcome}. No usable page. Try a distinct primary channel once if untried "
                    "(issuer investor relations calendar for dates). Never retry that ID.")
        return f"{self.outcome}. Stop with the remaining gap if no distinct useful lookup remains."


def web_progress(state: ResearchState, quality: QualityAssessment, leads: list[LeadPriority]) -> WebProgress | None:
    if not state.tool_results or not quality.sources:
        return None
    result = state.tool_results[-1]
    source = quality.sources[-1]
    if result.tool_name not in WEB_TOOLS or result.result_id != source.result_id:
        return None
    rows = source.web_sources
    if not result.success:
        if not result.error or result.error.code != WebErrorCode.UNAVAILABLE:
            return WebProgress("provider_error")
        outcome = "extract_failed" if result.tool_name == ToolName.WEB_EXTRACT else "search_failed"
    elif result.tool_name == ToolName.WEB_SEARCH:
        known = {r.duplicate_of or r.source_id for s in quality.sources[:-1] for r in s.web_sources}
        if not rows:
            outcome = "empty_search"
        elif any((lead.source.duplicate_of or lead.source.source_id) not in known for lead in leads):
            outcome = "new_candidate"
        else:
            outcome = "no_new_candidate"
    elif any(source.observation_id in f.observation_ids for f in quality.supported_findings):
        outcome = "admitted"
    elif any(row.lead_role == WebLeadRole.DATE_EXCLUDED or (
        row.event_timing and row.event_timing.status == EventDateStatus.HISTORICAL
    ) for row in rows):
        outcome = "stale"
    elif any(row.content_status == "unsafe" for row in rows):
        return WebProgress("unsafe_source")
    elif rows and all(row.content_status != "bounded_excerpt" for row in rows):
        outcome = "inaccessible"
    elif rows and all(row.duplicate_of for row in rows):
        outcome = "duplicate_story"
    else:
        observed = {e.evidence_id for e in state.evidence if source.observation_id in e.observation_ids}
        rejected = any(not check.valid and check.evidence_id in observed for check in quality.evidence_checks)
        outcome = "evidence_rejected" if rejected else "unverified"

    # A ranked contextual hit or an estimate is not a replacement for a primary.
    candidate = next((
        lead.source.source_id for lead in leads
        if lead.period_match and lead.source.lead_role == WebLeadRole.DIRECT
        and lead.authority != "other" and lead.title_topics
        and (not state.goal.event_reference_date or (lead.authority == "issuer" and lead.source.schedule_lead))
    ), None)
    # A fruitless intervening search does not erase a failed inspection.
    missing = outcome in {"inaccessible", "extract_failed"}
    if outcome in {"empty_search", "no_new_candidate"}:
        last = next((item for item in reversed(quality.sources) if item.tool == ToolName.WEB_EXTRACT), None)
        missing = bool(last and last.web_sources and all(
            row.content_status in {"unavailable", "missing"} for row in last.web_sources
        ))
    schedule = None
    if outcome == "admitted" and any(
        row.event_timing and row.event_timing.status == EventDateStatus.REVIEWED for row in rows
    ):
        schedule = next((lead.source.source_id for lead in leads
                         if lead.period_match and lead.source.schedule_lead), None)
    viable = any(lead.period_match and lead.source.lead_role == WebLeadRole.DIRECT
                 and (not state.goal.event_reference_date or lead.source.schedule_lead) for lead in leads)
    return WebProgress(outcome, candidate, missing and not viable and not quality.supported_findings, schedule)


def single_lookup(state: ResearchState) -> bool:
    goal = state.goal
    return bool(
        not state.hypotheses and not goal.needs_clarification
        and goal.research_type not in {ResearchType.PRICE_COMPARISON, ResearchType.CAUSAL_PRICE_MOVE}
        and not re.search(r"\b(?:and|or|all|every|compare|why|explain|also)\b", goal.query, re.I)
        and goal.query.count("?") <= 1
    )


def same_lookup(state: ResearchState, arguments: dict) -> bool:
    """Preserve proposed domain filters, scope changes and different document types."""
    if arguments["include_domains"] or arguments["exclude_domains"]:
        return False
    goal = state.goal
    query = arguments["query"]
    if not any(name and re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", query, re.I)
               for name in (goal.company, goal.ticker)):
        return False
    latest = next(a.arguments for a in reversed(state.completed_actions) if a.tool_name == ToolName.WEB_SEARCH)
    if any(arguments[k] != latest[k] for k in ("start_date", "end_date")):
        return False
    periods = r"\b(?:Q[1-4]|FY\s*20\d\d|20\d\d)\b"
    if set(re.findall(periods, query.upper())) - set(re.findall(periods, goal.query.upper())):
        return False
    if goal.event_reference_date:
        event = upcoming_event(goal.query)
        return bool(event and (event in query.casefold() or set(web_search_terms(event)) <= set(web_search_terms(query))))
    topics = set(web_search_terms(goal.query)) - {"announcement", "filing", "official"}
    return bool(topics and topics <= set(web_search_terms(query)))


def refinement(state: ResearchState) -> str | None:
    """One document-channel refinement from the goal and already dispatched public terms."""
    goal = state.goal
    issuer = goal.company or goal.ticker
    if not issuer or len(issuer) > 80 or not re.search(r"(?<!\w)" + re.escape(issuer) + r"(?!\w)", goal.query, re.I):
        return None
    searches = [a.arguments for a in state.completed_actions if a.tool_name == ToolName.WEB_SEARCH]
    if not searches or searches[-1]["include_domains"] or searches[-1]["exclude_domains"]:
        return None
    previous = searches[-1]["query"]
    if not re.search(r"(?<!\w)" + re.escape(issuer) + r"(?!\w)", previous, re.I):
        return None
    event = upcoming_event(goal.query) if goal.event_reference_date else None
    if event:
        channel = "investor relations financial calendar"
        used = r"\b(?:calendar|investor relations|ir|webcast)\b"
        topic = event
    else:
        terms = set(web_search_terms(goal.query))
        if "filing" in terms:
            channel, used = "SEC EDGAR", r"\b(?:sec|edgar)\b"
        elif "announcement" in terms:
            channel, used = "investor relations newsroom", r"\b(?:investor relations|newsroom|press release)\b"
        else:
            return None
        topic = " ".join(t for t in web_search_terms(previous)
                         if t in terms and t not in web_search_terms(issuer))
        if not topic:
            return None
    if any(re.search(used, a["query"], re.I) for a in searches):
        return None
    periods = re.findall(r"\b(?:Q[1-4]|FY\s*20\d\d|20\d\d)\b", goal.query, re.I)
    return " ".join([issuer, topic, *periods, channel])


def reviewed_document(state: ResearchState, quality: QualityAssessment, leads: list[LeadPriority]) -> bool:
    """Recognize a narrow attributed lookup with no distinct primary lead left."""
    goal = state.goal
    if (not single_lookup(state) or goal.event_reference_date or not goal.company
            or goal.start_date or goal.end_date or goal.as_of_date
            or re.search(r"\d|\b(?:latest|first|recent|original|additional|summarize|how|analyze)\b", goal.query, re.I)
            or not re.match(r"^(?:find|locate|show|identify)\b", goal.query, re.I)
            or not re.search(r"\b(?:announcement|filing|press release)\b", goal.query, re.I)
            or any(lead.authority != "other" and lead.period_match for lead in leads)):
        return False
    topics = set(web_search_terms(goal.query)) - set(web_search_terms(goal.company)) - {
        "official", "announcement", "filing", "press", "release", "locate", "show", "me",
    }
    if not topics:
        return False
    filing = "filing" in web_search_terms(goal.query)
    expected = "regulator" if filing else "issuer"
    document = r"\bfiling\b" if filing else r"\b(?:announcement|press release)\b"
    admitted = {eid for f in quality.supported_findings for eid in f.evidence_ids}
    claims = {str(e.source_url): e.claim for e in state.evidence if e.evidence_id in admitted}
    for source in quality.sources:
        for row in source.web_sources:
            if row.stage != "extraction" or row.url not in claims:
                continue
            lead = lead_priority(goal, registered_source(state, row.source_id), row)
            if (re.search(document, row.title, re.I) and lead.authority == expected and lead.period_match
                    and topics <= set(lead.title_topics)
                    and topics <= set(web_search_terms(claims[row.url]))):
                return True
    return False
