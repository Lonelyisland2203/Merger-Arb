import pytest
from pydantic import ValidationError

from deal_monitor.math.economics import (
    DealEconomicsInput,
    compute_economics,
    market_implied_probability,
)


def test_ibm_red_hat_market_implied_probability_is_about_72_percent() -> None:
    out = compute_economics(
        DealEconomicsInput(
            target_price=169.63,
            cash_consideration=190.0,
            exchange_ratio=0.0,
            target_unaffected_price=116.68,
            days_to_close=120,
            trading_commission_per_share=0.0,
        )
    )

    p_market = market_implied_probability(out.upside, out.downside)

    assert p_market == pytest.approx(0.7222, abs=0.001)


def test_cash_stock_and_mixed_consideration() -> None:
    cash = compute_economics(
        DealEconomicsInput(
            target_price=95,
            cash_consideration=100,
            exchange_ratio=0,
            target_unaffected_price=70,
            days_to_close=100,
            trading_commission_per_share=0,
        )
    )
    stock = compute_economics(
        DealEconomicsInput(
            target_price=95,
            acquirer_price=40,
            cash_consideration=0,
            exchange_ratio=2.5,
            target_unaffected_price=70,
            days_to_close=100,
            trading_commission_per_share=0,
        )
    )
    mixed = compute_economics(
        DealEconomicsInput(
            target_price=95,
            acquirer_price=40,
            cash_consideration=20,
            exchange_ratio=2.0,
            target_unaffected_price=70,
            days_to_close=100,
            trading_commission_per_share=0,
        )
    )

    assert cash.merger_consideration == 100
    assert stock.merger_consideration == 100
    assert mixed.merger_consideration == 100


def test_zero_days_to_close_is_invalid() -> None:
    with pytest.raises(ValidationError):
        DealEconomicsInput(
            target_price=10,
            cash_consideration=11,
            exchange_ratio=0,
            target_unaffected_price=8,
            days_to_close=0,
        )


def test_negative_spread_is_allowed() -> None:
    out = compute_economics(
        DealEconomicsInput(
            target_price=105,
            cash_consideration=100,
            exchange_ratio=0,
            target_unaffected_price=70,
            days_to_close=90,
            trading_commission_per_share=0,
        )
    )

    assert out.gross_spread == -5
    assert out.upside == -5


def test_market_implied_probability_rejects_invalid_asymmetry() -> None:
    with pytest.raises(ValueError, match="Upside \\+ Downside"):
        market_implied_probability(-1, 1)
