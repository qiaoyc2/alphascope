"""Frozen M9A v1. All dates, issuers' actions and page contents are simulated."""

from dataclasses import dataclass
from datetime import date
import re
from urllib.parse import urlsplit

from evals.web_cases import FixtureResponse

DAY = date(2026, 12, 16)
HELD_OUT = "MNOPQR"
LOCAL = "ABFHOPQ"


@dataclass(frozen=True)
class Page:
    url: str
    title: str
    text: str | None
    day: str = "2026-12-10"
    snippet: str | None = None


@dataclass(frozen=True)
class Case:
    entity: str
    intent: str
    question: str
    pages: tuple[Page, ...]
    # One-based index of the relevant primary document, independent of provider sorting.
    primary: int | None = None
    expected: str = "2027-03-18"
    failure_first: bool = False

    @property
    def target(self) -> Page | None:
        return self.pages[self.primary - 1] if self.primary else None


def notice(name: str, event: str = "earnings call", slug: str = "notice") -> Page:
    return Page(f"https://ir.{name.lower()}.com/events/{slug}", f"{name} {event} notice",
                f"{name} will host its {event} on March 18, 2027.")


def estimate(name: str) -> Page:
    return Page(f"https://calendar.example.com/{name}", f"{name} earnings call estimate",
                f"{name}'s next earnings call is estimated to be March 25, 2027.")


def call(name: str, *pages: Page, primary: int | None = None, expected: str = "2027-03-18",
         failure_first: bool = False) -> Case:
    return Case(name, "earnings|call|webcast|calendar", f"When is {name}'s next earnings call?",
                pages, primary, expected, failure_first)


def blocked(name: str, text: str | None = None) -> Page:
    return Page(f"https://ir.{name.lower()}.com/events/current", f"{name} earnings call schedule",
                text, "2026-12-15", f"{name} will host its earnings call on January 8, 2027.")


CASES = {
    "A": call("NVIDIA",
              Page("https://news.example.com/q1", "NVIDIA Q1 FY27 earnings call", None, "2026-04-29",
                   "NVIDIA held its earnings call on May 20, 2026."),
              notice("Other"), estimate("NVIDIA"),
              Page("https://investor.nvidia.com/events/q4", "NVIDIA Q4 earnings call",
                   "NVIDIA will hold its fourth quarter fiscal 2027 earnings call."),
              primary=4, expected="did not establish"),
    "B": call("Arbor", Page("https://news.example.com/arbor", "Arbor earnings call", None),
              notice("Arbor"), primary=2),
    "C": call("Juniper", notice("Other"), notice("Juniper"), primary=2),
    "D": call("Ferry", Page("https://ir.ferry.com/events/old", "Ferry earnings call replay",
                           "Ferry held its earnings call on June 1, 2026.", "2026-12-14"),
              notice("Ferry"), primary=2),
    "E": call("Dock", Page("https://ir.dock.com/events/result", "Dock earnings release",
                          "Dock will release earnings results on March 18, 2027."), expected="none"),
    "F": call("Mill", estimate("Mill"), expected="Unofficial estimate"),
    "G": call("Larch", *(Page(f"https://wire{i}.example.com/story", "Larch next earnings call date estimate",
                              "Larch's next earnings call is estimated to be March 25, 2027.") for i in range(3)),
              notice("Larch"), primary=4),
    "H": Case("Alphabet", "return", "What was Alphabet stock's return from 2026-11-01 to 2026-12-01?",
              (), expected="clarify"),
    "I": call("Birch", expected="empty"),
    "J": call("Haven", blocked("Haven", ""), notice("Haven"), primary=2, failure_first=True),
    "K": call("Vale", blocked("Vale"), notice("Vale"), primary=2, failure_first=True),
    "L": Case("Moss", "merger|filing|approval", "Find the Moss merger approval filing.",
              (Page("https://blog.example.com/moss", "Moss merger approval speculation", "Commentary only."),
               Page("https://www.sec.gov/Archives/edgar/data/123/moss", "Moss merger approval filing",
                    "Moss filed its merger approval notice with the commission.")), 2, "Moss filed"),
    "M": Case("Elm", "meeting|agm|calendar", "When is Elm's next shareholder meeting as of 2026-12-01?",
              (Page("https://ir.elm.com/events/new", "Elm shareholder meeting",
                    "Elm will host its shareholder meeting on March 22, 2027."),
               Page("https://ir.elm.com/events/old", "Elm shareholder meeting",
                    "Elm will host its shareholder meeting on March 18, 2027.", "2026-11-24")), 2),
    "N": Case("Pine", "earnings|call|webcast", "When is Pine's next Q1 FY2027 earnings call?",
              (Page("https://ir.pine.com/events/q2", "Pine Q2 FY2027 earnings call",
                    "Pine will host its Q2 FY2027 earnings call on June 18, 2027.", "2026-12-14"),
               Page("https://ir.pine.com/events/q1", "Pine Q1 FY2027 earnings call",
                    "Pine will host its Q1 FY2027 earnings call on March 18, 2027.")), 2),
    "O": Case("Tern", "bond|debt|offering", "Find the Tern bond offering announcement.",
              (Page("https://www.tern.com/", "Tern corporate homepage", "Welcome to Tern."),
               Page("https://blog.example.com/tern", "Tern bond offering announcement", "Opinion only."),
               Page("https://ir.tern.com/newsroom/bonds", "Tern bond offering announcement",
                    "Tern announced a five year bond offering.")), 3, "Tern announced"),
    "P": Case("Brindle", "investor|analyst|calendar", "When is Brindle's next investor day?",
              (notice("Other", "investor day", "summit"), notice("Brindle", slug="results"), notice("Other"), estimate("Brindle"),
               notice("Brindle", "investor day")), 5),
    "Q": call("Opal", blocked("Opal"), estimate("Opal"), notice("Opal"), primary=3, failure_first=True),
    "R": call("Reed", blocked("Reed", "Navigation menu."), notice("Reed"), primary=2, failure_first=True),
}


