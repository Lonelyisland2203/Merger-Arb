from __future__ import annotations

from typing import Literal, TypedDict

from deal_monitor.agents.base import AgentResult
from deal_monitor.llm.schemas import SynthesizerOutput
from deal_monitor.math.economics import DealEconomicsOutput


class DealRunState(TypedDict, total=False):
    run_id: str
    deal_id: str
    deal: dict
    market_data: AgentResult | None
    filings: AgentResult | None
    regulatory: AgentResult | None
    options: AgentResult | None
    macro: AgentResult | None
    synthesis: SynthesizerOutput | None
    economics: DealEconomicsOutput | None
    p_market: float | None
    p_options: float | None
    p_factor: float | None
    p5: float | None
    p95: float | None
    edge_pp: float | None
    ev_per_share: float | None
    annualized_ev: float | None
    recommendation: Literal["long", "short", "pass"] | None
    half_kelly_size: float | None
    total_log_odds_adjustment: float | None
    days_remaining: int | None
    alerts_to_fire: list[dict]
    error: str | None
