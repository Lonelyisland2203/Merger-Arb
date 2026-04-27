from __future__ import annotations

import json

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from deal_monitor.config import get_settings
from deal_monitor.state.diff import compute_diff
from deal_monitor.state.models import AlertWrite
from deal_monitor.state.store import dumps_payload, write_alert

SEVERITY_PREFIX = {"info": "[INFO]", "warn": "[WARN]", "critical": "[CRITICAL]"}


async def detect_alerts(deal_id: str, current_prediction: dict) -> list[dict]:
    diff = await compute_diff(deal_id)
    if diff is None:
        return []
    settings = get_settings()
    alerts: list[dict] = []
    threshold = settings.alert_threshold_pp / 100
    if abs(diff.p_factor_delta) > threshold:
        severity = "critical" if abs(diff.p_factor_delta) > 0.10 else "warn"
        alerts.append(
            {
                "alert_type": "prob_move",
                "severity": severity,
                "payload": {
                    "delta_pp": diff.p_factor_delta * 100,
                    "current_p": current_prediction.get("p_factor"),
                    "factors_changed": diff.factors_score_changes,
                },
            }
        )
    if diff.archetype_changed:
        alerts.append(
            {
                "alert_type": "archetype_downgrade",
                "severity": "warn",
                "payload": {"deal_id": deal_id, "message": "Archetype changed"},
            }
        )
    if diff.recommendation_changed:
        alerts.append(
            {
                "alert_type": "recommendation_change",
                "severity": "warn",
                "payload": {"deal_id": deal_id, "message": "Recommendation changed"},
            }
        )
    return alerts


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8), reraise=True)
async def fire_slack(alert: dict, deal_id: str) -> None:
    settings = get_settings()
    prefix = SEVERITY_PREFIX[alert["severity"]]
    text = (
        f"{prefix} *{alert['alert_type']}* - {deal_id}\n"
        f"```{json.dumps(alert['payload'], indent=2, default=str)}```"
    )
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(settings.slack_webhook_url, json={"text": text})
        response.raise_for_status()


async def process_alerts(deal_id: str, current_prediction: dict) -> list[dict]:
    alerts = await detect_alerts(deal_id, current_prediction)
    for alert in alerts:
        await write_alert(
            AlertWrite(
                deal_id=deal_id,
                alert_type=alert["alert_type"],
                severity=alert["severity"],
                payload=dumps_payload(alert["payload"]),
            )
        )
        await fire_slack(alert, deal_id)
    return alerts
