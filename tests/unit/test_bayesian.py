import pytest

from deal_monitor.math.bayesian import (
    LOG_ODDS_CAP,
    PROB_CEILING,
    FactorScore,
    bayesian_update,
    expected_value,
    logit,
    sigmoid,
)


def test_logit_sigmoid_roundtrip() -> None:
    assert sigmoid(logit(0.37)) == pytest.approx(0.37)


def test_zero_factors_leave_prior_unchanged() -> None:
    posterior, adjustment = bayesian_update(0.94, [])

    assert posterior == pytest.approx(0.94)
    assert adjustment == 0


def test_positive_factor_updates_prior() -> None:
    posterior, adjustment = bayesian_update(
        0.94, [FactorScore(name="reg_primary", score=1.0, weight_cap=2.0)]
    )

    assert posterior == pytest.approx(0.9771, abs=0.001)
    assert adjustment == 1.0


def test_total_adjustment_is_capped() -> None:
    posterior, adjustment = bayesian_update(
        0.5,
        [
            FactorScore(name="a", score=2.0, weight_cap=2.0),
            FactorScore(name="b", score=2.0, weight_cap=2.0),
        ],
    )

    assert adjustment == LOG_ODDS_CAP
    assert posterior == pytest.approx(sigmoid(LOG_ODDS_CAP))


def test_factor_score_over_cap_raises() -> None:
    with pytest.raises(ValueError, match="exceeds cap"):
        bayesian_update(0.5, [FactorScore(name="x", score=1.1, weight_cap=1.0)])


def test_probability_ceiling_is_enforced() -> None:
    posterior, _ = bayesian_update(
        0.94,
        [
            FactorScore(name="a", score=2.0, weight_cap=2.0),
            FactorScore(name="b", score=2.0, weight_cap=2.0),
        ],
    )

    assert posterior == PROB_CEILING


def test_expected_value() -> None:
    assert expected_value(0.7, upside=10, downside=5) == pytest.approx(5.5)
