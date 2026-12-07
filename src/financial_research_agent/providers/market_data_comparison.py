"""Deterministic comparisons of normalized captures; never select a winner."""
from __future__ import annotations

from datetime import date

from pydantic import Field

from financial_research_agent.models import ResearchModel
from financial_research_agent.providers.market_data import MarketDataError, PriceBasis, PriceHistory
from financial_research_agent.tools.calculator import percentage_return, relative_performance


class ComparisonThresholds(ResearchModel):
    close_difference_pct: float = Field(default=1.0, ge=0, allow_inf_nan=False)
    return_difference_percentage_points: float = Field(default=0.5, ge=0, allow_inf_nan=False)
    suspicious_gap_calendar_days: int = Field(default=4, ge=1)


class ProviderComparison(ResearchModel):
    ticker: str
    requested_start_date: date
    requested_end_date: date
    common_trading_dates: list[date]
    left_only_dates: list[date]
    right_only_dates: list[date]
    comparable: bool
    adjustment_comparison_status: str
    endpoint_closing_price_differences: list[dict] = Field(default_factory=list)
    left_return_pct: float | None = None
    right_return_pct: float | None = None
    return_difference_percentage_points: float | None = None
    warnings: list[str]
    thresholds: ComparisonThresholds
    left_provenance: dict
    right_provenance: dict


def compare_providers(left: PriceHistory, right: PriceHistory, *, basis: PriceBasis = PriceBasis.ADJUSTED_CLOSE,
                      thresholds: ComparisonThresholds | None = None) -> ProviderComparison:
    # Round-trip to reject mutated captures, duplicates and inconsistent coverage boundaries.
    left = PriceHistory.model_validate(left.model_dump())
    right = PriceHistory.model_validate(right.model_dump())
    thresholds = thresholds or ComparisonThresholds()
    basis = PriceBasis(basis)
    same_scope = (left.ticker, left.requested_start_date, left.requested_end_date) == (
        right.ticker, right.requested_start_date, right.requested_end_date)
    ld, rd = {b.trading_date for b in left.bars}, {b.trading_date for b in right.bars}
    common = sorted(ld & rd)
    warnings = list(dict.fromkeys(left.coverage_warnings + right.coverage_warnings))
    warnings.append("Agreement does not prove independent verification; upstream market sources may overlap.")
    compatible = left.methodology(basis) == right.methodology(basis)
    status = "same declared methodology" if compatible else "methodologies differ or equivalence is unverified"
    try:
        lp, rp = left.closes(basis), right.closes(basis)
    except MarketDataError:
        compatible = False
        status = "requested raw/adjusted price basis unavailable"
        lp, rp = {}, {}
    feeds_equal = (left.actual_feed or left.requested_feed) == (right.actual_feed or right.requested_feed)
    currencies_equal = left.currency is not None and left.currency == right.currency
    if not same_scope:
        warnings.append("Ticker or requested interval differs; comparison is out of scope.")
    if not compatible:
        warnings.append("Expected methodological differences: no price discrepancy or return-difference metric calculated.")
    if not feeds_equal:
        warnings.append("Feed coverage differs or is unconfirmed across providers; exchange coverage can explain prices and volume.")
    if not currencies_equal:
        warnings.append("Currency differs or is unknown.")
    if ld != rd:
        warnings.append("Providers returned different session dates; one-sided dates are missing coverage candidates, not proven errors.")
    for history in (left, right):
        if any((b.trading_date - a.trading_date).days > thresholds.suspicious_gap_calendar_days
               for a, b in zip(history.bars, history.bars[1:])):
            warnings.append(f"{history.provider}: suspicious calendar gap; market closures have not been excluded.")
    comparable = same_scope and compatible and feeds_equal and currencies_equal and len(common) >= 2
    if len(common) < 2:
        warnings.append("At least two common sessions are required for an interval-return comparison.")
    result = ProviderComparison(
        ticker=left.ticker, requested_start_date=left.requested_start_date, requested_end_date=left.requested_end_date,
        common_trading_dates=common, left_only_dates=sorted(ld-rd), right_only_dates=sorted(rd-ld),
        comparable=comparable, adjustment_comparison_status=status, warnings=warnings, thresholds=thresholds,
        left_provenance=left.model_dump(mode="json", exclude={"bars"}),
        right_provenance=right.model_dump(mode="json", exclude={"bars"}),
    )
    if comparable:
        for day in (common[0], common[-1]):
            difference = lp[day] - rp[day]
            pct = difference / rp[day] * 100
            result.endpoint_closing_price_differences.append({"trading_date": str(day),
                "left_close": lp[day], "right_close": rp[day], "left_minus_right": difference,
                "difference_pct_of_right": pct})
            if abs(pct) > thresholds.close_difference_pct:
                result.warnings.append(f"{day}: closing-price difference exceeds configured threshold; cause unexplained.")
        result.left_return_pct = percentage_return(lp[common[0]], lp[common[-1]])
        result.right_return_pct = percentage_return(rp[common[0]], rp[common[-1]])
        result.return_difference_percentage_points = relative_performance(result.left_return_pct, result.right_return_pct)
        if abs(result.return_difference_percentage_points) > thresholds.return_difference_percentage_points:
            result.warnings.append("Return difference exceeds configured percentage-point threshold; neither provider is declared wrong.")
    return result
