from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from langgraph.graph import END, StateGraph

try:
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
except ImportError:  # pragma: no cover
    from langgraph_checkpoint_sqlite.aio import AsyncSqliteSaver

from contextlib import AsyncExitStack
from deal_monitor.agents.base import AgentResult
from deal_monitor.agents.filings import FilingsAgent
from deal_monitor.agents.macro import MacroAgent
from deal_monitor.agents.market_data import MarketDataAgent
from deal_monitor.agents.options import OptionsAgent
from deal_monitor.agents.regulatory import RegulatoryAgent
from deal_monitor.config import get_settings
from deal_monitor.llm.priors import ARCHETYPE_PRIORS, FACTOR_WEIGHT_CAPS
from deal_monitor.llm.schemas import FactorScoreLLM, SynthesizerOutput
from deal_monitor.llm.synthesizer import run_synthesizer
from deal_monitor.math.bayesian import FactorScore, bayesian_update, expected_value
from deal_monitor.math.economics import (
    DealEconomicsInput,
    compute_economics,
    market_implied_probability,
)
from deal_monitor.math.kelly import half_kelly_position_size
from deal_monitor.orchestration.alerts import process_alerts
from deal_monitor.orchestration.state import DealRunState
from deal_monitor.state.models import Deal, FactorScoreWrite, PredictionWrite
from deal_monitor.state.store import write_evidence, write_factor_scores, write_prediction


def _deal(state: DealRunState) -> Deal:
    return Deal.model_validate(state["deal"])


async def _run_agent(state: DealRunState, key: str, agent) -> DealRunState:
    deal = _deal(state)
    try:
        result = await agent.run(deal, state["run_id"])
    except Exception as exc:
        result = AgentResult(
            agent_name=key,
            success=False,
            summary=f"{key}: [UNVERIFIED] agent failed ({exc})",
            error=str(exc),
        )
    if result.evidence_items:
        await write_evidence(deal.deal_id, state["run_id"], result.evidence_items)
    return {key: result}


async def market_data_node(state: DealRunState) -> DealRunState:
    return await _run_agent(state, "market_data", MarketDataAgent())


async def filings_node(state: DealRunState) -> DealRunState:
    return await _run_agent(state, "filings", FilingsAgent())


async def regulatory_node(state: DealRunState) -> DealRunState:
    return await _run_agent(state, "regulatory", RegulatoryAgent())


async def options_node(state: DealRunState) -> DealRunState:
    return await _run_agent(state, "options", OptionsAgent())


async def macro_node(state: DealRunState) -> DealRunState:
    return await _run_agent(state, "macro", MacroAgent())


async def synthesizer_node(state: DealRunState) -> DealRunState:
    deal = _deal(state)
    outputs = {
        name: state[name]
        for name in ("market_data", "filings", "regulatory", "options", "macro")
        if state.get(name) is not None
    }
    try:
        synthesis = await run_synthesizer(deal, outputs)  # type: ignore[arg-type]
        return {"synthesis": synthesis}
    except Exception as exc:
        zero_factors = [
            FactorScoreLLM(
                factor_name=name,
                score=0.0,
                weight_cap=cap,
                evidence_source=None,
                evidence_date=None,
                evidence_summary="[no recent evidence]",
                has_evidence=False,
            )
            for name, cap in FACTOR_WEIGHT_CAPS.items()
        ]
        archetype = _safe_archetype(deal.archetype)
        return {
            "synthesis": SynthesizerOutput(
                deal_id=deal.deal_id,
                archetype=archetype,  # type: ignore[arg-type]
                archetype_prior=ARCHETYPE_PRIORS[archetype],
                archetype_reasoning=f"[UNVERIFIED] synthesizer failed: {exc}",
                factor_scores=zero_factors,
                confidence="wide",
                confidence_reasoning="Synthesizer failed; pass by rule.",
                recent_developments=[],
                catalysts_to_watch=[],
            ),
            "error": str(exc),
        }


