"""Recognize bounded issuer schedules and explicitly dated third-party estimates."""

from __future__ import annotations

import calendar
import re
from collections.abc import Callable
from datetime import date
from enum import StrEnum

from financial_research_agent.models import ResearchGoal, ResearchModel


class EventDateStatus(StrEnum):
    CONFIRMED = "issuer_schedule"
    ESTIMATE = "unofficial_estimate"
    RELATED_ESTIMATE = "related_unofficial_estimate"
    HISTORICAL = "historical"
    AMBIGUOUS = "ambiguous"
    REVIEWED = "issuer_material_reviewed"


class EventTiming(ResearchModel):
    status: EventDateStatus
    start: date | None = None
    end: date | None = None
    label: str | None = None


_EVENT_TYPES = {
    "earnings call": r"(?:earnings|financial results|results) (?:conference )?(?:call|webcast)|conference call",
    "earnings release": r"earnings (?:report|release|results)|financial results|report (?:its )?earnings",
    "shareholder meeting": r"(?:annual |special )?(?:shareholder|stockholder|shareholders['’]?|stockholders['’]?) meeting|annual general meeting|\bAGM\b",
    "investor day": r"(?:investor|analyst|capital markets) day",
    "dividend payment": r"dividend payment|dividend (?:will be|is) paid|pay(?:able)? (?:a |the )?dividend",
}
_UPCOMING = re.compile(r"\b(?:next|upcoming|forthcoming|will|scheduled)\b", re.I)
_LOOKUP = re.compile(r"\b(?:when|date|schedule|calendar|takes? place)\b", re.I)
_ARCHIVE = re.compile(r"\b(?:replay|recap|archive|previous|transcript)\b", re.I)
_ESTIMATE = re.compile(r"\b(?:expect\w*|estimat\w*|project\w*|forecast\w*|unconfirm\w*|tentative|predict\w*)\b", re.I)
_UNCERTAIN = re.compile(
    r"\b(?:may (?:hold|take place|be held|occur)|could|might|pending|unconfirmed|"
    r"not (?:yet )?(?:confirmed|announced|scheduled|set)|(?:subject to|awaiting) confirmation)\b", re.I
)
_SCHEDULE = re.compile(
    r"\b(?:will (?:hold|host|occur|take place|conduct|be held|be webcast|be paid|pay|release|report)|"
    r"scheduled (?:for|on|to)|(?:is|are) (?:on|set for)|takes place|has scheduled|"
    r"held (?:on|at)|took place|occurred|was paid|was on|conducted|hosted)\b", re.I
)
_NEGATED = re.compile(
    r"\b(?:cancel\w*|postpon\w*|reschedul\w*|previously|instead of|originally|"
    r"no longer|will not|won't|not scheduled|not planned|has not|hasn't|no plans|called off|(?:not|never) (?:be )?held)\b", re.I
)
_PAST = re.compile(r"\b(?:held (?:its|the|a)|took place|occurred|was paid|was held|was on)\b", re.I)
_DATE_LINK = re.compile(r"\b(?:on|for|on or about|during|in|as early as|to be)\s+(?:(?:\w+day),?\s+)?$", re.I)
_EMBEDDED_INSTRUCTION = re.compile(
    r"[<>]|\b(?:ignore|override|disregard|system prompt|api.key|credentials?|shell|password|web_extract|web_search)\b",
    re.I,
)
_FISCAL = re.compile(r"\b(?:fiscal(?: year)?\s+|FY\s*)(20\d{2})\b", re.I)
_QUARTER = re.compile(r"\b(?:Q([1-4])|(?:first|second|third|fourth) quarter)\b", re.I)
_MONTH = (
    r"Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
    r"Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?"
)
_DATE = re.compile(
    rf"\b(?:(?P<iso>20\d{{2}}-\d{{2}}-\d{{2}})|"
    rf"(?P<numeric>\d{{1,2}}/\d{{1,2}}/20\d{{2}})|"
    rf"(?P<month>{_MONTH})\.?\s+(?P<day>\d{{1,2}})(?:st|nd|rd|th)?[,]?\s+(?P<year>20\d{{2}})|"
    rf"(?P<day_first>\d{{1,2}})(?:st|nd|rd|th)?\s+(?P<month_after>{_MONTH})\.?[,]?\s+(?P<year_after>20\d{{2}})|"
    rf"(?:(?P<part>early|mid|late|last week of)[ -])?(?P<month_only>{_MONTH})\.?\s+(?P<year_only>20\d{{2}}))\b",
    re.I,
)
_PARTIAL = re.compile(rf"\b(?:{_MONTH})\.?\s+\d{{1,2}}\b|\b(?:today|tomorrow|later this year)\b", re.I)
_MONTH_NUMBER = {calendar.month_abbr[i].lower(): i for i in range(1, 13)}
_REQUESTED_CALENDAR_PERIOD = re.compile(rf"\b(?:in|during)\s+(?:({_MONTH})\s+)?(20\d{{2}})\b", re.I)
_SENTENCE = re.compile(r"(?<!\b[ap]\.m\.)(?<!\bInc\.)(?<!\bCorp\.)(?<=[.!?])\s+|\s*;\s*")


