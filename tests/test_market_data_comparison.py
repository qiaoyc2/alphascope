from datetime import date

import pytest
from pydantic import ValidationError

from financial_research_agent.agent.dispatch import ToolRegistry
from financial_research_agent.agent.observe import observe_result
from financial_research_agent.agent.quality import evaluate_quality
from financial_research_agent.agent.report import build_research_report, render_report_markdown
from financial_research_agent.agent.runner import ResearchRunner
from financial_research_agent.agent.state import add_action
from financial_research_agent.models import ObservationProvenance, ResearchAction, ResearchGoal, ResearchState
from financial_research_agent.providers.market_data import PriceBasis, PriceHistory
from financial_research_agent.providers.market_data_comparison import ComparisonThresholds, ProviderComparison, compare_providers
from financial_research_agent.tools.market_data import MarketDataTool
from test_alpaca import START, END, REQUEST, Response, bar, page, provider
from test_m4_runner import Model, draft, plan


def history(*, adjustment="all", feed="sip", close=106, middle=False):
    bars = [bar(), bar("2026-10-12T04:00:00Z", close)]
    if middle: bars.insert(1, bar("2026-09-01T04:00:00Z", 102))
    return provider(Response(page(bars)), adjustment=adjustment, feed=feed)[0].get_price_history(REQUEST)


def test_common_sessions_prices_returns_thresholds_and_provenance():
    left, right = history(middle=True), history(close=105)
    result = compare_providers(left, right, thresholds=ComparisonThresholds(close_difference_pct=.1,
        return_difference_percentage_points=.1))
    assert result.comparable and result.common_trading_dates == [START, END]
    assert result.left_only_dates == [date(2026,9,1)] and result.right_only_dates == []
    assert result.left_return_pct == pytest.approx(6) and result.right_return_pct == pytest.approx(5)
    assert result.return_difference_percentage_points == pytest.approx(1)
    assert result.endpoint_closing_price_differences[-1]["left_minus_right"] == 1
    assert any("threshold" in w for w in result.warnings)
    assert any("suspicious" in w for w in result.warnings)
    assert result.left_provenance["requested_feed"] == "sip"
    assert ProviderComparison.model_validate_json(result.model_dump_json()) == result


def test_permissive_thresholds_do_not_change_measured_results():
    result = compare_providers(history(), history(close=105), thresholds=ComparisonThresholds(
        close_difference_pct=100, return_difference_percentage_points=100))
    assert not any("exceeds configured" in w for w in result.warnings)
    assert result.return_difference_percentage_points == pytest.approx(1)


@pytest.mark.parametrize("mode", ["raw_all", "different_method", "different_feed", "different_ticker", "different_currency", "different_interval"])
def test_incompatible_comparisons_have_no_discrepancy_metrics(mode):
    left, right = history(), history()
    if mode == "raw_all": right = history(adjustment="raw")
    if mode == "different_method": right.adjusted_methodology = "yahoo_adjusted_close_split_dividend_methodology"
    if mode == "different_feed": right = history(feed="iex")
    if mode == "different_ticker": right.ticker = "QQQ"
    if mode == "different_currency": right.currency = "EUR"
    if mode == "different_interval": right.requested_end_date = date(2026,10,13)
    result = compare_providers(left, right)
    assert not result.comparable and result.endpoint_closing_price_differences == []
    assert result.return_difference_percentage_points is None


def test_yahoo_labels_never_imply_adjustment_equivalence():
    left = history()
    right = history().model_dump()
    right.update(provider="yahoo_finance_via_yfinance", ohlc_basis="raw", adjustment_mode=None,
                 adjustment_policy="raw_ohlc_with_separate_split_dividend_adjusted_close",
                 raw_methodology="yahoo_close_split_adjusted",
                 adjusted_methodology="yahoo_adjusted_close_split_dividend_methodology", requested_feed=None)
    for b in right["bars"]: b["adjusted_close"] = b["close"]
    right = PriceHistory.model_validate(right)
    assert not compare_providers(left, right).comparable
    assert not compare_providers(history(adjustment="raw"), right, basis=PriceBasis.RAW_CLOSE).comparable


def test_duplicate_mutated_capture_rejected():
    left = history()
    left.bars.append(left.bars[0])
    with pytest.raises(ValidationError): compare_providers(left, history())


def test_no_common_return_with_one_session():
    right = history().model_dump()
    right["bars"] = right["bars"][:1]
    right["actual_end_date"] = START
    result = compare_providers(history(), PriceHistory.model_validate(right))
    assert not result.comparable and result.return_difference_percentage_points is None


def test_explicit_raw_basis_comparison():
    result = compare_providers(history(adjustment="raw"), history(adjustment="raw", close=105), basis=PriceBasis.RAW_CLOSE)
    assert result.comparable and result.return_difference_percentage_points == pytest.approx(1)


class Capture:
    def __init__(self, item): self.item = item
    def get_price_history(self, request): return self.item


