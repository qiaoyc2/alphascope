"""Offline v2 HTTP contract and failure tests; fake credentials never leave this file."""
from datetime import date, datetime, timezone
import json

import pytest
import requests
from pydantic import ValidationError

from financial_research_agent.config import MarketDataSettings, create_market_data_provider, load_market_data_settings
from financial_research_agent.providers.alpaca import AlpacaProvider
from financial_research_agent.providers.market_data import MarketDataError, PriceBasis, PriceHistoryRequest
from financial_research_agent.providers.yahoo_finance import YahooFinanceProvider
from financial_research_agent.tools.market_data import MarketDataTool


START, END = date(2026, 8, 28), date(2026, 10, 12)
NOW = datetime(2026, 12, 7, tzinfo=timezone.utc)
REQUEST = PriceHistoryRequest(ticker="GOOGL", start_date=START, end_date=END)


def bar(day="2026-08-28T04:00:00Z", close=100, **changes):
    return {"t": day, "o": close, "h": close+1, "l": close-1, "c": close, "v": 123, **changes}


def page(bars=None, token=None, **changes):
    return {"symbol": "GOOGL", "bars": [bar()] if bars is None else bars, "next_page_token": token, **changes}


class Response:
    def __init__(self, payload, status=200, headers=None):
        self.payload, self.status_code, self.headers = payload, status, headers or {}
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def iter_content(self, chunk_size):
        yield self.payload if isinstance(self.payload, bytes) else json.dumps(self.payload).encode()


class Session:
    def __init__(self, *responses):
        self.responses, self.calls = list(responses), []
    def get(self, url, **kwargs):
        self.calls.append((url, {**kwargs, "params": dict(kwargs["params"])}))
        response = self.responses.pop(0)
        if isinstance(response, Exception): raise response
        return response
    def close(self): pass


def provider(*responses, **settings):
    session = Session(*responses)
    config = MarketDataSettings(provider="alpaca", api_key_id="test-id", api_secret_key="test-secret", **settings)
    return AlpacaProvider(config, session=session, sleep=lambda _: None, now=lambda: NOW), session


@pytest.mark.parametrize("adjustment,basis", [("raw", PriceBasis.RAW_CLOSE), ("all", PriceBasis.ADJUSTED_CLOSE)])
@pytest.mark.parametrize("feed", ["sip", "iex"])
def test_daily_auth_semantics_and_provenance(adjustment, basis, feed):
    p, session = provider(Response(page([bar(), bar("2026-10-12T04:00:00Z", 106)])), adjustment=adjustment, feed=feed)
    history = p.get_price_history(REQUEST)
    url, args = session.calls[0]
    assert url == "https://data.alpaca.markets/v2/stocks/GOOGL/bars"
    assert args["headers"]["APCA-API-KEY-ID"] == "test-id"
    assert args["headers"]["APCA-API-SECRET-KEY"] == "test-secret"
    assert args["allow_redirects"] is False and args["timeout"] == 10
    assert args["params"]["timeframe"] == "1Day" and args["params"]["feed"] == feed
    assert args["params"]["adjustment"] == adjustment
    assert args["params"]["start"] == "2026-08-28T00:00:00-04:00"
    assert args["params"]["end"] == "2026-10-12T23:59:59.999999-04:00"
    assert history.default_price_basis is basis
    assert history.closes(basis)[END] == 106 and history.bars[0].adjusted_close is None
    assert history.requested_feed == feed and history.actual_feed is None
    assert history.calendar_completeness == "unverified" and history.pagination_complete
    assert history.request_count == 1 and history.retrieved_at == NOW
    assert "adjustment="+adjustment in str(history.source_url)
    assert "test-id" not in history.model_dump_json() and "test-secret" not in history.model_dump_json()
    if adjustment == "raw":
        with pytest.raises(MarketDataError): history.closes(PriceBasis.ADJUSTED_CLOSE)
    else:
        with pytest.raises(MarketDataError): history.closes(PriceBasis.RAW_CLOSE)
    if feed == "iex": assert any("one exchange" in w for w in history.coverage_warnings)


def test_all_pages_and_real_http_accounting():
    p, session = provider(Response(page(token="p2")), Response(page([bar("2026-10-12T04:00:00Z", 106)])))
    result = MarketDataTool(p).get_history(action_id="a", ticker="GOOGL", start_date=START, end_date=END)
    assert result.success and result.metadata.api_call_count == 2
    assert session.calls[1][1]["params"]["page_token"] == "p2"
    assert len(result.data["bars"]) == 2
    assert "page_token" not in result.data["request_parameters"]


