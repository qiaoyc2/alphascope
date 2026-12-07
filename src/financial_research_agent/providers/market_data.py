"""Provider-neutral daily market data contracts."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Literal, Protocol, Self

from pydantic import Field, HttpUrl, field_validator, model_validator

from financial_research_agent.models import NonEmptyStr, ResearchModel


class MarketDataErrorCode(StrEnum):
    MISSING_CREDENTIALS = "MISSING_CREDENTIALS"
    AUTHENTICATION_FAILED = "AUTHENTICATION_FAILED"
    ACCESS_DENIED = "ACCESS_DENIED"
    INVALID_CONFIGURATION = "INVALID_CONFIGURATION"
    UNSUPPORTED_ADJUSTMENT = "UNSUPPORTED_ADJUSTMENT"
    PAGINATION_FAILED = "PAGINATION_FAILED"
    INVALID_TICKER = "INVALID_TICKER"
    INVALID_DATE_RANGE = "INVALID_DATE_RANGE"
    NO_DATA = "NO_DATA"
    PROVIDER_UNAVAILABLE = "PROVIDER_UNAVAILABLE"
    RATE_LIMITED = "RATE_LIMITED"
    INVALID_PROVIDER_DATA = "INVALID_PROVIDER_DATA"
    NO_OVERLAP = "NO_OVERLAP"
    INVALID_PRICE_BASIS = "INVALID_PRICE_BASIS"


class MarketDataError(Exception):
    def __init__(self, code: MarketDataErrorCode, message: str, *, retryable: bool = False, request_count: int | None = None):
        super().__init__(message)
        self.code = code
        self.retryable = retryable
        self.request_count = request_count


class PriceBasis(StrEnum):
    RAW_CLOSE = "raw_close"
    ADJUSTED_CLOSE = "adjusted_close"


class PriceHistoryRequest(ResearchModel):
    """Both dates are inclusive at this boundary."""

    ticker: str = Field(min_length=1, max_length=20, pattern=r"^\^?[A-Z0-9][A-Z0-9.^=-]*$")
    start_date: date
    end_date: date

    @field_validator("ticker", mode="before")
    @classmethod
    def normalize_ticker(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @model_validator(mode="after")
    def check_dates(self) -> Self:
        if self.start_date > self.end_date or self.end_date == date.max:
            raise ValueError("invalid inclusive date range")
        return self


class PriceBar(ResearchModel):
    trading_date: date
    open: float = Field(gt=0, allow_inf_nan=False)
    high: float = Field(gt=0, allow_inf_nan=False)
    low: float = Field(gt=0, allow_inf_nan=False)
    close: float = Field(gt=0, allow_inf_nan=False)
    adjusted_close: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    timestamp: datetime | None = None
    volume: int = Field(ge=0)

    @model_validator(mode="after")
    def check_ohlc(self) -> Self:
        if self.low > min(self.open, self.close) or self.high < max(self.open, self.close):
            raise ValueError("OHLC values are inconsistent")
        if self.high < self.low:
            raise ValueError("high is below low")
        return self


class PriceHistory(ResearchModel):
    ticker: NonEmptyStr
    requested_start_date: date
    requested_end_date: date
    actual_start_date: date
    actual_end_date: date
    bars: list[PriceBar] = Field(min_length=1)
    currency: str | None = None
    provider: NonEmptyStr
    source_url: HttpUrl
    retrieved_at: datetime
    adjustment_policy: NonEmptyStr
    ohlc_basis: Literal["raw", "adjusted"] = "raw"
    adjustment_mode: str | None = None
    raw_methodology: str | None = None
    adjusted_methodology: str | None = None
    volume_adjustment: str | None = None
    requested_feed: str | None = None
    actual_feed: str | None = None
    feed_confirmation: str | None = None
    market_timezone: str | None = None
    coverage_warnings: list[str] = Field(default_factory=list)
    calendar_completeness: Literal["unverified"] = "unverified"
    pagination_complete: bool | None = None
    request_count: int | None = Field(default=None, ge=0)
    request_parameters: dict[str, str | int] = Field(default_factory=dict)

    @model_validator(mode="after")
    def check_sessions(self) -> Self:
        if self.ohlc_basis == "adjusted" and any(bar.adjusted_close is not None for bar in self.bars):
            raise ValueError("adjusted OHLC must not carry a second adjusted close")
        if self.ohlc_basis == "raw" and self.adjustment_mode != "raw" and any(bar.adjusted_close is None for bar in self.bars):
            raise ValueError("separate adjusted close required unless explicitly raw-only")
        if self.adjustment_mode == "raw" and self.ohlc_basis != "raw":
            raise ValueError("raw adjustment requires raw OHLC")
        if self.adjustment_mode == "all" and self.ohlc_basis != "adjusted":
            raise ValueError("all adjustment requires adjusted OHLC")
        dates = [bar.trading_date for bar in self.bars]
        if dates != sorted(set(dates)):
            raise ValueError("trading dates must be unique and chronological")
        if dates[0] != self.actual_start_date or dates[-1] != self.actual_end_date:
            raise ValueError("actual dates must match the first and last bars")
        if not (self.requested_start_date <= dates[0] <= dates[-1] <= self.requested_end_date):
            raise ValueError("trading dates fall outside the requested period")
        return self

    def closes(self, basis: PriceBasis) -> dict[date, float]:
        basis = PriceBasis(basis)
        if basis is PriceBasis.RAW_CLOSE and self.ohlc_basis != "raw":
            raise MarketDataError(MarketDataErrorCode.INVALID_PRICE_BASIS, "Raw closes unavailable in adjusted OHLC")
        field = "close" if basis is PriceBasis.RAW_CLOSE or self.ohlc_basis == "adjusted" else "adjusted_close"
        values = {bar.trading_date: getattr(bar, field) for bar in self.bars}
        if any(value is None for value in values.values()):
            raise MarketDataError(MarketDataErrorCode.INVALID_PRICE_BASIS, "Requested closing-price basis unavailable")
        return values

    @property
    def default_price_basis(self) -> PriceBasis:
        return PriceBasis.RAW_CLOSE if self.adjustment_mode == "raw" else PriceBasis.ADJUSTED_CLOSE

    def methodology(self, basis: PriceBasis) -> str:
        # Legacy captures retain their exact declared policy, never an inferred equivalence.
        return (self.raw_methodology if basis is PriceBasis.RAW_CLOSE else self.adjusted_methodology) or self.adjustment_policy


class MarketDataProvider(Protocol):
    def get_price_history(self, request: PriceHistoryRequest) -> PriceHistory: ...
