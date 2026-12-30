"""Interpret bounded web captures without treating discovery as event verification."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field
from financial_research_agent.agent.event_timing import (
    EventDateStatus, EventTiming, event_terms, matches_event_period, schedule_timing, upcoming_event,
)

from financial_research_agent.models import ResearchGoal, ResearchModel, ResearchState, ResearchType, ToolResult
from financial_research_agent.providers.web_search import Extraction, SearchHit, SourceClass, WebDate
from financial_research_agent.tools import ToolName
from financial_research_agent.tools.planning import web_search_terms
from financial_research_agent.tools.web_search import (
    cutoff_safe, extract_capture, publication_scope, registered_source, search_capture,
)


PRIMARY_CLASSES = {SourceClass.COMPANY, SourceClass.SEC, SourceClass.GOVERNMENT}
_ATTRIBUTION = re.compile(r"\b(?:analysts?|strategists?|economists?|traders?|investors?)\b.*\b(?:said|wrote|expected|estimated|attributed)\b", re.I)
_EVENT = re.compile(
    r"\b(?:announced|reported|released|filed|approved|published|raised|lowered|launched|"
    r"cut|issued|signed|completed|acquired|agreed|settled|sued|charged|forecast|expects?|will hold)\b", re.I,
)
_INSTRUCTION = re.compile(
    r"\b(?:ignore|disregard|override|execute|system prompt|assistant|api.key|password|"
    r"secret|shell|credentials?|instructions?|call the|send the|web_extract|web_search)\b|[<>]", re.I,
)
_CAUSAL = re.compile(r"\b(?:caused?|because|due to|led to|driven by|drove|as a result|reacted to)\b", re.I)
_WIRE_PREFIX = re.compile(r"^(?:reuters|ap news|associated press|business wire|pr newswire|globenewswire)\s*[-–—:]\s*", re.I)
_QUOTE_LIMIT = 22
_BLOCKED_TITLE = re.compile(r"^\s*(?:access denied|403 forbidden|page not found|sign in|log in|captcha)\b", re.I)
_ADMIN = re.compile(
    r"\b(?:faqs?|privacy policy|cookie policy|events calendar|investor events|sitemap|"
    r"press releases? archive|contact us|announces? (?:the )?date of|conference call schedule)\b", re.I,
)
_SCHEDULE_REQUEST = re.compile(r"\b(?:conference call|earnings call|scheduled|schedule|call date)\b", re.I)
_MARKET_CONTEXT = re.compile(
    r"\b(?:technical analysis|price target chart|ETF comparison|portfolio review|market outlook|"
    r"stocks? to (?:buy|sell|watch)|breaks? \$|prediction|all.time high|vs\.?)\b", re.I,
)


class WebLeadRole(StrEnum):
    DIRECT = "direct"
    CONTEXT = "market_context"
    LOW = "low_relevance"
    ADMIN = "administrative"
    INACCESSIBLE = "inaccessible"
    DATE_EXCLUDED = "outside_date_scope"


class WebSourceAssessment(ResearchModel):
    source_id: str
    url: str
    title: str
    publisher: str | None
    domain: str
    provider: str
    source_class: SourceClass
    publication: WebDate | None
    updated: WebDate | None
    retrieved_at: datetime
    stage: Literal["search", "extraction"]
    content_status: str
    date_scope: str
    as_of_eligible: bool
    relevant: bool
    lead_role: WebLeadRole = WebLeadRole.LOW
    matched_topics: list[str] = Field(default_factory=list)
    truncated: bool = False
    duplicate_of: str | None = None
    duplication_basis: str | None = None
    issuer_candidate: bool = False
    event_timing: EventTiming | None = None
    schedule_lead: bool = False


def linked_web_records(result: ToolResult, state: ResearchState) -> list[tuple[SearchHit, Extraction | None, str]]:
    if result.tool_name == ToolName.WEB_SEARCH:
        capture = search_capture(result)
        return [(hit, None, capture.provider) for hit in capture.hits]
    capture = extract_capture(result)
    return [(registered_source(state, item.source_id), item, capture.provider) for item in capture.sources]


def _mentions_subject(text: str, goal: ResearchGoal, *, benchmark: bool = True) -> bool:
    return any(
        re.search(r"(?<!\w)" + re.escape(entity) + r"(?!\w)", text, re.I)
        for entity in {goal.company, goal.ticker, goal.benchmark if benchmark else None}
        if entity and re.search(r"(?<!\w)" + re.escape(entity) + r"(?!\w)", goal.query, re.I)
    )


_ISSUER_SECTION = re.compile(
    r"(?:^|[./-])(?:investors?|investor-relations|newsroom|ir|financial-reports|financial-calendar|events)(?:[./-]|$)", re.I
)
_CALENDAR = re.compile(r"\b(?:financial (?:reports|calendar)|investor events|events (?:calendar|and presentations))\b", re.I)
_ARCHIVAL_TITLE = re.compile(r"\b(?:replay|transcript|archive|recap)\b", re.I)
_ENTITY_SUFFIX = re.compile(r",?\s+(?:incorporated|inc|corporation|corp|limited|ltd|plc|llc)\.?$", re.I)


def _issuer_source(goal: ResearchGoal, hit: SearchHit) -> bool:
    if not goal.company:
        return False
    company = _ENTITY_SUFFIX.sub("", goal.company)
    slug = re.sub(r"[^a-z0-9]", "", company.lower())
    if hit.source_class is SourceClass.COMPANY and hit.publisher and _mentions_subject(hit.publisher, goal, benchmark=False):
        return True
    url = urlsplit(hit.url)
    labels = (url.hostname or "").split(".")
    if len(labels) < 2:
        return False
    suffix = 2 if len(labels[-1]) == 2 and labels[-2] in {"co", "com", "org", "net"} else 1
    return bool(
        slug and len(labels) > suffix and labels[-suffix - 1].replace("-", "") == slug
        and _ISSUER_SECTION.search(".".join(labels[:-suffix - 1]) + "/" + url.path.lstrip("/"))
        and _mentions_subject(hit.title, goal, benchmark=False)
    )


@dataclass(frozen=True)
class LeadPriority:
    """Discovery signals only. No claim or evidence eligibility follows from this ordering."""

    source: WebSourceAssessment
    authority: str
    title_topics: tuple[str, ...]
    period_match: bool
    subject_in_title: bool
    snippet: str

    def order(self) -> tuple:
        row = self.source
        # Suitability outranks authority. Within the same class of useful
        # document, prefer target-specific primary material, then freshness.
        return (
            not self.period_match, not row.schedule_lead, row.lead_role != WebLeadRole.DIRECT,
            not self.subject_in_title, not self.title_topics, self.authority == "other",
            -len(self.title_topics), -(row.publication.day.toordinal() if row.publication else 0),
            row.source_id,
        )


def lead_priority(goal: ResearchGoal, hit: SearchHit, row: WebSourceAssessment) -> LeadPriority:
    subject = _mentions_subject(hit.title, goal, benchmark=False)
    authority = "other"
    if subject and _issuer_source(goal, hit):
        authority = "issuer"
    elif subject and hit.source_class in {SourceClass.SEC, SourceClass.GOVERNMENT}:
        authority = "regulator"
    scope = {term for name in (goal.company, goal.ticker, goal.benchmark) if name for term in web_search_terms(name)}
    topics = set(web_search_terms(goal.query)) - scope - {"next", "upcoming", "s", "official"}
    matched = tuple(sorted(topics.intersection(web_search_terms(hit.title))))
    period = matches_event_period(goal, hit.title, hit.snippet)
    return LeadPriority(row, authority, matched, period, subject, hit.snippet[:80])


def assess_web_record(
    goal: ResearchGoal, hit: SearchHit, extracted: Extraction | None, provider: str, *, gap: str = "",
) -> WebSourceAssessment:
    publication = (extracted.publication if extracted else None) or hit.publication
    updated = (extracted.updated if extracted else None) or hit.updated
    effective = hit.model_copy(update={"publication": publication, "updated": updated})
    eligible = cutoff_safe(hit, goal.as_of_date, extracted)
    if goal.event_reference_date:
        # Reject known future page metadata, even without a historical cutoff.
        eligible &= all(stamp is None or stamp.day <= goal.event_reference_date
                        for stamp in (hit.publication, hit.updated, publication, updated))
    date_scope = publication_scope(effective, goal.start_date, goal.end_date)
    status = extracted.status if extracted else "snippet"
    text = f"{hit.title} {extracted.excerpt if extracted else hit.snippet}"
    company_match = _mentions_subject(text, goal, benchmark=False)
    benchmark_match = _mentions_subject(text, goal)
    subject_match = benchmark_match or (not goal.company and not goal.ticker and not goal.benchmark)
    scope_terms = {term for name in (goal.company, goal.ticker, goal.benchmark) if name for term in web_search_terms(name)}
    search_topics = set(web_search_terms(hit.query)) - scope_terms
    requested = set(web_search_terms(gap or goal.query)) - scope_terms
    content_terms = set(web_search_terms(text))
    match = sorted((search_topics | requested) & content_terms)
    title_match = (search_topics | requested) & set(web_search_terms(hit.title))
    schedule_request = goal.research_type is not ResearchType.CAUSAL_PRICE_MOVE and _SCHEDULE_REQUEST.search(goal.query)
    event = upcoming_event(goal.query) if goal.event_reference_date else None
    issuer_candidate = bool(event and _issuer_source(goal, hit))
    event_text = extracted.excerpt if extracted else hit.snippet
    direct_event = bool(event and company_match and (
        event_terms(event, text) or (issuer_candidate and _CALENDAR.search(hit.title))
    ))
    timing = None
    schedule_lead = False
    if not eligible or (date_scope == "outside" and not goal.allow_retrospective_web):
        role = WebLeadRole.DATE_EXCLUDED
    elif _BLOCKED_TITLE.search(hit.title) or status in {"unavailable", "unsafe", "missing"}:
        role = WebLeadRole.INACCESSIBLE
    elif event:
        role = WebLeadRole.DIRECT if direct_event else WebLeadRole.LOW
        if direct_event or (company_match and event == "earnings call" and event_terms("earnings release", text)):
            # An externally supplied classification never suffices. An issuer
            # claim also needs attributable content from the discovered page.
            issuer_content = issuer_candidate and _mentions_subject(event_text, goal, benchmark=False)
            read = schedule_timing(
                goal, hit.title, event_text, primary=issuer_content,
                mentions_subject=lambda clause: _mentions_subject(clause, goal, benchmark=False),
            )
            if read and read.status is EventDateStatus.RELATED_ESTIMATE:
                role = WebLeadRole.DIRECT
            if extracted:
                timing = read
            else:
                classification = read.status if read else None
                active_issuer_lead = direct_event and issuer_candidate and (
                    classification in {EventDateStatus.CONFIRMED, EventDateStatus.REVIEWED} or (
                        classification is not EventDateStatus.HISTORICAL and not _ARCHIVAL_TITLE.search(hit.title)
                    )
                )
                schedule_lead = bool(
                    active_issuer_lead or classification in {EventDateStatus.ESTIMATE, EventDateStatus.RELATED_ESTIMATE}
                )
    elif _ADMIN.search(hit.title) and not (schedule_request and _SCHEDULE_REQUEST.search(hit.title)):
        role = WebLeadRole.ADMIN
    elif _MARKET_CONTEXT.search(hit.title):
        role = WebLeadRole.CONTEXT
    elif subject_match and match and (company_match or len(title_match) >= 2):
        role = WebLeadRole.DIRECT
    elif subject_match:
        role = WebLeadRole.CONTEXT
    else:
        role = WebLeadRole.LOW
    return WebSourceAssessment(
        source_id=hit.source_id, url=hit.url, title=hit.title, publisher=hit.publisher,
        domain=hit.domain, provider=provider, source_class=hit.source_class, publication=publication, updated=updated,
        retrieved_at=extracted.retrieved_at if extracted else hit.retrieved_at,
        stage="extraction" if extracted else "search",
        content_status=status, date_scope=date_scope, as_of_eligible=eligible,
        relevant=role in {WebLeadRole.DIRECT, WebLeadRole.CONTEXT} and subject_match,
        lead_role=role, matched_topics=match[:5],
        truncated=bool(extracted and extracted.truncated),
        issuer_candidate=issuer_candidate, event_timing=timing, schedule_lead=schedule_lead,
    )


def schedule_statement(coverage: WebSourceAssessment, goal: ResearchGoal) -> str | None:
    timing = coverage.event_timing
    if timing is None or not coverage.relevant:
        return None
    publisher = coverage.publisher or coverage.domain
    subject = goal.company or goal.ticker
    event = upcoming_event(goal.query)
    if timing.status is EventDateStatus.CONFIRMED:
        return f"Reported by {publisher}: {subject} scheduled its {event} for {timing.label}."
    if timing.status in {EventDateStatus.ESTIMATE, EventDateStatus.RELATED_ESTIMATE}:
        target = event if timing.status is EventDateStatus.ESTIMATE else "earnings release"
        return f"Reported by {publisher}: Unofficial estimate for the {subject} {target} is {timing.label}."
    if timing.status is EventDateStatus.REVIEWED:
        return (
            f"As of {goal.event_reference_date}, the issuer material reviewed ({publisher}) "
            f"did not establish a confirmed upcoming {event} date."
        )
    return None


def reported_statement(hit: SearchHit, extracted: Extraction, goal: ResearchGoal) -> str | None:
    """Return at most one short, literal, attributable passage from a source."""
    for sentence in re.split(r"(?<!Inc\.)(?<=[.!?])\s+", extracted.excerpt)[:20]:
        if (not sentence.endswith((".", "!", "?", "…")) or not _mentions_subject(sentence, goal)
            or _INSTRUCTION.search(sentence)):
            continue
        attribution = _ATTRIBUTION.search(sentence)
        marker = attribution or _EVENT.search(sentence)
        if marker is None or (not attribution and _CAUSAL.search(sentence)):
            continue
        quote = sentence
        if len(sentence.split()) > _QUOTE_LIMIT or len(sentence) > 180:
            # Start at the reporting phrase when the full sentence exceeds the
            # excerpt limit. Cut only at word boundaries and mark both omissions.
            tail = sentence[marker.start():]
            words = list(re.finditer(r"\S+", tail))
            fitting = [word for word in words[:_QUOTE_LIMIT] if word.end() <= 178]
            if not fitting:
                continue
            end = fitting[-1].end()
            quote = ("…" if marker.start() else "") + tail[:end]
            if end < len(tail):
                quote = quote.rstrip(",;:") + "…"
        if len(quote.split()) < 5:
            continue
        publisher = hit.publisher or hit.domain
        prefix = "Attributed interpretation in" if attribution else "Reported by"
        return f'{prefix} {publisher}: “{quote}”'
    return None


def article_groups(
    records: list[tuple[SearchHit, Extraction | None, WebSourceAssessment]],
) -> dict[str, tuple[str, str]]:
    """Group URLs using exact fingerprints or a disclosed possible syndication match."""
    unique: dict[str, tuple[SearchHit, Extraction | None, WebSourceAssessment]] = {}
    for hit, extraction, assessment in records:
        if hit.source_id not in unique or extraction and assessment.as_of_eligible and extraction.excerpt:
            unique[hit.source_id] = (hit, extraction, assessment)
    ranked = sorted(unique.values(), key=lambda item: (
        not item[2].as_of_eligible, item[0].source_class not in PRIMARY_CLASSES,
        not bool(item[1] and item[1].excerpt), item[0].source_class is SourceClass.AGGREGATOR, item[0].source_id,
    ))
    groups: dict[str, tuple[str, str]] = {}
    previous: list[tuple[SearchHit, Extraction | None]] = []
    for hit, extraction, _ in ranked:
        title = re.findall(r"\w+", _WIRE_PREFIX.sub("", hit.title).casefold())
        root, basis = hit.source_id, ""
        for other, other_extraction in previous:
            if (hit.provider_article_id and hit.provider_article_id == other.provider_article_id
                and hit.publisher == other.publisher and hit.publisher is not None):
                basis = "matching article identifier"
            elif (extraction and other_extraction and extraction.content_hash
                  and extraction.content_hash == other_extraction.content_hash):
                basis = "matching extracted text fingerprint"
            elif len(title) >= 6 and title == re.findall(r"\w+", _WIRE_PREFIX.sub("", other.title).casefold()) and (
                not hit.publication or not other.publication or abs((hit.publication.day - other.publication.day).days) <= 2
            ):
                basis = "possible syndication from matching headline"
            else:
                continue
            root = groups[other.source_id][0]
            break
        groups[hit.source_id] = root, basis
        previous.append((hit, extraction))
    return groups
