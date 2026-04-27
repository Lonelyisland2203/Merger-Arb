"""Bayesian log-odds update for deal close probability."""

import math
from dataclasses import dataclass

LOG_ODDS_CAP = 3.0
PROB_FLOOR = 0.02
PROB_CEILING = 0.98


@dataclass(frozen=True)
class FactorScore:
    name: str
    score: float
    weight_cap: float


def logit(p: float) -> float:
    if not 0 < p < 1:
        raise ValueError(f"p must be in (0,1), got {p}")
    return math.log(p / (1 - p))


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1 / (1 + z)
    z = math.exp(x)
    return z / (1 + z)


def bayesian_update(prior: float, factors: list[FactorScore]) -> tuple[float, float]:
    for factor in factors:
        if abs(factor.score) > factor.weight_cap:
            raise ValueError(
                f"Factor {factor.name} score {factor.score} exceeds cap {factor.weight_cap}"
            )
    total = sum(factor.score for factor in factors)
    capped = max(-LOG_ODDS_CAP, min(LOG_ODDS_CAP, total))
    posterior = sigmoid(logit(prior) + capped)
    return max(PROB_FLOOR, min(PROB_CEILING, posterior)), capped


def expected_value(p: float, upside: float, downside: float) -> float:
    return p * upside - (1 - p) * downside
