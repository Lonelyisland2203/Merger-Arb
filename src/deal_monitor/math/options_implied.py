"""Bimodal options-implied probability."""

import math

from scipy.optimize import brentq
from scipy.stats import norm


def bimodal_call_price(
    p: float,
    spot: float,
    offer: float,
    unaffected: float,
    sigma_pre: float,
    strike: float,
    T: float,
    r: float,
) -> float:
    success_call = max(0.0, offer - strike) * math.exp(-r * T)
    if sigma_pre <= 0 or T <= 0:
        fail_call = max(0.0, unaffected - strike) * math.exp(-r * T)
    else:
        d1 = (math.log(unaffected / strike) + (r + 0.5 * sigma_pre**2) * T) / (
            sigma_pre * math.sqrt(T)
        )
        d2 = d1 - sigma_pre * math.sqrt(T)
        fail_call = unaffected * norm.cdf(d1) - strike * math.exp(-r * T) * norm.cdf(d2)
    return p * success_call + (1 - p) * fail_call


def options_implied_probability(
    market_call_price: float,
    spot: float,
    offer: float,
    unaffected: float,
    sigma_pre: float,
    strike: float,
    T: float,
    r: float = 0.045,
) -> float | None:
    def objective(p: float) -> float:
        return bimodal_call_price(p, spot, offer, unaffected, sigma_pre, strike, T, r) - (
            market_call_price
        )

    try:
        return brentq(objective, 0.01, 0.99, xtol=1e-4, maxiter=100)
    except (ValueError, RuntimeError):
        return None
