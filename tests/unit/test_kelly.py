from deal_monitor.math.kelly import half_kelly_position_size, kelly_fraction


def test_symmetric_no_edge_returns_zero() -> None:
    assert kelly_fraction(0.5, upside=10, downside=10) == 0


def test_zero_upside_returns_zero() -> None:
    assert kelly_fraction(0.9, upside=0, downside=10) == 0


def test_negative_ev_returns_zero() -> None:
    assert kelly_fraction(0.1, upside=10, downside=10) == 0


def test_half_kelly_caps_at_configured_max(monkeypatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    monkeypatch.setenv("EDGAR_USER_AGENT", "Test User test@example.com")
    monkeypatch.setenv("FRED_API_KEY", "fred-test")
    monkeypatch.setenv("SLACK_WEBHOOK_URL", "https://hooks.slack.com/services/test")
    monkeypatch.setenv("DEAL_MONITOR_MAX_POSITION_PCT", "5")
    monkeypatch.setenv("DEAL_MONITOR_KELLY_FRACTION", "0.5")

    from deal_monitor.config import get_settings

    get_settings.cache_clear()

    assert half_kelly_position_size(0.95, upside=1, downside=1) == 0.05
