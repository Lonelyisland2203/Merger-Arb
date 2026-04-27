from datetime import date

import pytest

from deal_monitor.state.calibration import compute_calibration
from deal_monitor.state.models import DealCreate, PredictionWrite
from deal_monitor.state.store import add_deal, init_db, update_deal_status, write_prediction


@pytest.mark.asyncio
async def test_calibration_brier_for_near_perfect_forecasts(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    monkeypatch.setenv("EDGAR_USER_AGENT", "Test User test@example.com")
    monkeypatch.setenv("FRED_API_KEY", "fred-test")
    monkeypatch.setenv("SLACK_WEBHOOK_URL", "https://hooks.slack.com/services/test")
    monkeypatch.setenv("DEAL_MONITOR_DB_PATH", str(tmp_path / "test.db"))

    from deal_monitor.config import get_settings

    get_settings.cache_clear()
    await init_db()

    for i in range(10):
        deal_id = f"TGT{i}_ACQ_20260101"
        await add_deal(
            DealCreate(
                deal_id=deal_id,
                target_ticker=f"TGT{i}",
                archetype="strategic_friendly_cash",
                structure="cash",
                cash_consideration=100,
                announce_date=date(2026, 1, 1),
                unaffected_price=70,
            )
        )
        await write_prediction(
            PredictionWrite(
                run_id=f"run-{i}",
                deal_id=deal_id,
                p_factor=0.9,
                archetype="strategic_friendly_cash",
            )
        )
        await update_deal_status(
            deal_id,
            "closed" if i < 9 else "broken",
            outcome_date=date(2026, 4, 1),
        )

    results = await compute_calibration("strategic_friendly_cash")
    result = results[0]

    assert result.n_resolved == 10
    assert result.brier_score == pytest.approx(0.09)
    assert result.base_rate == pytest.approx(0.9)
    assert sum(bucket["n"] for bucket in result.reliability_buckets) == 10
