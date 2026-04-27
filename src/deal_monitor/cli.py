from __future__ import annotations

import asyncio
from datetime import date

import click
import uvicorn

from deal_monitor.reporting.markdown import render_monitor_report
from deal_monitor.state.models import DealCreate


@click.group()
def cli() -> None:
    """Deal Monitor command line."""


@cli.command("init-db")
def init_db_cmd() -> None:
    from deal_monitor.state.store import init_db

    asyncio.run(init_db())
    click.echo("OK")


@cli.command("add")
@click.option("--deal-id", prompt=True)
@click.option("--target-ticker", prompt=True)
@click.option("--acquirer-ticker", default=None)
@click.option("--target-name", default=None)
@click.option("--acquirer-name", default=None)
@click.option("--archetype", prompt=True)
@click.option("--structure", type=click.Choice(["cash", "stock", "mixed"]), prompt=True)
@click.option("--cash-consideration", type=float, default=None)
@click.option("--exchange-ratio", type=float, default=None)
@click.option("--announce-date", type=click.DateTime(formats=["%Y-%m-%d"]), prompt=True)
@click.option("--expected-close", type=click.DateTime(formats=["%Y-%m-%d"]), default=None)
@click.option("--outside-date", type=click.DateTime(formats=["%Y-%m-%d"]), default=None)
@click.option("--unaffected-price", type=float, prompt=True)
@click.option("--notes", default=None)
def add_cmd(**kwargs) -> None:
    from deal_monitor.state.store import add_deal, init_db

    for key in ("announce_date", "expected_close", "outside_date"):
        if kwargs.get(key) is not None:
            kwargs[key] = kwargs[key].date()

    async def _run() -> None:
        await init_db()
        deal = await add_deal(DealCreate.model_validate(kwargs))
        click.echo(f"Added {deal.deal_id}")

    asyncio.run(_run())


@cli.command("list")
@click.option("--status", default="active")
def list_cmd(status: str) -> None:
    from deal_monitor.state.store import init_db, list_deals

    async def _run() -> None:
        await init_db()
        for deal in await list_deals(status=status):
            click.echo(f"{deal.deal_id}\t{deal.target_ticker}/{deal.acquirer_ticker or '-'}\t{deal.status}")

    asyncio.run(_run())


@cli.command("run")
@click.option("--deal-id", default=None)
@click.option("--all", "run_all", is_flag=True)
@click.option("--triggered-by", default="manual", type=click.Choice(["manual", "api", "schedule"]))
def run_cmd(deal_id: str | None, run_all: bool, triggered_by: str) -> None:
    from deal_monitor.orchestration.scheduler import run_all_active_deals, run_one_deal
    from deal_monitor.state.store import init_db

    async def _run() -> None:
        await init_db()
        if run_all:
            run_id = await run_all_active_deals(triggered_by=triggered_by)
        elif deal_id:
            run_id = await run_one_deal(deal_id, triggered_by=triggered_by)
        else:
            raise click.UsageError("Provide --deal-id or --all")
        click.echo(run_id)

    asyncio.run(_run())


@cli.command("calibrate")
def calibrate_cmd() -> None:
    from deal_monitor.orchestration.scheduler import run_calibration
    from deal_monitor.state.store import init_db

    async def _run() -> None:
        await init_db()
        rows = await run_calibration()
        for row in rows:
            click.echo(f"{row.archetype}\t{row.n_resolved}\t{row.brier_score:.4f}")

    asyncio.run(_run())


@cli.command("mark-resolved")
@click.option("--deal-id", required=True)
@click.option("--outcome", required=True, type=click.Choice(["closed", "broken", "terminated"]))
@click.option("--date", "outcome_date", required=True, type=click.DateTime(formats=["%Y-%m-%d"]))
def mark_resolved_cmd(deal_id: str, outcome: str, outcome_date) -> None:
    from deal_monitor.state.store import init_db, update_deal_status

    async def _run() -> None:
        await init_db()
        await update_deal_status(deal_id, outcome, outcome_date.date())
        click.echo("OK")

    asyncio.run(_run())


@cli.command("report")
@click.option("--status", default="active")
def report_cmd(status: str) -> None:
    from deal_monitor.state.store import (
        get_factor_scores,
        init_db,
        latest_predictions_for_all_deals,
    )

    async def _run() -> None:
        await init_db()
        entries = []
        for deal, prediction in await latest_predictions_for_all_deals(status=status):
            if prediction is None:
                continue
            entries.append((deal, prediction, await get_factor_scores(prediction.run_id, deal.deal_id)))
        click.echo(render_monitor_report(entries, run_date=date.today()))

    asyncio.run(_run())


@cli.command("serve")
@click.option("--host", default="127.0.0.1")
@click.option("--port", default=8000, type=int)
def serve_cmd(host: str, port: int) -> None:
    uvicorn.run("deal_monitor.api.main:app", host=host, port=port, reload=False)


@cli.command("test-agent")
@click.argument("name", type=click.Choice(["market", "filings", "regulatory", "options", "macro"]))
@click.option("--target", required=True)
@click.option("--acquirer", default=None)
def test_agent_cmd(name: str, target: str, acquirer: str | None) -> None:
    from deal_monitor.agents.filings import FilingsAgent
    from deal_monitor.agents.macro import MacroAgent
    from deal_monitor.agents.market_data import MarketDataAgent
    from deal_monitor.agents.options import OptionsAgent
    from deal_monitor.agents.regulatory import RegulatoryAgent
    from deal_monitor.state.models import Deal

    agents = {
        "market": MarketDataAgent(),
        "filings": FilingsAgent(),
        "regulatory": RegulatoryAgent(),
        "options": OptionsAgent(),
        "macro": MacroAgent(),
    }
    deal = Deal(
        deal_id=f"{target}_{acquirer or 'NA'}",
        target_ticker=target,
        acquirer_ticker=acquirer,
        target_name=target,
        acquirer_name=acquirer,
        archetype="strategic_friendly_cash",
        structure="cash",
        cash_consideration=100,
        announce_date=date.today(),
        unaffected_price=50,
        created_at=date.today(),  # type: ignore[arg-type]
        updated_at=date.today(),  # type: ignore[arg-type]
    )

    async def _run() -> None:
        result = await agents[name].run(deal, "test")
        click.echo(result.summary)

    asyncio.run(_run())


if __name__ == "__main__":
    cli()