def record(state, item):
    action = ResearchAction(action_id=f"a{len(state.observations)}", tool_name="market_data", purpose="Measure return",
        arguments={"ticker":"GOOGL", "start_date":str(START), "end_date":str(END)})
    result = MarketDataTool(Capture(item)).get_history(action_id=action.action_id, ticker="GOOGL", start_date=START, end_date=END)
    return observe_result(add_action(state, action), action, result, ObservationProvenance.LIVE_PROVIDER)


def state():
    return ResearchState(goal=ResearchGoal(query=f"What was the historical endpoint return for GOOGL from {START} to {END}?",
        objective="Measure return", research_type="price_comparison", ticker="GOOGL", start_date=START, end_date=END))


def test_m5_incompatible_captures_are_distinct_not_contradictory():
    captured = record(record(state(), history()), history(adjustment="raw", close=90))
    quality = evaluate_quality(captured)
    assert not quality.contradictions and not quality.premise.independently_verified
    assert len(quality.supported_findings) == 2
    assert not quality.goal_satisfied
    assert any("Provider: alpaca" in o.summary for o in captured.observations)
    assert ResearchState.model_validate_json(captured.model_dump_json()) == captured


def test_m5_feed_differences_do_not_become_contradictions():
    quality = evaluate_quality(record(record(state(), history()), history(feed="iex", close=90)))
    assert not quality.contradictions and not quality.goal_satisfied


@pytest.mark.parametrize("adjustment", ["all", "raw"])
def test_m6_metrics_and_citations_use_actual_basis_and_provider(adjustment):
    item = history(adjustment=adjustment)
    tools = ToolRegistry(market_data=MarketDataTool(Capture(item)))
    model = Model({**draft("price_comparison"), "ticker":"GOOGL"},
        plan("market_data", {"ticker":"GOOGL", "start_date":str(START), "end_date":str(END)}))
    basis = "adjusted" if adjustment == "all" else "unadjusted"
    run = ResearchRunner(model, tools).run(f"What was the historical endpoint {basis} closing price return for GOOGL from {START} to {END}?")
    report = build_research_report(run)
    metric, = report.metrics
    assert metric.provider == "alpaca" and metric.feed == "sip" and metric.adjustment == adjustment
    assert metric.price_basis is item.default_price_basis and metric.stock.return_pct == pytest.approx(6)
    assert str(report.citations[0].url) == str(item.source_url)
    markdown = render_report_markdown(report)
    assert "alpaca" in markdown and "sip" in markdown and "completeness unverified" in markdown
    assert "test-secret" not in report.model_dump_json()


def test_benchmark_metadata_and_http_attempts_survive():
    from test_alpaca import Session
    from financial_research_agent.providers.alpaca import AlpacaProvider
    from financial_research_agent.config import MarketDataSettings
    from test_alpaca import NOW
    p = AlpacaProvider(MarketDataSettings(api_key_id="id", api_secret_key="secret"),
        session=Session(Response(page(token="next")), Response(page([bar("2026-10-12T04:00:00Z",106)])),
                        Response(page([bar(), bar("2026-10-12T04:00:00Z",105)], symbol="QQQ"))),
        sleep=lambda _:None, now=lambda:NOW)
    result = MarketDataTool(p).compare_performance(action_id="a",ticker="GOOGL",benchmark="QQQ",start_date=START,end_date=END)
    assert result.success and result.metadata.api_call_count == 3
    assert result.data["stock_feed"] == "sip" and len(result.sources) == 2


def test_cli_only_retrieves_second_provider_when_explicit(monkeypatch, capsys):
    from examples import market_data_comparison_demo as demo
    from financial_research_agent.config import MarketDataSettings
    calls = []
    monkeypatch.setattr(demo, "load_market_data_settings", lambda: MarketDataSettings(provider="alpaca"))
    def factory(settings):
        calls.append(settings.provider)
        return Capture(history())
    monkeypatch.setattr(demo, "create_market_data_provider", factory)
    argv = ["--start",str(START),"--end",str(END),"--json"]
    assert demo.main(argv) == 0 and calls == ["alpaca"]
    import json
    assert json.loads(capsys.readouterr().out)["summary"]["sessions"] == 2
    calls.clear()
    assert demo.main(argv+["--compare"]) == 0 and calls == ["alpaca","yahoo"]
    assert "comparison" in json.loads(capsys.readouterr().out)


def test_benchmark_failure_preserves_actual_attempt_count():
    from test_alpaca import Session, NOW
    from financial_research_agent.providers.alpaca import AlpacaProvider
    from financial_research_agent.config import MarketDataSettings
    p = AlpacaProvider(MarketDataSettings(api_key_id="id", api_secret_key="secret"),
        session=Session(Response(page(token="next")), Response(page([bar("2026-10-12T04:00:00Z",106)])), Response({},403)),
        sleep=lambda _:None, now=lambda:NOW)
    result = MarketDataTool(p).compare_performance(action_id="a",ticker="GOOGL",benchmark="QQQ",start_date=START,end_date=END)
    assert not result.success and result.error.code == "ACCESS_DENIED" and result.metadata.api_call_count == 3
