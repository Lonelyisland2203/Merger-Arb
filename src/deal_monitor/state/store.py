from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import AsyncIterator, Iterable
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import aiosqlite

from deal_monitor.config import get_settings
from deal_monitor.state.models import (
    Alert,
    AlertWrite,
    CalibrationRun,
    Deal,
    DealCreate,
    EvidenceItem,
    FactorScoreRead,
    FactorScoreWrite,
    Prediction,
    PredictionWrite,
)

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def _db_path() -> Path:
    path = get_settings().db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@asynccontextmanager
async def get_db() -> AsyncIterator[aiosqlite.Connection]:
    db = await aiosqlite.connect(_db_path())
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys = ON")
    try:
        yield db
        await db.commit()
    finally:
        await db.close()


async def init_db() -> None:
    async with get_db() as db:
        await db.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def _serialize(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, bool):
        return int(value)
    return value


def _row_dict(row: aiosqlite.Row) -> dict[str, Any]:
    return dict(row)


def _parse_dt(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    text = str(value)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def _parse_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    return date.fromisoformat(str(value)[:10])


def _deal_from_row(row: aiosqlite.Row) -> Deal:
    data = _row_dict(row)
    for key in ("announce_date", "expected_close", "outside_date", "outcome_date"):
        data[key] = _parse_date(data.get(key))
    for key in ("created_at", "updated_at"):
        data[key] = _parse_dt(data[key])
    return Deal.model_validate(data)


def _prediction_from_row(row: aiosqlite.Row) -> Prediction:
    data = _row_dict(row)
    data["run_ts"] = _parse_dt(data["run_ts"])
    return Prediction.model_validate(data)


def _factor_from_row(row: aiosqlite.Row) -> FactorScoreRead:
    data = _row_dict(row)
    data["evidence_date"] = _parse_date(data.get("evidence_date"))
    return FactorScoreRead.model_validate(data)


def _alert_from_row(row: aiosqlite.Row) -> Alert:
    data = _row_dict(row)
    data["fired_ts"] = _parse_dt(data["fired_ts"])
    data["acknowledged"] = bool(data["acknowledged"])
    return Alert.model_validate(data)


async def add_deal(deal: DealCreate) -> Deal:
    now = datetime.now(UTC)
    payload = deal.model_dump()
    payload.update({"status": "active", "outcome_date": None, "created_at": now, "updated_at": now})
    columns = list(payload)
    placeholders = ", ".join("?" for _ in columns)
    async with get_db() as db:
        await db.execute(
            f"INSERT INTO deals ({', '.join(columns)}) VALUES ({placeholders})",
            [_serialize(payload[column]) for column in columns],
        )
    stored = await get_deal(deal.deal_id)
    if stored is None:
        raise RuntimeError(f"Inserted deal {deal.deal_id} but could not read it back")
    return stored


async def get_deal(deal_id: str) -> Deal | None:
    async with get_db() as db:
        cur = await db.execute("SELECT * FROM deals WHERE deal_id = ?", (deal_id,))
        row = await cur.fetchone()
    return None if row is None else _deal_from_row(row)


async def list_deals(status: str = "active") -> list[Deal]:
    async with get_db() as db:
        cur = await db.execute(
            "SELECT * FROM deals WHERE status = ? ORDER BY target_ticker",
            (status,),
        )
        rows = await cur.fetchall()
    return [_deal_from_row(row) for row in rows]


async def list_all_deals() -> list[Deal]:
    async with get_db() as db:
        cur = await db.execute("SELECT * FROM deals ORDER BY target_ticker")
        rows = await cur.fetchall()
    return [_deal_from_row(row) for row in rows]


async def update_deal_status(deal_id: str, status: str, outcome_date: date | None) -> None:
    async with get_db() as db:
        await db.execute(
            """
            UPDATE deals
            SET status = ?, outcome_date = ?, updated_at = ?
            WHERE deal_id = ?
            """,
            (status, _serialize(outcome_date), datetime.now(UTC).isoformat(), deal_id),
        )


async def write_prediction(prediction: PredictionWrite) -> None:
    payload = prediction.model_dump()
    columns = list(payload)
    placeholders = ", ".join("?" for _ in columns)
    assignments = ", ".join(f"{column}=excluded.{column}" for column in columns if column != "run_id")
    async with get_db() as db:
        await db.execute(
            f"""
            INSERT INTO predictions ({', '.join(columns)}) VALUES ({placeholders})
            ON CONFLICT(run_id, deal_id) DO UPDATE SET {assignments}
            """,
            [_serialize(payload[column]) for column in columns],
        )


async def write_factor_scores(
    run_id: str, deal_id: str, scores: list[FactorScoreWrite]
) -> None:
    async with get_db() as db:
        for score in scores:
            payload = score.model_dump()
            await db.execute(
                """
                INSERT INTO factor_scores (
                    run_id, deal_id, factor_name, score, weight_cap, evidence_source,
                    evidence_date, evidence_summary
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(run_id, deal_id, factor_name) DO UPDATE SET
                    score=excluded.score,
                    weight_cap=excluded.weight_cap,
                    evidence_source=excluded.evidence_source,
                    evidence_date=excluded.evidence_date,
                    evidence_summary=excluded.evidence_summary
                """,
                (
                    run_id,
                    deal_id,
                    payload["factor_name"],
                    payload["score"],
                    payload["weight_cap"],
                    payload["evidence_source"],
                    _serialize(payload["evidence_date"]),
                    payload["evidence_summary"],
                ),
            )


def _normalized_hash(content: str) -> str:
    normalized = " ".join(content.split()).encode("utf-8")
    return hashlib.sha256(normalized).hexdigest()


async def write_evidence(deal_id: str, run_id: str, items: list[EvidenceItem]) -> None:
    async with get_db() as db:
        for item in items:
            content_hash = item.content_hash or _normalized_hash(item.raw_content)
            await db.execute(
                """
                INSERT OR IGNORE INTO evidence (
                    deal_id, run_id, source_type, source_url, pulled_ts, content_hash, raw_content
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    deal_id,
                    run_id,
                    item.source_type,
                    item.source_url,
                    _serialize(item.pulled_ts),
                    content_hash,
                    item.raw_content,
                ),
            )


async def get_latest_prediction(deal_id: str) -> Prediction | None:
    history = await get_prediction_history(deal_id, limit=1)
    return history[0] if history else None


async def get_prediction_history(deal_id: str, limit: int = 100) -> list[Prediction]:
    async with get_db() as db:
        cur = await db.execute(
            """
            SELECT * FROM predictions
            WHERE deal_id = ?
            ORDER BY run_ts DESC
            LIMIT ?
            """,
            (deal_id, limit),
        )
        rows = await cur.fetchall()
    return [_prediction_from_row(row) for row in rows]


async def get_factor_scores(run_id: str, deal_id: str) -> list[FactorScoreRead]:
    async with get_db() as db:
        cur = await db.execute(
            """
            SELECT * FROM factor_scores
            WHERE run_id = ? AND deal_id = ?
            ORDER BY factor_name
            """,
            (run_id, deal_id),
        )
        rows = await cur.fetchall()
    return [_factor_from_row(row) for row in rows]


async def write_alert(alert: AlertWrite | None = None, **kwargs: Any) -> int:
    if alert is None:
        alert = AlertWrite.model_validate(kwargs)
    async with get_db() as db:
        cur = await db.execute(
            """
            INSERT INTO alerts (deal_id, alert_type, severity, payload)
            VALUES (?, ?, ?, ?)
            """,
            (alert.deal_id, alert.alert_type, alert.severity, alert.payload),
        )
        return int(cur.lastrowid)


async def list_alerts(unacknowledged_only: bool = True, limit: int = 50) -> list[Alert]:
    where = "WHERE acknowledged = 0" if unacknowledged_only else ""
    async with get_db() as db:
        cur = await db.execute(
            f"SELECT * FROM alerts {where} ORDER BY fired_ts DESC LIMIT ?",
            (limit,),
        )
        rows = await cur.fetchall()
    return [_alert_from_row(row) for row in rows]


async def acknowledge_alert(alert_id: int) -> None:
    async with get_db() as db:
        await db.execute("UPDATE alerts SET acknowledged = 1 WHERE alert_id = ?", (alert_id,))


async def start_run(triggered_by: str) -> str:
    run_id = str(uuid.uuid4())
    async with get_db() as db:
        await db.execute(
            """
            INSERT INTO run_log (run_id, started_ts, status, triggered_by)
            VALUES (?, ?, 'running', ?)
            """,
            (run_id, datetime.now(UTC).isoformat(), triggered_by),
        )
    return run_id


async def write_run_log(run_id: str, status: str, n_deals: int, error: str | None) -> None:
    async with get_db() as db:
        await db.execute(
            """
            INSERT INTO run_log (run_id, started_ts, completed_ts, status, n_deals, error, triggered_by)
            VALUES (?, ?, ?, ?, ?, ?, 'manual')
            ON CONFLICT(run_id) DO UPDATE SET
                completed_ts=excluded.completed_ts,
                status=excluded.status,
                n_deals=excluded.n_deals,
                error=excluded.error
            """,
            (
                run_id,
                datetime.now(UTC).isoformat(),
                datetime.now(UTC).isoformat(),
                status,
                n_deals,
                error,
            ),
        )


async def complete_run(
    run_id: str, status: str, n_deals: int, error: str | None = None
) -> None:
    async with get_db() as db:
        await db.execute(
            """
            UPDATE run_log
            SET completed_ts = ?, status = ?, n_deals = ?, error = ?
            WHERE run_id = ?
            """,
            (datetime.now(UTC).isoformat(), status, n_deals, error, run_id),
        )


async def write_calibration_runs(results: Iterable[CalibrationRun]) -> None:
    async with get_db() as db:
        for result in results:
            await db.execute(
                """
                INSERT INTO calibration_runs (
                    calibration_date, archetype, n_resolved, brier_score,
                    brier_skill_score, reliability_data
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(calibration_date, archetype) DO UPDATE SET
                    n_resolved=excluded.n_resolved,
                    brier_score=excluded.brier_score,
                    brier_skill_score=excluded.brier_skill_score,
                    reliability_data=excluded.reliability_data
                """,
                (
                    result.calibration_date.isoformat(),
                    result.archetype,
                    result.n_resolved,
                    result.brier_score,
                    result.brier_skill_score,
                    result.reliability_data,
                ),
            )


async def list_latest_calibration() -> list[CalibrationRun]:
    async with get_db() as db:
        cur = await db.execute(
            """
            SELECT cr.*
            FROM calibration_runs cr
            JOIN (
                SELECT archetype, MAX(calibration_date) AS max_date
                FROM calibration_runs
                GROUP BY archetype
            ) latest
            ON cr.archetype = latest.archetype AND cr.calibration_date = latest.max_date
            ORDER BY cr.archetype
            """
        )
        rows = await cur.fetchall()
    return [
        CalibrationRun(
            calibration_date=_parse_date(row["calibration_date"]) or date.today(),
            archetype=row["archetype"],
            n_resolved=row["n_resolved"],
            brier_score=row["brier_score"],
            brier_skill_score=row["brier_skill_score"],
            reliability_data=row["reliability_data"],
        )
        for row in rows
    ]


async def latest_predictions_for_all_deals(status: str | None = "active") -> list[tuple[Deal, Prediction | None]]:
    deals = await (list_all_deals() if status is None else list_deals(status))
    return [(deal, await get_latest_prediction(deal.deal_id)) for deal in deals]


async def raw_query(query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    async with get_db() as db:
        cur = await db.execute(query, params)
        rows = await cur.fetchall()
    return [dict(row) for row in rows]


def dumps_payload(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, default=str)
