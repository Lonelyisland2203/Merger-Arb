from __future__ import annotations

from fastapi import APIRouter

from deal_monitor.state.store import list_latest_calibration

router = APIRouter()


@router.get("")
async def calibration() -> list[dict]:
    return [row.model_dump() for row in await list_latest_calibration()]