def _days_to_close(deal: Deal) -> int:
    today = datetime.now(UTC).date()
    candidate = deal.expected_close or deal.outside_date or (today + timedelta(days=30))
    return max(1, (candidate - today).days)


async def compute_economics_node(state: DealRunState) -> DealRunState:
    deal = _deal(state)
    market = state.get("market_data")
    data = market.data if market else {}
    target_price = data.get("target_price")
    if target_price is None:
        return {"error": "missing target price"}
    days_remaining = _days_to_close(deal)
    economics = compute_economics(
        DealEconomicsInput(
            target_price=float(target_price),
            acquirer_price=data.get("acquirer_price"),
            cash_consideration=deal.cash_consideration or 0.0,
            exchange_ratio=deal.exchange_ratio or 0.0,
            target_unaffected_price=deal.unaffected_price,
            days_to_close=days_remaining,
        )
    )
    p_market = None
    if economics.upside > 0 and economics.downside > 0:
        p_market = market_implied_probability(economics.upside, economics.downside)
    return {
        "economics": economics,
        "p_market": p_market,
        "days_remaining": days_remaining,
    }


async def bayesian_node(state: DealRunState) -> DealRunState:
    synthesis = state.get("synthesis")
    economics = state.get("economics")
    if synthesis is None or economics is None:
        return {"p_factor": None}
    factors = [
        FactorScore(factor.factor_name, factor.score, factor.weight_cap)
        for factor in synthesis.factor_scores
    ]
    p_factor, adjustment = bayesian_update(synthesis.archetype_prior, factors)
    p_options = (state.get("options").data or {}).get("p_options") if state.get("options") else None
    p_market = state.get("p_market")
    edge_pp = (p_factor - p_market) * 100 if p_market is not None else None
    ev_per_share = expected_value(p_factor, economics.upside, economics.downside)
    target_price = (state.get("market_data").data or {}).get("target_price") if state.get("market_data") else None
    days_remaining = state.get("days_remaining") or 1  # type: ignore[typeddict-item]
    annualized_ev = None
    if target_price and days_remaining:
        ev_capital = ev_per_share / target_price
        annualized_ev = (1 + ev_capital) ** (365 / days_remaining) - 1
    width = {"tight": 0.05, "medium": 0.10, "wide": 0.20}[synthesis.confidence]
    return {
        "p_options": p_options,
        "p_factor": p_factor,
        "p5": max(0.02, p_factor - width),
        "p95": min(0.98, p_factor + width),
        "edge_pp": edge_pp,
        "ev_per_share": ev_per_share,
        "annualized_ev": annualized_ev,
        "total_log_odds_adjustment": adjustment,
    }


async def recommendation_node(state: DealRunState) -> DealRunState:
    settings = get_settings()
    p = state.get("p_factor")
    edge = state.get("edge_pp")
    synthesis = state.get("synthesis")
    ev = state.get("ev_per_share")
    economics = state.get("economics")
    if p is None or edge is None or synthesis is None or ev is None or economics is None:
        return {"recommendation": "pass"}
    if synthesis.confidence == "wide" or p < settings.min_recommendation_prob:
        rec = "pass"
    elif ev > 0 and edge > settings.alert_threshold_pp:
        rec = "long"
    elif ev < 0 and edge < -settings.alert_threshold_pp:
        rec = "short"
    else:
        rec = "pass"
    return {
        "recommendation": rec,
        "half_kelly_size": half_kelly_position_size(p, economics.upside, economics.downside),
    }


