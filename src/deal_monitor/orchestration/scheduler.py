from __future__ import annotations

import json
from datetime import UTC, date

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from deal_monitor.config import get_settings
from deal_monitor.orchestration.graph import get_compiled_graph
from deal_monitor.state.calibration import compute_calibration
from deal_monitor.state.models import CalibrationRun
from deal_monitor.state.store import (
    complete_run,
    get_deal,
    list_deals,
    start_run,
    write_calibration_runs,
)


async def run_one_deal(deal_id: str, triggered_by: str = "manual") -> str:
    run_id = await start_run(triggered_by=triggered_by)
    graph = await get_compiled_graph()
    deal = await get_deal(deal_id)
    if deal is None:
        await complete_run(run_id, "failed", 0, f"deal not found: {deal_id}")
        return run_id
    try:
        config = {"configurable": {"thread_id": f"{deal.deal_id}_{run_id}"}}
        await graph.ainvoke(
            {"run_id": run_id, "deal_id": deal.deal_id, "deal": deal.model_dump()},
            config,
        )
    except Exception as exc:
        await complete_run(run_id, "failed", 0, str(exc))
    else:
        await complete_run(run_id, "success", 1, None)
    return run_id


async def run_all_active_deals(triggered_by: str = "schedule") -> str:
    run_id = await start_run(triggered_by=triggered_by)
    deals = await list_deals(status="active")
    graph = await get_compiled_graph()
    n_success = 0
    errors: list[str] = []
    for deal in deals:
        config = {"configurable": {"thread_id": f"{deal.deal_id}_{run_id}"}}
        try:
            await graph.ainvoke(
                {"run_id": run_id, "deal_id": deal.deal_id, "deal": deal.model_dump()},
                config,
            )
            n_success += 1
        except Exception as exc:
            errors.append(f"{deal.deal_id}: {exc}")
    status = "success" if not errors else ("partial" if n_success else "failed")
    await complete_run(run_id, status, n_success, "; ".join(errors) if errors else None)
    return run_id


async def run_calibration() -> list[CalibrationRun]:
    results = await compute_calibration()
    rows = [
        CalibrationRun(
            calibration_date=date.today(),
            archetype=result.archetype,
            n_resolved=result.n_resolved,
            brier_score=result.brier_score,
            brier_skill_score=result.brier_skill_score,
            reliability_data=json.dumps(result.reliability_buckets),
        )
        for result in results
    ]
    await write_calibration_runs(rows)
    return rows


def build_scheduler() -> AsyncIOScheduler:
    settings = get_settings()
    scheduler = AsyncIOScheduler(timezone=UTC)
    scheduler.add_job(
        run_all_active_deals,
        CronTrigger(hour=settings.run_hour_utc, minute=0, timezone=UTC),
        id="daily_run",
        replace_existing=True,
    )
    scheduler.add_job(
        run_calibration,
        CronTrigger(day_of_week="sun", hour=8, minute=0, timezone=UTC),
        id="weekly_calibration",
        replace_existing=True,
    )
    return scheduler
