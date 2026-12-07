"""Bounded historical retrieval; a second provider requires --compare."""
from __future__ import annotations

import argparse
import json
from datetime import date

from pydantic import ValidationError

from financial_research_agent.config import create_market_data_provider, load_market_data_settings
from financial_research_agent.providers.market_data import MarketDataError, PriceBasis, PriceHistoryRequest
from financial_research_agent.providers.market_data_comparison import ComparisonThresholds, compare_providers
from financial_research_agent.tools.calculator import percentage_return


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticker", default="GOOGL")
    parser.add_argument("--start", required=True, type=date.fromisoformat)
    parser.add_argument("--end", required=True, type=date.fromisoformat)
    parser.add_argument("--provider", choices=("alpaca", "yahoo"))
    parser.add_argument("--feed", choices=("sip", "iex"))
    parser.add_argument("--adjustment", choices=("raw", "all"))
    parser.add_argument("--basis", choices=[b.value for b in PriceBasis])
    parser.add_argument("--compare", action="store_true", help="Explicitly retrieve the other provider")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--close-warning-pct", type=float, default=1.0)
    parser.add_argument("--return-warning-pp", type=float, default=0.5)
    args = parser.parse_args(argv)
    providers = []
    try:
        settings = load_market_data_settings()
        overrides = {k: v for k, v in {"provider": args.provider, "feed": args.feed,
                                     "adjustment": args.adjustment}.items() if v is not None}
        settings = type(settings).model_validate(settings.model_dump() | overrides)
        thresholds = ComparisonThresholds(close_difference_pct=args.close_warning_pct,
                                         return_difference_percentage_points=args.return_warning_pp)
        request = PriceHistoryRequest(ticker=args.ticker, start_date=args.start, end_date=args.end)
        provider = create_market_data_provider(settings)
        providers.append(provider)
        history = provider.get_price_history(request)
        basis = PriceBasis(args.basis) if args.basis else history.default_price_basis
        prices = history.closes(basis)
        first, last = prices[history.actual_start_date], prices[history.actual_end_date]
        payload = {"history": history.model_dump(mode="json"), "summary": {
            "selected_provider": history.provider, "feed": history.actual_feed or history.requested_feed,
            "adjustment": history.adjustment_mode or history.adjustment_policy, "price_basis": basis.value,
            "sessions": len(history.bars), "start_price": first, "end_price": last,
            "interval_return_pct": percentage_return(first, last) if len(history.bars) >= 2 else None}}
        if args.compare:
            other = "yahoo" if settings.provider == "alpaca" else "alpaca"
            second = create_market_data_provider(type(settings).model_validate(settings.model_dump() | {"provider": other}))
            providers.append(second)
            try:
                second_history = second.get_price_history(request)
                payload["comparison"] = compare_providers(history, second_history, basis=basis,
                                                           thresholds=thresholds).model_dump(mode="json")
                payload["comparison_history"] = second_history.model_dump(mode="json")
            except MarketDataError as exc:
                payload["comparison_error"] = {"code": str(exc.code), "message": str(exc)}
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(json.dumps(payload["summary"], indent=2))
            print(f"Observed dates: {history.actual_start_date} to {history.actual_end_date}")
            for warning in history.coverage_warnings:
                print(f"Warning: {warning}")
            print(f"Source: {history.source_url}\nRetrieved: {history.retrieved_at.isoformat()}")
            print(f"Feed confirmation: {history.feed_confirmation or 'not supplied'}")
            if "comparison" in payload:
                print("Cross-provider comparison:")
                print(json.dumps(payload["comparison"], indent=2))
            if "comparison_error" in payload:
                print(json.dumps(payload["comparison_error"]))
        return 1 if "comparison_error" in payload else 0
    except MarketDataError as exc:
        print(json.dumps({"error": str(exc.code), "message": str(exc)}) if args.json else f"{exc.code}: {exc}")
        return 1
    except ValidationError:
        print("Invalid market-data configuration or request; check local settings, symbols and dates.")
        return 1
    finally:
        for provider in providers:
            if hasattr(provider, "close"):
                provider.close()


if __name__ == "__main__":
    raise SystemExit(main())