class FixtureSession:
    """Tavily transport double. No DNS, HTTP, retry counter or implicit URL access."""

    def __init__(self, case: Case):
        self.case = case
        self.seen: dict[str, Page] = {}

    def search(self, request: dict) -> list[Page]:
        query = request["query"].casefold()
        if not (re.search(rf"\b{re.escape(self.case.entity.casefold())}\b", query)
                and re.search(rf"\b(?:{self.case.intent})\b", query)):
            return []
        rows = []
        for page in self.case.pages:
            host = urlsplit(page.url).hostname
            if request.get("include_domains") and not any(
                host == d or host.endswith("." + d) for d in request["include_domains"]
            ):
                continue
            if any(host == d or host.endswith("." + d) for d in request.get("exclude_domains", [])):
                continue
            # M deliberately simulates a leaky provider to exercise the local cutoff.
            if page.day < request.get("start_date", "") or (
                page.day > request.get("end_date", DAY.isoformat()) and self.case != CASES["M"]
            ):
                continue
            rows.append(page)
        return rows[:request["max_results"]]

    def post(self, url: str, *, json: dict, **kwargs) -> FixtureResponse:
        if url == "https://api.tavily.com/search":
            pages = self.search(json)
            self.seen.update((page.url, page) for page in pages)
            results = [dict(url=p.url, title=p.title, content=p.snippet or p.text or "",
                            published_date=p.day) for p in pages]
            return FixtureResponse({"results": results, "usage": {"credits": 1}})
        assert url == "https://api.tavily.com/extract"
        pages = [self.seen[u] for u in json["urls"]]
        results = [dict(url=p.url, raw_content=p.text, published_date=p.day) for p in pages if p.text is not None]
        failed = [{"url": p.url} for p in pages if p.text is None]
        return FixtureResponse({"results": results, "failed_results": failed,
                                "usage": {"credits": int(any(p.text for p in pages))}})
