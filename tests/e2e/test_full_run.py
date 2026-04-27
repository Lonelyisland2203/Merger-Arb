from datetime import date

import pytest

from deal_monitor.agents.base import AgentResult
from deal_monitor.llm.priors import FACTOR_WEIGHT_CAPS
from deal_monitor.llm.schemas import FactorScoreLLM, SynthesizerOutput
from deal_monitor.orchestration.graph import build_graph
from deal_monitor.state.models import DealCreate
from deal_monitor.state.store import (
    add_deal,
    get_factor_scores,
    get_prediction_history,
    init_db,
)


def synth(score: float = 0.0, confidence: str = "medium") -> SynthesizerOutput:
    return SynthesizerOutput(
        deal_id="SYN_ACQ_20260101",
        archetype="strategic_friendly_cash",
        archetype_prior=0.94,
        archetype_reasoning="Board-recommended all-cash strategic deal.",
        factor_scores=[
            FactorScoreLLM(
                factor_name=name,
                score=score if name == "reg_primary" else 0.0,
                weight_cap=cap,
                evidence_source="DEFM14A" if name == "reg_primary" and score else None,
                evidence_date="2026-04-25" if name == "reg_primary" and score else None,
                evidence_summary="Recent definitive proxy evidence." if name == "reg_primary" and score else "[no recent evidence]",
                has_evidence=name == "reg_primary" and score != 0,
            )
            for name, cap in FACTOR_WEIGHT_CAPS.items()
        ],
        confidence=confidence,  # type: ignore[arg-type]
        confidence_reasoning="Synthetic fixture.",
        recent_developments=[],
        catalysts_to_watch=[],
    )


@pytest.mark.asyncio
async def test_full_run_with_mocked_agents_and_synthesizer(tmp_path, monkeypatch) -> None:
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
            deal_id="SYN_ACQ_20260101",
            target_ticker="SYN",
            acquirer_ticker="ACQ",
            target_name="Synthetic Target",
            acquirer_name="Synthetic Acquirer",
            archetype="strategic_friendly_cash",
            structure="cash",
            cash_consideration=100,
            announce_date=date(2026, 1, 1),
            expected_close=date(2026, 6, 1),
            unaffected_price=70,
            notes='{"market_data":{"target_price":95.0,"as_of":"2026-04-25"}}',
        )
    )

    async def fake_agent(self, deal, run_id):  # noqa: ANN001
        data = {"target_price": 95.0} if self.__class__.__name__ == "MarketDataAgent" else {}
        return AgentResult(agent_name=self.__class__.__name__, success=True, summary="synthetic", data=data)

    async def fake_synthesizer(deal, outputs):  # noqa: ANN001
        return synth(score=0.2)

    monkeypatch.setattr("deal_monitor.agents.market_data.MarketDataAgent.run", fake_agent)
    monkeypatch.setattr("deal_monitor.agents.filings.FilingsAgent.run", fake_agent)
    monkeypatch.setattr("deal_monitor.agents.regulatory.RegulatoryAgent.run", fake_agent)
    monkeypatch.setattr("deal_monitor.agents.options.OptionsAgent.run", fake_agent)
    monkeypatch.setattr("deal_monitor.agents.macro.MacroAgent.run", fake_agent)
    monkeypatch.setattr("deal_monitor.orchestration.graph.run_synthesizer", fake_synthesizer)
    monkeypatch.setattr("deal_monitor.orchestration.alerts.fire_slack", lambda *_args, **_kwargs: None)

    graph = build_graph().compile()
    await graph.ainvoke({"run_id": "run-1", "deal_id": deal.deal_id, "deal": deal.model_dump()})

    history = await get_prediction_history(deal.deal_id)
    factors = await get_factor_scores("run-1", deal.deal_id)

    assert len(history) == 1
    assert history[0].p_factor is not None
    assert len(factors) == 12
