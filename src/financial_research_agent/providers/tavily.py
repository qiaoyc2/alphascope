"""Explicit, bounded access to the Tavily Search and Extract endpoints."""

from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import socket
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from math import ceil
from time import monotonic
from urllib.parse import urlsplit

import requests

from financial_research_agent.execution import check_provider_cancellation
from financial_research_agent.config import WebSearchSettings
from financial_research_agent.models import utc_now
from financial_research_agent.providers.web_search import (
    MAX_EXCERPT, ExtractResponse, Extraction, ProviderUsage, SearchHit, SearchResponse, SourceClass,
    WebDate, WebErrorCode, WebProviderError, WebSearchRequest, canonical_url, public_url, source_id,
)


_MAX_RESPONSE_BYTES = 1_000_000
_PUBLISHERS = {
    "reuters.com": ("Reuters", SourceClass.JOURNALISM),
    "bloomberg.com": ("Bloomberg", SourceClass.JOURNALISM),
    "cnbc.com": ("CNBC", SourceClass.JOURNALISM),
    "ft.com": ("Financial Times", SourceClass.JOURNALISM),
    "wsj.com": ("The Wall Street Journal", SourceClass.JOURNALISM),
    "finance.yahoo.com": ("Yahoo Finance", SourceClass.AGGREGATOR),
    "news.google.com": ("Google News", SourceClass.AGGREGATOR),
    "prnewswire.com": ("PR Newswire", SourceClass.AGGREGATOR),
    "businesswire.com": ("Business Wire", SourceClass.AGGREGATOR),
    "globenewswire.com": ("GlobeNewswire", SourceClass.AGGREGATOR),
    "abc.xyz": ("Alphabet", SourceClass.COMPANY),
    "blog.google": ("Google", SourceClass.COMPANY),
    "news.microsoft.com": ("Microsoft", SourceClass.COMPANY),
    "apple.com": ("Apple", SourceClass.COMPANY),
    "morningstar.com": ("Morningstar", SourceClass.ANALYST),
    "sec.gov": ("U.S. Securities and Exchange Commission", SourceClass.SEC),
    "justice.gov": ("U.S. Department of Justice", SourceClass.GOVERNMENT),
}
_STATUS = {
    400: WebErrorCode.INVALID_REQUEST, 401: WebErrorCode.AUTHENTICATION,
    402: WebErrorCode.QUOTA, 403: WebErrorCode.AUTHENTICATION, 429: WebErrorCode.RATE_LIMIT, 432: WebErrorCode.QUOTA,
    433: WebErrorCode.QUOTA,
}


def _text(value: object, limit: int) -> str:
    return " ".join(value.split())[:limit] if isinstance(value, str) else ""


def _date(value: object) -> WebDate | None:
    if not isinstance(value, str) or len(value) > 80:
        return None
    origin = "provider_publication_or_update"
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return WebDate(day=date.fromisoformat(value), precision="day", provenance=origin)
        try:
            stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            stamp = parsedate_to_datetime(value)
        if stamp.tzinfo is not None:
            return WebDate(day=stamp.date(), timestamp=stamp, precision="timestamp", provenance=origin)
    except (ValueError, TypeError, OverflowError):
        pass
    return None


def _usage(data: dict) -> ProviderUsage:
    usage = data.get("usage")
    credits = usage.get("credits") if isinstance(usage, dict) else None
    try:
        return ProviderUsage(credits=credits if type(credits) in {int, float} else None,
                             request_id=_text(data.get("request_id"), 100) or None)
    except ValueError:
        return ProviderUsage()


def _classify(host: str, path: str) -> tuple[str | None, SourceClass]:
    for domain, (publisher, classification) in _PUBLISHERS.items():
        if host == domain or host.endswith("." + domain):
            if classification is SourceClass.SEC and not path.lower().startswith("/archives/edgar/"):
                classification = SourceClass.GOVERNMENT
            if domain == "apple.com" and not path.startswith(("/newsroom/", "/investor/")):
                classification = SourceClass.UNKNOWN
            return publisher, classification
    if host.endswith(".gov"):
        return None, SourceClass.GOVERNMENT
    return None, SourceClass.UNKNOWN


def _resolve_public(host: str) -> bool:
    try:
        answers = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
        return bool(answers) and all(
            (address := ipaddress.ip_address(answer[4][0])).is_global
            and not (address.is_multicast or address.is_reserved or address.is_loopback or address.is_link_local)
            for answer in answers
        )
    except (OSError, ValueError):
        return False


