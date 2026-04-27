from datetime import date

import pytest

from deal_monitor.state.diff import compute_diff
from deal_monitor.state.models import DealCreate, FactorScoreWrite, PredictionWrite
from deal_monitor.state.store import add_deal, init_db, write_factor_scores, write_prediction


@pytest.mark.asyncio
async def test_diff_returns_none_without_prior_run(tmp_path, monkeypatch) -> None:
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
            archetype="strategic_friendly_cash",
            structure="cash",
            cash_consideration=100,
            announce_date=date(2026, 1, 1),
            unaffected_price=70,
        )
    )

    assert await compute_diff(deal.deal_id) is None


@pytest.mark.asyncio
async def test_diff_computes_prediction_and_factor_changes(tmp_path, monkeypatch) -> None:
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
            archetype="strategic_friendly_cash",
            structure="cash",
            cash_consideration=100,
            announce_date=date(2026, 1, 1),
            unaffected_price=70,
        )
    )
    for run_id, p_factor, rec, score in [
        ("run-1", 0.80, "pass", 0.0),
        ("run-2", 0.88, "long", 0.7),
    ]:
        await write_prediction(
            PredictionWrite(
                run_id=run_id,
                deal_id=deal.deal_id,
                p_market=0.75,
                p_factor=p_factor,
                edge_pp=(p_factor - 0.75) * 100,
                recommendation=rec,
                archetype="strategic_friendly_cash",
            )
        )
        await write_factor_scores(
            run_id,
            deal.deal_id,
            [
                FactorScoreWrite(
                    factor_name="reg_primary",
                    score=score,
                    weight_cap=2.0,
                    evidence_source="DEFM14A" if score else None,
                    evidence_date=date(2026, 4, 25) if score else None,
                    evidence_summary="Second request cleared." if score else "[no recent evidence]",
                )
            ],
        )

    diff = await compute_diff(deal.deal_id)

    assert diff is not None
    assert diff.p_factor_delta == pytest.approx(0.08)
    assert diff.recommendation_changed is True
    assert diff.factors_score_changes["reg_primary"] == pytest.approx(0.7)
