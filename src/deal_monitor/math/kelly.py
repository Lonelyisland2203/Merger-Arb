"""Half-Kelly position sizing with hard caps."""

from deal_monitor.config import get_settings


def kelly_fraction(p: float, upside: float, downside: float) -> float:
    if upside <= 0 or downside <= 0:
        return 0.0
    edge = p * upside - (1 - p) * downside
    if edge <= 0:
        return 0.0
    return edge / (upside * downside)


def half_kelly_position_size(p: float, upside: float, downside: float) -> float:
    settings = get_settings()
    half_k = settings.kelly_fraction * kelly_fraction(p, upside, downside)
    max_pos = settings.max_position_pct / 100
    return min(half_k, max_pos)
