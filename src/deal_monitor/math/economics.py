"""Deal economics: spread, IRR, upside/downside."""

from pydantic import BaseModel, Field


class DealEconomicsInput(BaseModel):
    target_price: float = Field(gt=0)
    acquirer_price: float | None = Field(default=None, gt=0)
    cash_consideration: float = Field(ge=0)
    exchange_ratio: float = Field(ge=0)
    net_dividends_to_arb: float = 0.0
    target_unaffected_price: float = Field(gt=0)
    days_to_close: int = Field(gt=0)
    short_borrow_cost_pct: float = Field(default=0.0, ge=0)
    trading_commission_per_share: float = Field(default=0.01, ge=0)


class DealEconomicsOutput(BaseModel):
    merger_consideration: float
    gross_spread: float
    gross_spread_pct: float
    net_spread: float
    net_spread_pct: float
    annualized_irr: float
    upside: float
    downside: float


def compute_economics(inp: DealEconomicsInput) -> DealEconomicsOutput:
    consideration = (
        inp.cash_consideration
        + (inp.exchange_ratio * (inp.acquirer_price or 0.0))
        + inp.net_dividends_to_arb
    )
    gross_spread = consideration - inp.target_price
    borrow_cost_dollars = (
        inp.target_price * (inp.short_borrow_cost_pct / 100) * (inp.days_to_close / 365)
    )
    net_spread = gross_spread - borrow_cost_dollars - inp.trading_commission_per_share
    annualized_irr = (1 + net_spread / inp.target_price) ** (365 / inp.days_to_close) - 1
    upside = consideration - inp.target_price
    downside = inp.target_price - inp.target_unaffected_price
    return DealEconomicsOutput(
        merger_consideration=consideration,
        gross_spread=gross_spread,
        gross_spread_pct=gross_spread / inp.target_price,
        net_spread=net_spread,
        net_spread_pct=net_spread / inp.target_price,
        annualized_irr=annualized_irr,
        upside=upside,
        downside=downside,
    )


def market_implied_probability(upside: float, downside: float) -> float:
    if upside + downside <= 0:
        raise ValueError("Upside + Downside must be positive")
    return downside / (upside + downside)