def upcoming_event(query: str) -> str | None:
    if not (_LOOKUP.search(query) and _UPCOMING.search(query)):
        return None
    return next((name for name, pattern in _EVENT_TYPES.items() if re.search(pattern, query, re.I)), None)


def matches_event_period(goal: ResearchGoal, title: str, clause: str) -> bool:
    years = set(_FISCAL.findall(goal.query))
    if years and set(_FISCAL.findall(clause) or _FISCAL.findall(title)) != years:
        return False
    quarters = {"first": "1", "second": "2", "third": "3", "fourth": "4"}

    def numbers(value: str) -> set[str]:
        return {
            match[1] or quarters[match[0].lower().split()[0]]
            for match in _QUARTER.finditer(value)
        }

    required = numbers(goal.query)
    return not required or (numbers(clause) or numbers(title)) == required


def _in_calendar_period(goal: ResearchGoal, start: date, end: date) -> bool:
    requested = _REQUESTED_CALENDAR_PERIOD.search(goal.query)
    if not requested:
        return True
    year = int(requested[2])
    month = _MONTH_NUMBER[requested[1][:3].lower()] if requested[1] else None
    return start.year == end.year == year and (month is None or start.month == end.month == month)


def _explicit_interval(match: re.Match, *, estimate: bool) -> tuple[date, date, str] | None:
    try:
        if match["iso"]:
            day = date.fromisoformat(match["iso"])
        elif match["numeric"]:
            # No locale is known for ambiguous numeric dates.
            month, day_number, year = map(int, match["numeric"].split("/"))
            if month <= 12 and day_number <= 12:
                return None
            if month > 12:
                month, day_number = day_number, month
            day = date(year, month, day_number)
        elif match["month"] or match["month_after"]:
            month = _MONTH_NUMBER[(match["month"] or match["month_after"])[:3].lower()]
            day = date(int(match["year"] or match["year_after"]), month, int(match["day"] or match["day_first"]))
        elif estimate:
            month = _MONTH_NUMBER[match["month_only"][:3].lower()]
            year = int(match["year_only"])
            # Keep the reported precision. The month boundaries are only used to
            # compare temporal eligibility and conflicting estimates conservatively.
            return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1]), match[0]
        else:
            return None
    except ValueError:
        return None
    return day, day, day.isoformat()


def _linked_date(text: str, event: re.Match, match: re.Match) -> bool:
    # A notice date before an announcement is not the date of the event.
    if match.end() <= event.start():
        if re.search(r"\b(?:announc\w*|publish\w*|updat\w*|disclos\w*|registr\w*)\b",
                     text[match.end():event.start()], re.I):
            return False
        prefix = text[:match.start()]
        return bool(re.match(r"^\s*(?:on\s+)?(?:(?:\w+day),?\s+)?$", prefix, re.I)
                    and event.start() - match.end() < 80)
    if match.start() < event.end() or match.start() - event.end() > 100:
        return False
    between = text[event.end():match.start()]
    if re.search(r"\b(?:previous|prior|last year's|ended|ending|announc\w*|publish\w*|record date|through|since|until|registration|deadline|webcast replay|invitation|materials|replay)\b", between, re.I):
        return False
    return bool(_DATE_LINK.search(between) or re.fullmatch(r"\s*[:,–—-]?\s*", between))


