"""Provider-independent web research records and public source URL policy."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable
from datetime import date, datetime
from enum import StrEnum
from typing import Literal, Protocol, Self
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit, urlunsplit

from pydantic import Field, HttpUrl, field_validator, model_validator

from financial_research_agent.models import ResearchModel


WEB_TOOLS = {"web_search", "web_extract"}
MAX_EXCERPT = 1800
_DOMAIN = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", re.I)
_UNSAFE_KEYS = {
    "apikey", "accesstoken", "auth", "authtoken", "authorization", "clientsecret",
    "credential", "key", "password", "session", "sessionid", "signature", "sig",
    "token", "xamzcredential", "xamzsignature", "url", "redirect", "redirecturi",
    "redirecturl", "return", "returnto", "next", "destination", "target",
}
_TRACKING = {"fbclid", "gclid", "mc_cid", "mc_eid"}


def public_domain(domain: str) -> str:
    domain = domain.lower().rstrip(".")
    if (
        len(domain) > 253 or not _DOMAIN.fullmatch(domain)
        or domain.endswith((".localhost", ".local", ".internal", ".home", ".lan", ".onion",
                            ".invalid", ".test", ".example", ".corp"))
        or any(label.startswith("xn--") for label in domain.split("."))
    ):
        raise ValueError("a public DNS hostname is required")
    return domain


def public_url(value: str) -> str:
    if not isinstance(value, str) or not 1 <= len(value) <= 2048:
        raise ValueError("invalid source URL")
    decoded = unquote(value)
    if "\\" in decoded or re.search(r"%25[0-9a-f]{2}", value, re.I) or any(
        ord(char) < 32 or ord(char) == 127 for char in decoded
    ):
        raise ValueError("unsafe source URL characters")
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username is not None
        or parsed.password is not None or parsed.port not in {None, 443 if parsed.scheme == "https" else 80}
    ):
        raise ValueError("invalid public source URL")
    host = public_domain(parsed.hostname)
    parts = parse_qsl(parsed.query, keep_blank_values=True, max_num_fields=24)
    if any(
        re.sub(r"[^a-z0-9]", "", key.casefold()) in _UNSAFE_KEYS
        or "://" in unquote(content) or unquote(content).startswith("//")
        for key, content in parts
    ):
        raise ValueError("unsafe source URL parameters")
    return str(HttpUrl(urlunsplit((parsed.scheme, host, parsed.path or "/", parsed.query, ""))))


def canonical_url(value: str) -> str:
    url = urlsplit(public_url(value))
    args = [(key, content) for key, content in parse_qsl(url.query, keep_blank_values=True)
            if not key.casefold().startswith("utm_") and key.casefold() not in _TRACKING]
    return urlunsplit(("https", url.netloc.removeprefix("www."), url.path.rstrip("/") or "/",
                       urlencode(sorted(args)), ""))


def source_id(url: str) -> str:
    return "web-" + hashlib.sha256(canonical_url(url).encode()).hexdigest()[:24]


class WebErrorCode(StrEnum):
    AUTHENTICATION = "web_authentication"
    QUOTA = "web_quota_exhausted"
    RATE_LIMIT = "web_rate_limit"
    INVALID_REQUEST = "web_invalid_request"
    UNAVAILABLE = "web_provider_unavailable"
    MALFORMED = "web_malformed_response"
    BUDGET = "web_budget_exhausted"
    UNSAFE_SOURCE = "web_unsafe_source"


class WebProviderError(Exception):
    def __init__(self, code: WebErrorCode):
        super().__init__(code.value)
        self.code = code


class WebSearchRequest(ResearchModel):
    query: str = Field(min_length=2, max_length=360)
    start_date: date | None = None
    end_date: date | None = None
    topic: Literal["general", "news"] = "general"
    max_results: int = Field(default=5, ge=1, le=10, strict=True)
    include_domains: list[str] = Field(default_factory=list, max_length=5)
    exclude_domains: list[str] = Field(default_factory=list, max_length=5)

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def iso_calendar_date(cls, value):
        if (value is None or type(value) is date
            or isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)):
            return value
        raise ValueError("expected an ISO calendar date")

    @field_validator("query")
    @classmethod
    def public_terms(cls, value: str) -> str:
        value = " ".join(value.split())
        if (
            len(value) < 2 or re.search(r"[@<>\x00-\x1f]|https?\s*:|\b\d{7,}\b", value, re.I)
            or re.search(r"\b(?:password|secret|bearer|api[-_ ]?key|ssn|social security|"
                         r"account (?:number|balance)|bank statement|routing number|"
                         r"(?:my|personal|private) (?:holdings|portfolio|trades|transactions|account))\b", value, re.I)
            or re.search(r"\b[a-zA-Z0-9_-]{28,}\b", value)
        ):
            raise ValueError("search query must contain public research terms")
        return value

    @field_validator("include_domains", "exclude_domains")
    @classmethod
    def validate_domains(cls, values: list[str]) -> list[str]:
        return sorted({public_domain(value) for value in values})

    @model_validator(mode="after")
    def check_period(self) -> Self:
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("search publication dates are reversed")
        return self


class WebExtractRequest(ResearchModel):
    source_ids: list[str] = Field(min_length=1, max_length=5)

    @model_validator(mode="after")
    def check_ids(self) -> Self:
        if any(not re.fullmatch(r"web-[0-9a-f]{24}", item) for item in self.source_ids):
            raise ValueError("expected registered source IDs")
        if len(self.source_ids) != len(set(self.source_ids)):
            raise ValueError("source IDs must be unique")
        return self


class SourceClass(StrEnum):
    COMPANY = "company_investor_relations"
    SEC = "sec_filing"
    GOVERNMENT = "government_or_regulator"
    JOURNALISM = "financial_journalism"
    ANALYST = "analyst_commentary"
    AGGREGATOR = "aggregator_or_syndicated"
    UNKNOWN = "unknown"


class WebDate(ResearchModel):
    day: date
    timestamp: datetime | None = None
    precision: Literal["day", "timestamp"]
    provenance: Literal["provider_publication_or_update", "provider_reported_publication", "provider_reported_update"]

    @model_validator(mode="after")
    def check_precision(self) -> Self:
        if self.precision == "timestamp":
            if self.timestamp is None or self.timestamp.utcoffset() is None or self.timestamp.date() != self.day:
                raise ValueError("timestamp precision needs an offset and a matching calendar date")
        elif self.timestamp is not None:
            raise ValueError("day precision does not carry a timestamp")
        return self


class SearchHit(ResearchModel):
    source_id: str
    url: str
    title: str = Field(min_length=1, max_length=240)
    domain: str
    publisher: str | None = Field(default=None, max_length=100)
    snippet: str = Field(default="", max_length=600)
    publication: WebDate | None = None
    updated: WebDate | None = None
    retrieved_at: datetime
    query: str
    provider_score: float | None = Field(default=None, allow_inf_nan=False, ge=0, le=1)
    provider_article_id: str | None = Field(default=None, max_length=120)
    source_class: SourceClass = SourceClass.UNKNOWN
    completeness: Literal["snippet"] = "snippet"

    @model_validator(mode="after")
    def check_source(self) -> Self:
        if (self.url != public_url(self.url) or self.source_id != source_id(self.url)
            or self.domain != urlsplit(self.url).hostname):
            raise ValueError("inconsistent source identity")
        return self


class Extraction(ResearchModel):
    source_id: str
    url: str
    retrieved_at: datetime
    publication: WebDate | None = None
    updated: WebDate | None = None
    excerpt: str = Field(default="", max_length=MAX_EXCERPT)
    content_hash: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    status: Literal["bounded_excerpt", "unavailable", "unsafe", "missing"] = "unavailable"
    truncated: bool = False

    @model_validator(mode="after")
    def check_content(self) -> Self:
        if self.url != public_url(self.url) or self.source_id != source_id(self.url):
            raise ValueError("inconsistent extracted source identity")
        if bool(self.excerpt.strip()) != (self.status == "bounded_excerpt"):
            raise ValueError("inconsistent extraction content")
        return self


class ProviderUsage(ResearchModel):
    credits: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    request_id: str | None = Field(default=None, max_length=100)


class SearchResponse(ResearchModel):
    hits: list[SearchHit] = Field(max_length=10)
    skipped: int = Field(default=0, ge=0)
    usage: ProviderUsage = Field(default_factory=ProviderUsage)


class ExtractResponse(ResearchModel):
    sources: list[Extraction] = Field(max_length=5)
    usage: ProviderUsage = Field(default_factory=ProviderUsage)


class WebSearchProvider(Protocol):
    name: str
    search_credit_cost: int

    def search(self, request: WebSearchRequest, *, timeout: float) -> SearchResponse: ...

    def extract(self, sources: list[SearchHit], *, timeout: float) -> ExtractResponse: ...

    def extraction_credit_cost(self, url_count: int) -> int: ...


MonthlyReservation = Callable[[int], bool]