class TavilyProvider:
    name = "tavily"

    def __init__(self, settings: WebSearchSettings, *, session=None, resolve_public=_resolve_public, clock=utc_now):
        if not settings.ready:
            raise ValueError("Tavily requires enabled, free-only verified settings and local credentials")
        self.settings = settings
        self._session = session
        self._resolve_public = resolve_public
        self._clock = clock

    @property
    def search_credit_cost(self) -> int:
        return 1 if self.settings.search_depth == "basic" else 2

    def extraction_credit_cost(self, url_count: int) -> int:
        return ceil(url_count / 5)

    def _post(self, endpoint: str, payload: dict, timeout: float) -> dict:
        credential = self.settings.api_key.get_secret_value()
        protected = [credential, *(os.environ.get(key, "") for key in (
            "ALPACA_API_KEY_ID", "ALPACA_API_SECRET_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY",
        ))]
        protected = [secret for secret in protected if len(secret) >= 4]
        if any(secret in json.dumps(payload, ensure_ascii=False) for secret in protected):
            raise WebProviderError(WebErrorCode.INVALID_REQUEST)
        wait = min(timeout, self.settings.timeout_seconds)
        deadline = monotonic() + wait
        session = self._session if self._session is not None else requests.Session()
        try:
            if self._session is None:
                session.trust_env = False
            check_provider_cancellation()
            with session.post(
                self.settings.base_url.rstrip("/") + "/" + endpoint, json=payload,
                headers={"Authorization": f"Bearer {credential}", "Accept": "application/json"},
                timeout=wait, allow_redirects=False, stream=True,
            ) as response:
                status = response.status_code
                if status != 200:
                    raise WebProviderError(_STATUS.get(status, WebErrorCode.UNAVAILABLE))
                body = bytearray()
                for chunk in response.iter_content(chunk_size=8192):
                    if monotonic() > deadline:
                        raise WebProviderError(WebErrorCode.UNAVAILABLE)
                    body.extend(chunk)
                    if len(body) > _MAX_RESPONSE_BYTES:
                        raise WebProviderError(WebErrorCode.MALFORMED)
            data = json.loads(body)
            if not isinstance(data, dict) or any(
                secret in json.dumps(data, ensure_ascii=False) for secret in protected
            ):
                raise WebProviderError(WebErrorCode.MALFORMED)
            return data
        except requests.RequestException:
            raise WebProviderError(WebErrorCode.UNAVAILABLE) from None
        except (ValueError, RecursionError):
            raise WebProviderError(WebErrorCode.MALFORMED) from None
        finally:
            if self._session is None:
                session.close()

    def search(self, request: WebSearchRequest, *, timeout: float) -> SearchResponse:
        payload = request.model_dump(mode="json", exclude_none=True)
        payload.update(
            search_depth=self.settings.search_depth, include_answer=False, include_raw_content=False,
            auto_parameters=False, include_published_date=True, include_usage=True,
            filter_by_published_date=False,
        )
        if request.include_domains:
            payload["include_domains_mode"] = "restrict"
        data = self._post("search", payload, timeout)
        records = data.get("results")
        if not isinstance(records, list):
            raise WebProviderError(WebErrorCode.MALFORMED)
        retrieved = self._clock()
        hits = []
        for row in records[:request.max_results]:
            try:
                if not isinstance(row, dict):
                    continue
                url = public_url(row.get("url"))
                parsed = urlsplit(url)
                host = parsed.hostname
                if (request.include_domains and not any(
                    host == domain or host.endswith("." + domain) for domain in request.include_domains
                )) or any(
                    host == domain or host.endswith("." + domain) for domain in request.exclude_domains
                ):
                    continue
                publisher, classification = _classify(host, parsed.path)
                score = row.get("score")
                hits.append(SearchHit(
                    source_id=source_id(url), url=url, domain=host, title=_text(row.get("title"), 240),
                    publisher=publisher or _text(row.get("publisher"), 100) or None,
                    snippet=_text(row.get("content"), 600), publication=_date(row.get("published_date")),
                    provider_article_id=_text(row.get("article_id"), 120) or None,
                    retrieved_at=retrieved, query=request.query, source_class=classification,
                    provider_score=score if type(score) in {int, float} and 0 <= score <= 1 else None,
                ))
            except (TypeError, ValueError):
                continue
        return SearchResponse(hits=hits, skipped=len(records) - len(hits), usage=_usage(data))

    def extract(self, sources: list[SearchHit], *, timeout: float) -> ExtractResponse:
        if not 1 <= len(sources) <= 5:
            raise WebProviderError(WebErrorCode.INVALID_REQUEST)
        started = monotonic()
        try:
            safe = {canonical_url(item.url): item for item in sources if self._resolve_public(urlsplit(public_url(item.url)).hostname)}
        except ValueError:
            raise WebProviderError(WebErrorCode.UNSAFE_SOURCE) from None
        data = {}
        if safe:
            remaining = timeout - (monotonic() - started)
            if remaining < 1:
                raise WebProviderError(WebErrorCode.UNAVAILABLE)
            data = self._post("extract", {
                "urls": [item.url for item in safe.values()], "extract_depth": "basic",
                "include_images": False, "include_published_date": True, "include_usage": True,
                "format": "text", "timeout": max(1, int(min(remaining, self.settings.timeout_seconds))),
            }, remaining)
            if not isinstance(data.get("results"), list) or not isinstance(data.get("failed_results"), list):
                raise WebProviderError(WebErrorCode.MALFORMED)
        by_url = {}
        conflicts = set()
        retrieved = self._clock()
        for status, rows in (("bounded_excerpt", data.get("results", [])), ("unavailable", data.get("failed_results", []))):
            for row in rows[:10]:
                try:
                    url = public_url(row.get("url")) if isinstance(row, dict) else ""
                    key = canonical_url(url)
                    if key not in safe or urlsplit(url).netloc != urlsplit(safe[key].url).netloc:
                        continue
                except (TypeError, ValueError):
                    continue
                if key in by_url:
                    conflicts.add(key)
                raw = _text(row.get("raw_content"), _MAX_RESPONSE_BYTES) if status == "bounded_excerpt" else ""
                content = raw[:MAX_EXCERPT]
                by_url[key] = Extraction(
                    source_id=safe[key].source_id, url=safe[key].url, retrieved_at=retrieved,
                    publication=_date(row.get("published_date")), excerpt=content,
                    content_hash=hashlib.sha256(raw.casefold().encode()).hexdigest() if len(raw) >= 140 else None,
                    status="bounded_excerpt" if content else "unavailable", truncated=len(raw) > len(content),
                )
        items = []
        for item in sources:
            key = canonical_url(item.url)
            if key in by_url and key not in conflicts:
                items.append(by_url[key])
            else:
                items.append(Extraction(
                    source_id=item.source_id, url=item.url, retrieved_at=retrieved,
                    status="missing" if key in safe else "unsafe",
                ))
        return ExtractResponse(sources=items, usage=_usage(data))
