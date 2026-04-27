from datetime import date

import pytest

from deal_monitor.state.models import DealCreate, FactorScoreWrite, PredictionWrite
from deal_monitor.state.store import (
    add_deal,
    get_deal,
    get_latest_prediction,
    init_db,
    list_deals,
    write_factor_scores,
    write_prediction,
)


@pytest.mark.asyncio
async def test_store_round_trips_deal_prediction_and_factor_scores(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    monkeypatch.setenv("EDGAR_USER_AGENT", "Test User test@example.com")
    monkeypatch.setenv("FRED_API_KEY", "fred-test")
    monkeypatch.setenv("SLACK_WEBHOOK_URL", "https://hooks.slack.com/services/test")
    monkeypatch.setenv("DEAL_MONITOR_DB_PATH", str(tmp_path / "test.db"))

    from deal_monitor.config import get_settings

    get_settings.cache_clear()
    await init_db()

    deal = await add_deal(
        DealCreate(
            deal_id="TGT_ACQ_20260101",
            target_ticker="TGT",
            acquirer_ticker="ACQ",
            target_name="Target Co",
            acquirer_name="Acquirer Co",
            archetype="strategic_friendly_cash",
            structure="cash",
            cash_consideration=100,
            announce_date=date(2026, 1, 1),
            expected_close=date(2026, 6, 1),
            unaffected_price=70,
        )
    )
    await write_prediction(
        PredictionWrite(
            run_id="run-1",
            deal_id=deal.deal_id,
            target_price=95,
            gross_spread=5,
            net_spread=4.99,
            annualized_irr=0.2,
            upside=5,
            downside=25,
            p_market=0.8333,
            p_factor=0.9,
            p5=0.8,
            p95=0.98,
            edge_pp=6.67,
            confidence="medium",
            ev_per_share=2.0,
            annualized_ev=0.3,
            recommendation="long",
            archetype="strategic_friendly_cash",
            archetype_prior=0.94,
            total_log_odds_adjustment=0.0,
            days_remaining=37,
        )
    )
    await write_factor_scores(
        "run-1",
        deal.deal_id,
        [
            FactorScoreWrite(
                factor_name="reg_primary",
                score=0,
                weight_cap=2,
                evidence_source=None,
                evidence_date=None,
                evidence_summary="[no recent evidence]",
            )
        ],
    )

    assert (await get_deal(deal.deal_id)).target_ticker == "TGT"  # type: ignore[union-attr]
    assert len(await list_deals()) == 1
    assert (await get_latest_prediction(deal.deal_id)).p_factor == 0.9  # type: ignore[union-attr]
