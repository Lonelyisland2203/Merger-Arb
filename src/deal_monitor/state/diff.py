from __future__ import annotations

from dataclasses import dataclass

from deal_monitor.state.store import get_factor_scores, get_prediction_history


@dataclass(frozen=True)
class PredictionDiff:
    deal_id: str
    p_factor_delta: float
    p_market_delta: float
    edge_delta: float
    archetype_changed: bool
    recommendation_changed: bool
    new_factors_with_evidence: list[str]
    factors_score_changes: dict[str, float]


async def compute_diff(deal_id: str) -> PredictionDiff | None:
    history = await get_prediction_history(deal_id, limit=2)
    if len(history) < 2:
        return None
    current, prior = history[0], history[1]
    current_factors = {
        factor.factor_name: factor for factor in await get_factor_scores(current.run_id, deal_id)
    }
    prior_factors = {
        factor.factor_name: factor for factor in await get_factor_scores(prior.run_id, deal_id)
    }
    names = set(current_factors) | set(prior_factors)
    factor_changes = {
        name: current_factors.get(name, prior_factors.get(name)).score
        - prior_factors.get(name, current_factors.get(name)).score
        for name in names
    }
    new_with_evidence = [
        name
        for name, factor in current_factors.items()
        if factor.evidence_source and name not in prior_factors
    ]
    return PredictionDiff(
        deal_id=deal_id,
        p_factor_delta=(current.p_factor or 0.0) - (prior.p_factor or 0.0),
        p_market_delta=(current.p_market or 0.0) - (prior.p_market or 0.0),
        edge_delta=(current.edge_pp or 0.0) - (prior.edge_pp or 0.0),
        archetype_changed=current.archetype != prior.archetype,
        recommendation_changed=current.recommendation != prior.recommendation,
        new_factors_with_evidence=new_with_evidence,
        factors_score_changes=factor_changes,
    )
