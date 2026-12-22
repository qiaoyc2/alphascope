"""Recognize narrow daily-performance requests and resolve explicitly named securities."""

from __future__ import annotations

import re

from financial_research_agent.models import PricePremise


# Public US listing identities. Ambiguous issuers retain all supported share classes.
_ISSUERS = {
    "nvidia": ("NVDA",),
    "apple": ("AAPL",),
    "tesla": ("TSLA",),
    "microsoft": ("MSFT",),
    "advanced micro devices": ("AMD",),
    "amd": ("AMD",),
    "alphabet": ("GOOGL", "GOOG"),
    "google": ("GOOGL", "GOOG"),
}
_NAMES = "|".join(re.escape(name) for name in _ISSUERS)
_NAME = re.compile(r"(?<!\w)(?:" + _NAMES + r")(?!\w)", re.I)
_SYMBOL = r"\$?[A-Z][A-Z0-9]*(?:[.=-][A-Z0-9]+)*"
_SECURITY = r"(?:(?i:" + _NAMES + r")|" + _SYMBOL + r")"
_PERFORMANCE = re.compile(
    r"^\s*(?:"
    r"how(?:['’]s| is| has| was| did)\s+" + _SECURITY
    + r"(?:['’]s)?(?:\s+(?:the\s+)?(?:stock|shares?|share price))?\s+"
    r"(?:go(?:es|ing)?|do(?:ing)?|perform(?:ed|ing)?)"
    r"|how(?:['’]s| is| has| was| did)\s+the\s+stock\s+(?:go(?:es|ing)?|do(?:ing)?|perform(?:ed|ing)?)"
    r"|what(?:['’]s| is)\s+happening\s+with\s+(?:" + _SECURITY + r"(?:['’]s)?\s+)?(?:the\s+)?(?:stock|shares?)"
    r"|how much\s+(?:has|did)\s+" + _SECURITY + r"(?:['’]s)?(?:\s+(?:stock|shares?))?\s+(?:gain\w*|los[et])"
    r")(?=\s|[?!.]|$)",
    re.I,
)
_DIRECTION = re.compile(
    r"^\s*why\s+(?:is|are|did|has|have|was|were)\s+(?:" + _SECURITY
    + r"(?:['’]s)?(?:\s+(?:the\s+)?(?:stock|shares?|share price))?|the\s+stock)\s+"
    r"(?P<verb>drop\w*|fall\w*|fell|declin\w*|sink\w*|down|rising|risen|rose|climb\w*|up)\b",
    re.I,
)
_NON_PRICE = re.compile(
    r"\b(?:earnings|sales|revenue|profits?|products?|guidance|filings?|announc\w*|"
    r"launch\w*|forecast\w*|predict\w*|next|future|will|should|intraday|real[- ]time|right now)\b",
    re.I,
)
_PAIR = re.compile(
    r"^\s*(?i:compare)\s+(?P<left>" + _SECURITY + r")(?:\s+(?i:stock|shares))?"
    r"\s+(?i:and|with|to|versus|vs\.?)\s+(?P<right>" + _SECURITY + r")(?:\s+(?i:stock|shares))?"
    r"(?=\s+(?i:over|for|in|from|between|since|lately|recently)\b|\s*[?!.]?\s*$)",
)
_LATEST_QUOTE = re.compile(r"\b(?:real[- ]time|intraday|right now|live quote|current (?:stock )?price)\b", re.I)
_STOCK_WORD = re.compile(r"\b(?:stock|shares?|equities|ticker)\b", re.I)
_EXPLICIT_SYMBOL = re.compile(r"(?<!\w)(?:\$[A-Za-z]{1,8}|[A-Z]{2,6})(?!\w)")
_CAUSAL_CUE = re.compile(r"\b(?:why|because|explain|causes?|reasons?)\b", re.I)


def explicit_live_quote(query: str) -> bool:
    return bool(_LATEST_QUOTE.search(query))


def _symbols(name: str) -> tuple[str, ...]:
    return _ISSUERS.get(name.casefold(), ())


def issuer_word_is_not_ticker(candidate: str) -> bool:
    symbols = _symbols(candidate)
    return bool(symbols and candidate not in symbols)


def matching_issuers(query: str) -> tuple[tuple[str, ...], ...]:
    """Deduplicate spelling aliases by listing identity."""
    return tuple(dict.fromkeys(_symbols(match.group()) for match in _NAME.finditer(query)))


def mentions_security(query: str, symbol: str) -> bool:
    return bool(re.search(r"(?<!\w)" + re.escape(symbol) + r"(?!\w)", query, re.I)) or (
        (symbol,) in matching_issuers(query)
    )


def comparison_pair(query: str) -> tuple[tuple[str, ...], tuple[str, ...]] | None:
    match = _PAIR.search(query)
    if not match or _NON_PRICE.search(query):
        return None
    left, right = match.group("left", "right")
    return _symbols(left) or (left.lstrip("$"),), _symbols(right) or (right.lstrip("$"),)


def performance_lookup(query: str) -> bool:
    return not (_NON_PRICE.search(query) or _CAUSAL_CUE.search(query)) and bool(
        comparison_pair(query) or (_PERFORMANCE.search(query) and has_stock_subject(query))
    )


def has_stock_subject(query: str) -> bool:
    return bool(_STOCK_WORD.search(query) or matching_issuers(query) or _EXPLICIT_SYMBOL.search(query))


def asserted_direction(query: str) -> PricePremise | None:
    match = _DIRECTION.search(query)
    if not match or _NON_PRICE.search(query) or not has_stock_subject(query):
        return None
    if match["verb"].lower() in {"rising", "risen", "rose", "up"} or match["verb"].lower().startswith("climb"):
        return PricePremise.RISE
    return PricePremise.DECLINE
