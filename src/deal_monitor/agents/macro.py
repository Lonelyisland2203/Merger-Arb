from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from tenacity import retry, stop_after_attempt, wait_exponential

from deal_monitor.agents.base import Agent, AgentResult
from deal_monitor.config import get_settings
from deal_monitor.state.models import Deal, EvidenceItem

FRED_SERIES = {
    "hy_oas": "BAMLH0A0HYM2",
    "vix": "VIXCLS",
    "dxy": "DTWEXBGS",
    "treasury_10y": "DGS10",
    "fed_funds": "DFF",
    "leveraged_loan_index": "BAMLH0A1HYBB",
}


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8), reraise=True)
async def _fetch_series(api_key: str, series_id: str):
    from fredapi import Fred

    fred = Fred(api_key=api_key)
    start = datetime.now(UTC).date() - timedelta(days=120)
    return await asyncio.to_thread(fred.get_series, series_id, observation_start=start)


class MacroAgent(Agent):
    async def run(self, deal: Deal, run_id: str) -> AgentResult:
        settings = get_settings()
        lines = [f"Macro Regime (as of {datetime.now(UTC).date().isoformat()}):"]
        data = {}
        raw = []
        for name, series_id in FRED_SERIES.items():
            try:
                series = await _fetch_series(settings.fred_api_key, series_id)
                series = series.dropna()
                if series.empty:
                    continue
                latest = float(series.iloc[-1])
                prior = float(series.iloc[0])
                delta = latest - prior
                data[name] = {"latest": latest, "delta_90d": delta, "series_id": series_id}
                lines.append(f"- {name}: {latest:.2f} (90d delta {delta:+.2f})")
                raw.append(f"{name}:{series_id}:{latest}:{delta}")
            except Exception as exc:
                lines.append(f"- {name}: [UNVERIFIED] unavailable ({exc})")
        evidence = [
            EvidenceItem(source_type="macro", raw_content="\n".join(raw), pulled_ts=datetime.now(UTC))
        ] if raw else []
        lines.append("- Implication for factor 12: use macro score only when recent FRED evidence exists.")
        return AgentResult(
            agent_name="macro",
            success=bool(data),
            evidence_items=evidence,
            summary="\n".join(lines),
            data=data,
        )
