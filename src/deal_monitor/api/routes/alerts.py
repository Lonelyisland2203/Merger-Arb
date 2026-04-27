from __future__ import annotations

from fastapi import APIRouter

from deal_monitor.state.store import acknowledge_alert, list_alerts

router = APIRouter()


@router.get("")
async def alerts(unack_only: bool = True, limit: int = 50) -> list[dict]:
    return [alert.model_dump() for alert in await list_alerts(unacknowledged_only=unack_only, limit=limit)]


@router.post("/{alert_id}/ack")
async def ack_alert(alert_id: int) -> dict:
    await acknowledge_alert(alert_id)
    return {"status": "ok"}