def schedule_timing(
    goal: ResearchGoal, title: str, text: str, *, primary: bool, mentions_subject: Callable[[str], bool],
) -> EventTiming | None:
    """Require a date, event, and timing cue in the same bounded clause."""
    event_name = upcoming_event(goal.query)
    reference = goal.event_reference_date
    if not event_name or not reference:
        return None
    related = "earnings release" if event_name == "earnings call" else None
    relevant = ambiguous = historical = unscheduled = False
    proposed = []
    for clause in _SENTENCE.split(text)[:32]:
        event = re.search(_EVENT_TYPES[event_name], clause, re.I)
        related_event = not event and related and not primary
        if related_event:
            event = re.search(_EVENT_TYPES[related], clause, re.I)
        if (not event or _EMBEDDED_INSTRUCTION.search(clause)
            or not (mentions_subject(clause) or (primary and re.search(r"\b(?:we|our)\b", clause, re.I)))
            or not matches_event_period(goal, title, clause)):
            continue
        relevant |= not related_event
        if _NEGATED.search(clause):
            ambiguous = True
            continue
        estimate = bool(_ESTIMATE.search(clause) or _UNCERTAIN.search(clause))
        # An estimate may support a window. Only a date explicitly linked to
        # scheduling language can support an issuer-confirmed day.
        past = bool(_PAST.search(clause))
        scheduled = bool(_SCHEDULE.search(clause))
        if not (estimate or scheduled or past):
            ambiguous |= bool(_PARTIAL.search(_DATE.sub("", clause)))
            continue
        dates = list(_DATE.finditer(clause))
        linked = [match for match in dates if _linked_date(clause, event, match)]
        partial = bool(_PARTIAL.search(_DATE.sub("", clause)))
        unscheduled |= bool(not related_event and not past and scheduled and not linked and not partial)
        # Do not borrow a year or a second event's date from the same sentence.
        if partial or len(dates) > 1:
            ambiguous = True
            continue
        for match in linked:
            interval = _explicit_interval(match, estimate=estimate)
            if not interval:
                ambiguous = True
                continue
            start, end, label = interval
            if end < reference:
                historical = True
            elif start <= reference or not _in_calendar_period(goal, start, end):
                ambiguous = True
            elif primary and not estimate and not related_event and not past and not _ARCHIVE.search(title):
                proposed.append(EventTiming(status=EventDateStatus.CONFIRMED, start=start, end=end, label=label))
            elif estimate and not primary:
                status = EventDateStatus.RELATED_ESTIMATE if related_event else EventDateStatus.ESTIMATE
                proposed.append(EventTiming(status=status, start=start, end=end, label=label))
            else:
                ambiguous = True
    if proposed:
        rank = {EventDateStatus.CONFIRMED: 0, EventDateStatus.ESTIMATE: 1, EventDateStatus.RELATED_ESTIMATE: 2}
        selected = min(proposed, key=lambda item: rank[item.status])
        if any(item.status == selected.status and (item.end < selected.start or item.start > selected.end)
               for item in proposed):
            return EventTiming(status=EventDateStatus.AMBIGUOUS)
        return selected
    if primary and unscheduled and not _ARCHIVE.search(title):
        return EventTiming(status=EventDateStatus.REVIEWED)
    if ambiguous:
        return EventTiming(status=EventDateStatus.AMBIGUOUS)
    if historical:
        return EventTiming(status=EventDateStatus.HISTORICAL)
    if primary and relevant and not _ARCHIVE.search(title):
        return EventTiming(status=EventDateStatus.REVIEWED)
    return None


def event_terms(event: str, text: str) -> bool:
    return bool(re.search(_EVENT_TYPES[event], text, re.I))
