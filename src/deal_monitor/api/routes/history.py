from __future__ import annotations

from fastapi import APIRouter, HTTPException

from deal_monitor.state.store import get_deal, get_factor_scores, get_prediction_history

router = APIRouter()


@router.get("/{deal_id}")
async def history(deal_id: str, limit: int = 100) -> dict:
    deal = await get_deal(deal_id)
    if deal is None:
        raise HTTPException(status_code=404, detail="deal not found")
    predictions = await get_prediction_history(deal_id, limit=limit)
    factors = {
        prediction.run_id: [
            factor.model_dump() for factor in await get_factor_scores(prediction.run_id, deal_id)
        ]
        for prediction in predictions
    }
    return {
        "deal": deal.model_dump(),
        "predictions": [prediction.model_dump() for prediction in predictions],
        "factor_scores": factors,
    }