async def persist_node(state: DealRunState) -> DealRunState:
    deal = _deal(state)
    economics = state.get("economics")
    synthesis = state.get("synthesis")
    market = state.get("market_data")
    await write_prediction(
        PredictionWrite(
            run_id=state["run_id"],
            deal_id=deal.deal_id,
            target_price=(market.data or {}).get("target_price") if market else None,
            acquirer_price=(market.data or {}).get("acquirer_price") if market else None,
            gross_spread=economics.gross_spread if economics else None,
            net_spread=economics.net_spread if economics else None,
            annualized_irr=economics.annualized_irr if economics else None,
            upside=economics.upside if economics else None,
            downside=economics.downside if economics else None,
            p_market=state.get("p_market"),
            p_options=state.get("p_options"),
            p_factor=state.get("p_factor"),
            p5=state.get("p5"),
            p95=state.get("p95"),
            edge_pp=state.get("edge_pp"),
            confidence=synthesis.confidence if synthesis else "wide",
            ev_per_share=state.get("ev_per_share"),
            annualized_ev=state.get("annualized_ev"),
            recommendation=state.get("recommendation") or "pass",
            archetype=synthesis.archetype if synthesis else deal.archetype,
            archetype_prior=synthesis.archetype_prior if synthesis else None,
            total_log_odds_adjustment=state.get("total_log_odds_adjustment"),
            days_remaining=state.get("days_remaining"),
        )
    )
    if synthesis:
        await write_factor_scores(
            state["run_id"],
            deal.deal_id,
            [
                FactorScoreWrite(
                    factor_name=factor.factor_name,
                    score=factor.score,
                    weight_cap=factor.weight_cap,
                    evidence_source=factor.evidence_source,
                    evidence_date=(
                        date.fromisoformat(factor.evidence_date)
                        if factor.evidence_date is not None
                        else None
                    ),
                    evidence_summary=factor.evidence_summary,
                )
                for factor in synthesis.factor_scores
            ],
        )
    return {}


async def diff_and_alert_node(state: DealRunState) -> DealRunState:
    prediction = {
        "p_factor": state.get("p_factor"),
        "recommendation": state.get("recommendation"),
    }
    alerts = await process_alerts(state["deal_id"], prediction)
    return {"alerts_to_fire": alerts}


def build_graph():
    graph = StateGraph(DealRunState)
    graph.add_node("fetch_market_data", market_data_node)
    graph.add_node("fetch_filings", filings_node)
    graph.add_node("fetch_regulatory", regulatory_node)
    graph.add_node("fetch_options", options_node)
    graph.add_node("fetch_macro", macro_node)
    graph.add_node("run_synthesizer", synthesizer_node)
    graph.add_node("compute_deal_economics", compute_economics_node)
    graph.add_node("apply_bayesian_update", bayesian_node)
    graph.add_node("apply_recommendation", recommendation_node)
    graph.add_node("persist_state", persist_node)
    graph.add_node("detect_and_fire_alerts", diff_and_alert_node)

    graph.set_entry_point("fetch_market_data")
    graph.add_edge("fetch_market_data", "fetch_filings")
    graph.add_edge("fetch_market_data", "fetch_regulatory")
    graph.add_edge("fetch_market_data", "fetch_options")
    graph.add_edge("fetch_market_data", "fetch_macro")
    graph.add_edge(
        ["fetch_filings", "fetch_regulatory", "fetch_options", "fetch_macro"],
        "run_synthesizer",
    )
    graph.add_edge("run_synthesizer", "compute_deal_economics")
    graph.add_edge("compute_deal_economics", "apply_bayesian_update")
    graph.add_edge("apply_bayesian_update", "apply_recommendation")
    graph.add_edge("apply_recommendation", "persist_state")
    graph.add_edge("persist_state", "detect_and_fire_alerts")
    graph.add_edge("detect_and_fire_alerts", END)
    return graph


_compiled_graph = None
_checkpoint_stack = None


async def get_compiled_graph():
    global _compiled_graph, _checkpoint_stack

    if _compiled_graph is not None:
        return _compiled_graph

    settings = get_settings()
    checkpoint_path = str(settings.db_path).replace(".db", "_checkpoints.db")

    _checkpoint_stack = AsyncExitStack()
    checkpointer = await _checkpoint_stack.enter_async_context(
        AsyncSqliteSaver.from_conn_string(checkpoint_path)
    )

    _compiled_graph = build_graph().compile(checkpointer=checkpointer)
    return _compiled_graph
def _safe_archetype(archetype: str) -> str:
    return archetype if archetype in ARCHETYPE_PRIORS else "strategic_friendly_cash"
