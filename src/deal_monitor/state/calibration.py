from __future__ import annotations

from dataclasses import dataclass
from statistics import mean

from deal_monitor.state.store import raw_query


@dataclass(frozen=True)
class CalibrationResult:
    archetype: str
    n_resolved: int
    brier_score: float
    brier_skill_score: float | None
    base_rate: float
    reliability_buckets: list[dict]


def _bucket_index(p: float) -> int:
    return min(9, max(0, int(p * 10)))


def _calibrate_rows(archetype: str, rows: list[dict]) -> CalibrationResult:
    outcomes = [1.0 if row["status"] == "closed" else 0.0 for row in rows]
    probs = [float(row["p_factor"]) for row in rows]
    brier = mean((p - outcome) ** 2 for p, outcome in zip(probs, outcomes, strict=True))
    base_rate = mean(outcomes)
    baseline = base_rate * (1 - base_rate)
    skill = None if baseline == 0 else 1 - brier / baseline
    buckets: list[dict] = []
    for idx in range(10):
        in_bucket = [
            (p, outcome)
            for p, outcome in zip(probs, outcomes, strict=True)
            if _bucket_index(p) == idx
        ]
        if in_bucket:
            buckets.append(
                {
                    "bucket": idx,
                    "predicted": mean(p for p, _ in in_bucket),
                    "actual": mean(outcome for _, outcome in in_bucket),
                    "n": len(in_bucket),
                }
            )
        else:
            buckets.append({"bucket": idx, "predicted": (idx + 0.5) / 10, "actual": None, "n": 0})
    return CalibrationResult(
        archetype=archetype,
        n_resolved=len(rows),
        brier_score=brier,
        brier_skill_score=skill,
        base_rate=base_rate,
        reliability_buckets=buckets,
    )


async def compute_calibration(archetype: str | None = None) -> list[CalibrationResult]:
    params: tuple = ()
    where = "d.status IN ('closed', 'broken', 'terminated') AND p.p_factor IS NOT NULL"
    if archetype is not None:
        where += " AND COALESCE(p.archetype, d.archetype) = ?"
        params = (archetype,)
    rows = await raw_query(
        f"""
        SELECT d.deal_id, d.status, COALESCE(p.archetype, d.archetype) AS archetype, p.p_factor
        FROM deals d
        JOIN predictions p ON p.deal_id = d.deal_id
        JOIN (
            SELECT deal_id, MAX(run_ts) AS max_run_ts
            FROM predictions
            GROUP BY deal_id
        ) latest ON latest.deal_id = p.deal_id AND latest.max_run_ts = p.run_ts
        WHERE {where}
        """,
        params,
    )
    if not rows:
        return []
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        grouped.setdefault(row["archetype"], []).append(row)
    results = [_calibrate_rows(name, group) for name, group in sorted(grouped.items())]
    if archetype is None and len(rows) != len(next(iter(grouped.values()), [])):
        results.append(_calibrate_rows("overall", rows))
    return results
