"""Read-only v2 historical daily bars. No account, trading, or billing endpoints."""
from __future__ import annotations

import json
import math
import re
import time
from datetime import datetime, time as day_time, timedelta
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import requests
from pydantic import ValidationError

from financial_research_agent.execution import check_provider_cancellation
from financial_research_agent.config import MarketDataSettings
from financial_research_agent.models import utc_now
from financial_research_agent.providers.market_data import (
    MarketDataError, MarketDataErrorCode as Code, PriceBar, PriceHistory, PriceHistoryRequest,
)

NEW_YORK = ZoneInfo("America/New_York")
MAX_RESPONSE_BYTES = 8_000_000


class AlpacaProvider:
    name = "alpaca"

    def __init__(self, settings: MarketDataSettings, *, session=None, sleep=time.sleep, now=utc_now):
        self.settings = MarketDataSettings.model_validate(settings.model_dump())
        self.session = session or requests.Session()
        self._sleep, self._now = sleep, now
        self._last_request_at: float | None = None
        self._count = 0

    def close(self):
        self.session.close()

    def _error(self, code, message, *, retryable=False):
        return MarketDataError(code, message, retryable=retryable, request_count=self._count)

    def _page(self, url, params):
        headers = {
            "APCA-API-KEY-ID": self.settings.api_key_id.get_secret_value(),
            "APCA-API-SECRET-KEY": self.settings.api_secret_key.get_secret_value(),
            "Accept": "application/json",
        }
        for attempt in range(self.settings.max_retries + 1):
            check_provider_cancellation()
            # Stay below Basic's documented 200 requests/minute for this provider instance.
            if self._last_request_at is not None:
                self._sleep(max(0, 0.31 - (time.monotonic() - self._last_request_at)))
            self._last_request_at = time.monotonic()
            self._count += 1
            delay = min(2.0, 0.5 * 2**attempt)
            try:
                with self.session.get(url, params=params, headers=headers,
                                      timeout=self.settings.timeout_seconds,
                                      allow_redirects=False, stream=True) as response:
                    status = response.status_code
                    if status == 401:
                        raise self._error(Code.AUTHENTICATION_FAILED, "Alpaca rejected authentication")
                    if status == 403:
                        raise self._error(Code.ACCESS_DENIED, "Alpaca denied access: verify credentials and feed entitlement locally")
                    if status == 429:
                        failure = self._error(Code.RATE_LIMITED, "Alpaca rate limited the request", retryable=True)
                        try:
                            requested_delay = float(response.headers.get("Retry-After", delay))
                        except (ValueError, TypeError):
                            requested_delay = delay
                        # Do not retry before a long server-requested delay; let the caller retry later.
                        if not math.isfinite(requested_delay) or requested_delay > 5:
                            raise failure
                        delay = max(delay, requested_delay)
                    elif status >= 500:
                        failure = self._error(Code.PROVIDER_UNAVAILABLE, "Alpaca server failure", retryable=True)
                    elif status in (400, 422):
                        # Inspect only to categorize; never retain provider error text.
                        code = Code.INVALID_CONFIGURATION
                        try:
                            error_bytes = bytearray()
                            for chunk in response.iter_content(chunk_size=4096):
                                error_bytes.extend(chunk)
                                if len(error_bytes) > 8192:
                                    break
                            if b"adjustment" in bytes(error_bytes[:8192]).lower():
                                code = Code.UNSUPPORTED_ADJUSTMENT
                        except (ValueError, TypeError):
                            pass
                        raise self._error(code, "Alpaca rejected the symbol, dates, feed or adjustment parameters")
                    elif status != 200:
                        raise self._error(Code.INVALID_PROVIDER_DATA, "Unexpected Alpaca HTTP status; redirects are disabled")
                    else:
                        chunks, size = [], 0
                        for chunk in response.iter_content(chunk_size=65536):
                            size += len(chunk)
                            if size > MAX_RESPONSE_BYTES:
                                raise self._error(Code.INVALID_PROVIDER_DATA, "Alpaca page exceeded response size bound")
                            chunks.append(chunk)
                        try:
                            return json.loads(b"".join(chunks))
                        except (ValueError, UnicodeError):
                            raise self._error(Code.INVALID_PROVIDER_DATA, "Malformed Alpaca JSON") from None
            except requests.RequestException:
                # Never include exception/response text: it can contain authentication details.
                failure = self._error(Code.PROVIDER_UNAVAILABLE, "Alpaca request failed or timed out", retryable=True)
            if attempt == self.settings.max_retries:
                raise failure
            self._sleep(delay)
        raise AssertionError("unreachable")

    def get_price_history(self, request: PriceHistoryRequest) -> PriceHistory:
        self._count = 0
        try:
            request = PriceHistoryRequest.model_validate(request)
        except ValidationError as exc:
            code = Code.INVALID_TICKER if any(e["loc"] == ("ticker",) for e in exc.errors()) else Code.INVALID_DATE_RANGE
            raise self._error(code, "Invalid Alpaca history request") from None
        if not re.fullmatch(r"[A-Z][A-Z0-9.\-]{0,19}", request.ticker):
            raise self._error(Code.INVALID_TICKER, "Alpaca requires a US stock or ETF symbol")
        if not all((self.settings.api_key_id.get_secret_value().strip(), self.settings.api_secret_key.get_secret_value().strip())):
            raise self._error(Code.MISSING_CREDENTIALS, "Set ALPACA_API_KEY_ID and ALPACA_API_SECRET_KEY in the local .env or environment")
        start = datetime.combine(request.start_date, day_time.min, NEW_YORK)
        end = datetime.combine(request.end_date, day_time.max, NEW_YORK)
        if end > self._now() - timedelta(minutes=15):
            raise self._error(Code.ACCESS_DENIED, "Free-first daily history requires an interval ending at least 15 minutes ago; choose a completed historical day")
        params = {"timeframe": "1Day", "start": start.isoformat(), "end": end.isoformat(),
                  "feed": self.settings.feed, "adjustment": self.settings.adjustment,
                  "limit": self.settings.page_limit, "sort": "asc", "currency": "USD", "asof": "-"}
        url = f"https://data.alpaca.markets/v2/stocks/{request.ticker}/bars"
        source_url = url + "?" + urlencode(params)
        bars, tokens, warnings = {}, set(), []
        previous = None
        for _ in range(self.settings.max_pages):
            payload = self._page(url, params)
            if (not isinstance(payload, dict) or payload.get("symbol") != request.ticker
                    or "bars" not in payload or "next_page_token" not in payload
                    or not isinstance(payload["bars"], (list, type(None)))):
                raise self._error(Code.INVALID_PROVIDER_DATA, "Unrecognized Alpaca single-symbol bars response")
            for item in payload["bars"] or []:
                try:
                    if not isinstance(item, dict) or not isinstance(item.get("t"), str):
                        raise ValueError("invalid bar")
                    timestamp = datetime.fromisoformat(item["t"].replace("Z", "+00:00"))
                    if timestamp.tzinfo is None:
                        raise ValueError("timestamp lacks offset")
                    trading_date = timestamp.astimezone(NEW_YORK).date()
                    if not request.start_date <= trading_date <= request.end_date:
                        raise ValueError("bar outside interval")
                    values = [item[key] for key in ("o", "h", "l", "c", "v")]
                    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in values):
                        raise ValueError("nonnumeric bar")
                    if values[-1] < 0 or int(values[-1]) != values[-1]:
                        raise ValueError("invalid volume")
                    bar = PriceBar(trading_date=trading_date, timestamp=timestamp,
                                   open=values[0], high=values[1], low=values[2], close=values[3], volume=int(values[4]))
                except (KeyError, TypeError, ValueError, OverflowError):
                    raise self._error(Code.INVALID_PROVIDER_DATA, "Malformed Alpaca daily OHLCV bar") from None
                if trading_date in bars:
                    if bars[trading_date] != bar:
                        raise self._error(Code.INVALID_PROVIDER_DATA, "Conflicting duplicate Alpaca daily bar")
                    warnings.append("Identical duplicate daily bars deduplicated.")
                if previous is not None and timestamp < previous:
                    warnings.append("Out-of-order provider bars normalized chronologically.")
                previous = timestamp
                bars[trading_date] = bar
            token = payload["next_page_token"]
            if token is None:
                break
            if not isinstance(token, str) or not token or len(token) > 4096 or token in tokens:
                raise self._error(Code.PAGINATION_FAILED, "Invalid or repeated Alpaca page token")
            tokens.add(token)
            params["page_token"] = token
        else:
            raise self._error(Code.PAGINATION_FAILED, "Alpaca pagination exceeded the configured bound")
        if not bars:
            raise self._error(Code.NO_DATA, "No Alpaca daily bars for this symbol and interval (including nontrading intervals)")
        ordered = [bars[day] for day in sorted(bars)]
        warnings.append("Trading-calendar completeness unverified; holidays, partial sessions and absent bars are not inferred.")
        if self.settings.feed == "iex":
            warnings.append("IEX covers one exchange; its volume is not consolidated US market volume.")
        if ordered[0].trading_date != request.start_date or ordered[-1].trading_date != request.end_date:
            warnings.append("Returned endpoints differ from requested calendar dates; nontrading days or missing coverage may explain this.")
        if any((b.trading_date - a.trading_date).days > 4 for a, b in zip(ordered, ordered[1:])):
            warnings.append("Calendar gap longer than four days; inspect missing coverage or market closures.")
        raw = self.settings.adjustment == "raw"
        return PriceHistory(
            ticker=request.ticker, requested_start_date=request.start_date, requested_end_date=request.end_date,
            actual_start_date=ordered[0].trading_date, actual_end_date=ordered[-1].trading_date,
            bars=ordered, currency="USD", provider=self.name, source_url=source_url, retrieved_at=self._now(),
            adjustment_policy="alpaca_v2_raw" if raw else "alpaca_v2_split_dividend_spin_off_adjusted_ohlc",
            ohlc_basis="raw" if raw else "adjusted", adjustment_mode=self.settings.adjustment,
            raw_methodology="unadjusted" if raw else None,
            adjusted_methodology=None if raw else "alpaca_v2_split_dividend_spin_off",
            volume_adjustment="unadjusted" if raw else "split-adjusted; dividend and spin-off adjustments apply to prices",
            requested_feed=self.settings.feed, actual_feed=None,
            feed_confirmation="Explicit feed parameter accepted; response does not independently echo feed",
            market_timezone="America/New_York", coverage_warnings=list(dict.fromkeys(warnings)),
            pagination_complete=True, request_count=self._count,
            request_parameters={k: v for k, v in params.items() if k != "page_token"},
        )
