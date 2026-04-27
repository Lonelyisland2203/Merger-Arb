from datetime import date

from fastapi.testclient import TestClient

from deal_monitor.api.main import app
from deal_monitor.state.models import DealCreate
from deal_monitor.state.store import add_deal, init_db


def test_health_and_deals_endpoint(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    monkeypatch.setenv("EDGAR_USER_AGENT", "Test User test@example.com")
    monkeypatch.setenv("FRED_API_KEY", "fred-test")
    monkeypatch.setenv("SLACK_WEBHOOK_URL", "https://hooks.slack.com/services/test")
    monkeypatch.setenv("DEAL_MONITOR_DB_PATH", str(tmp_path / "test.db"))

    from deal_monitor.config import get_settings

    get_settings.cache_clear()

    async def seed() -> None:
        await init_db()
        await add_deal(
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

    import asyncio

    asyncio.run(seed())
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        deals = client.get("/api/deals").json()
        assert deals[0]["deal"]["deal_id"] == "TGT_ACQ_20260101"