@pytest.mark.parametrize("responses,settings,code", [
    ([Response(page(token="same")), Response(page(token="same"))], {}, "PAGINATION_FAILED"),
    ([Response(page(token="more"))], {"max_pages": 1}, "PAGINATION_FAILED"),
    ([Response(page(token=""))], {}, "PAGINATION_FAILED"),
    ([Response(page(token=42))], {}, "PAGINATION_FAILED"),
    ([Response(page([]))], {}, "NO_DATA"),
    ([Response({"bars": {"GOOGL": []}})], {}, "INVALID_PROVIDER_DATA"),
    ([Response(page(symbol="QQQ"))], {}, "INVALID_PROVIDER_DATA"),
    ([Response(b"not json")], {}, "INVALID_PROVIDER_DATA"),
    ([Response(page([bar(), bar(close=101)]))], {}, "INVALID_PROVIDER_DATA"),
    ([Response(page([bar(c=-1)]))], {}, "INVALID_PROVIDER_DATA"),
    ([Response(page([bar(c=None)]))], {}, "INVALID_PROVIDER_DATA"),
    ([Response(page([bar(c="100")]))], {}, "INVALID_PROVIDER_DATA"),
    ([Response(page([bar(c=True)]))], {}, "INVALID_PROVIDER_DATA"),
    ([Response(page([bar(c=float("nan"))]))], {}, "INVALID_PROVIDER_DATA"),
    ([Response(page([bar(v=1.5)]))], {}, "INVALID_PROVIDER_DATA"),
    ([Response(page([bar(v=-1)]))], {}, "INVALID_PROVIDER_DATA"),
    ([Response(page([bar(h=99)]))], {}, "INVALID_PROVIDER_DATA"),
    ([Response(page([{"t": "2026-08-28T04:00:00Z"}]))], {}, "INVALID_PROVIDER_DATA"),
    ([Response(page([bar(day="not-a-date")]))], {}, "INVALID_PROVIDER_DATA"),
    ([Response(page([bar(day="2026-08-28T04:00:00")]))], {}, "INVALID_PROVIDER_DATA"),
    ([Response(page([bar(day="2026-08-27T04:00:00Z")]))], {}, "INVALID_PROVIDER_DATA"),
    ([Response({}, 401)], {}, "AUTHENTICATION_FAILED"),
    ([Response({}, 403)], {}, "ACCESS_DENIED"),
    ([Response({}, 400)], {}, "INVALID_CONFIGURATION"),
    ([Response({}, 422)], {}, "INVALID_CONFIGURATION"),
    ([Response({"message":"unsupported adjustment"}, 400)], {}, "UNSUPPORTED_ADJUSTMENT"),
    ([Response({}, 302)], {}, "INVALID_PROVIDER_DATA"),
    ([Response({}, 429), Response({}, 429)], {}, "RATE_LIMITED"),
    ([Response({}, 500), Response({}, 503)], {}, "PROVIDER_UNAVAILABLE"),
    ([requests.Timeout("sensitive"), requests.Timeout("sensitive")], {}, "PROVIDER_UNAVAILABLE"),
    ([Response({}, 429, {"Retry-After": "60"})], {}, "RATE_LIMITED"),
])
def test_categorized_bounded_failures(responses, settings, code):
    p, session = provider(*responses, **settings)
    result = MarketDataTool(p).get_history(action_id="a", ticker="GOOGL", start_date=START, end_date=END)
    assert not result.success and result.error.code == code
    assert result.metadata.api_call_count == len(session.calls) <= 2
    assert not result.data and "sensitive" not in result.model_dump_json()


def test_rate_limit_recovers_and_counts_attempts():
    p, session = provider(Response({}, 429, {"Retry-After": "1"}), Response(page()))
    delays = []
    p._sleep = delays.append
    history = p.get_price_history(REQUEST)
    assert history.request_count == 2 and 1 in delays


def test_out_of_order_and_identical_duplicate_are_disclosed():
    p, _ = provider(Response(page([bar("2026-10-12T04:00:00Z"), bar(), bar()])))
    history = p.get_price_history(REQUEST)
    assert len(history.bars) == 2 and history.actual_start_date == START
    assert any("Out-of-order" in w for w in history.coverage_warnings)
    assert any("duplicate" in w for w in history.coverage_warnings)


