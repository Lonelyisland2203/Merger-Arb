from __future__ import annotations

from fastapi import APIRouter, HTTPException

from deal_monitor.state.store import (
    get_deal,
    get_latest_prediction,
    latest_predictions_for_all_deals,
)

router = APIRouter()


@router.get("")
async def list_deals() -> list[dict]:
    rows = []
    for deal, prediction in await latest_predictions_for_all_deals(status="active"):
        rows.append({"deal": deal.model_dump(), "latest_prediction": prediction.model_dump() if prediction else None})
    return rows


@router.get("/{deal_id}")
async def get_deal_detail(deal_id: str) -> dict:
    deal = await get_deal(deal_id)
    if deal is None:
        raise HTTPException(status_code=404, detail="deal not found")
    prediction = await get_latest_prediction(deal_id)
    return {"deal": deal.model_dump(), "latest_prediction": prediction.model_dump() if prediction else None}
