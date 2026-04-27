import math

import pytest

from deal_monitor.math.options_implied import bimodal_call_price, options_implied_probability


def test_success_branch_prices_to_discounted_intrinsic_value() -> None:
    price = bimodal_call_price(
        p=1.0,
        spot=95,
        offer=100,
        unaffected=70,
        sigma_pre=0.2,
        strike=90,
        T=0.5,
        r=0.04,
    )

    assert price == pytest.approx((100 - 90) * math.exp(-0.04 * 0.5))


def test_failure_branch_prices_to_black_scholes_call() -> None:
    price = bimodal_call_price(
        p=0.0,
        spot=95,
        offer=100,
        unaffected=70,
        sigma_pre=0.2,
        strike=70,
        T=1.0,
        r=0.04,
    )

    assert price > 0
    assert price < 10


def test_solver_recovers_probability() -> None:
    market = bimodal_call_price(
        p=0.73,
        spot=95,
        offer=100,
        unaffected=70,
        sigma_pre=0.25,
        strike=95,
        T=0.75,
        r=0.045,
    )

    solved = options_implied_probability(
        market_call_price=market,
        spot=95,
        offer=100,
        unaffected=70,
        sigma_pre=0.25,
        strike=95,
        T=0.75,
        r=0.045,
    )

    assert solved == pytest.approx(0.73, abs=1e-4)