def test_new_york_date_across_dst_and_utc_midnight():
    request = PriceHistoryRequest(ticker="GOOGL", start_date=date(2026, 10, 30), end_date=date(2026, 11, 2))
    p, session = provider(Response(page([bar("2026-10-31T00:00:00Z"), bar("2026-11-02T05:00:00Z")])))
    h = p.get_price_history(request)
    assert [b.trading_date for b in h.bars] == [date(2026, 10, 30), date(2026, 11, 2)]
    assert session.calls[0][1]["params"]["end"].endswith("-05:00")


@pytest.mark.parametrize("ticker,start,end,code", [
    ("bad/ticker", START, END, "INVALID_TICKER"), ("^GSPC", START, END, "INVALID_TICKER"),
    ("GOOGL", END, START, "INVALID_DATE_RANGE"), ("GOOGL", date(2026,12,7), date(2026,12,7), "ACCESS_DENIED"),
])
def test_rejected_input_never_calls_network(ticker, start, end, code):
    p, session = provider()
    result = MarketDataTool(p).get_history(action_id="a", ticker=ticker, start_date=start, end_date=end)
    assert not session.calls and result.error.code == code and result.metadata.api_call_count == 0


def test_missing_credentials_does_not_fallback(monkeypatch):
    monkeypatch.setattr(YahooFinanceProvider, "get_price_history", lambda *_: pytest.fail("implicit Yahoo fallback"))
    p = create_market_data_provider(MarketDataSettings(provider="alpaca"))
    result = MarketDataTool(p).get_history(action_id="a", ticker="GOOGL", start_date=START, end_date=END)
    assert not result.success and result.error.code == "MISSING_CREDENTIALS" and result.metadata.api_call_count == 0


def test_selection_and_local_settings_preserve_other_environment(monkeypatch, tmp_path):
    for key in ("MARKET_DATA_PROVIDER", "ALPACA_API_KEY_ID", "ALPACA_API_SECRET_KEY", "ALPACA_STOCK_FEED", "ALPACA_ADJUSTMENT", "ALPACA_DATA_BASE_URL"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("LLM_MODEL", "unchanged")
    monkeypatch.setenv("ALPHASCOPE_SEC_USER_AGENT", "unchanged-sec")
    assert isinstance(create_market_data_provider(load_market_data_settings(tmp_path/"missing")), YahooFinanceProvider)
    env = tmp_path/".env"
    env.write_text("MARKET_DATA_PROVIDER=alpaca\nALPACA_API_KEY_ID=local-id\nALPACA_API_SECRET_KEY=local-secret\n")
    # Track dotenv mutations with monkeypatch so this test never contaminates other tests.
    for key in ("MARKET_DATA_PROVIDER", "ALPACA_API_KEY_ID", "ALPACA_API_SECRET_KEY"):
        monkeypatch.setenv(key, "")
        monkeypatch.delenv(key)
    settings = load_market_data_settings(env)
    assert isinstance(create_market_data_provider(settings), AlpacaProvider)
    assert "local-secret" not in repr(settings) and "local-id" not in repr(settings)
    import os
    assert os.environ["LLM_MODEL"] == "unchanged" and os.environ["ALPHASCOPE_SEC_USER_AGENT"] == "unchanged-sec"
    monkeypatch.setenv("MARKET_DATA_PROVIDER", "yahoo")
    assert load_market_data_settings(env).provider == "yahoo"


@pytest.mark.parametrize("changes", [{"base_url":"https://api.alpaca.markets"}, {"base_url":"http://data.alpaca.markets"},
    {"base_url":"https://data.alpaca.markets/evil"}, {"feed":"otc"}, {"adjustment":"invalid"}])
def test_no_trading_other_hosts_or_unsupported_modes(changes):
    with pytest.raises(ValidationError): MarketDataSettings(**changes)


def test_weekend_only_empty_and_partial_session():
    p, _ = provider(Response(page([])))
    with pytest.raises(MarketDataError, match="No Alpaca"):
        p.get_price_history(PriceHistoryRequest(ticker="GOOGL", start_date=date(2026,8,29), end_date=date(2026,8,30)))
    # A Black Friday half-day is one returned daily bar, never a full-coverage assertion.
    p, _ = provider(Response(page([bar("2026-11-27T05:00:00Z")])) )
    h = p.get_price_history(PriceHistoryRequest(ticker="GOOGL", start_date=date(2026,11,27), end_date=date(2026,11,27)))
    assert len(h.bars) == 1 and h.calendar_completeness == "unverified"
