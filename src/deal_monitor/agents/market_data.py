from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from typing import Any

from deal_monitor.agents.base import Agent, AgentResult
from deal_monitor.state.models import Deal, EvidenceItem


def _notes_json(deal: Deal) -> dict[str, Any]:
    if not deal.notes:
        return {}
    try:
        return json.loads(deal.notes)
    except json.JSONDecodeError:
        return {}


class MarketDataAgent(Agent):
    async def run(self, deal: Deal, run_id: str) -> AgentResult:
        notes = _notes_json(deal)
        manual = notes.get("market_data", {})
        data: dict[str, Any] = {}
        evidence: list[EvidenceItem] = []

        if "target_price" in manual:
            data["target_price"] = float(manual["target_price"])
            data["target_price_as_of"] = manual.get("as_of", datetime.now(UTC).date().isoformat())
            evidence.append(
                EvidenceItem(
                    source_type="manual",
                    raw_content=json.dumps(manual, sort_keys=True),
                    pulled_ts=datetime.now(UTC),
                )
            )
        else:
            try:
                import yfinance as yf

                ticker = yf.Ticker(deal.target_ticker)
                history = await asyncio.to_thread(ticker.history, period="5d")
                if not history.empty:
                    last = history.iloc[-1]
                    data["target_price"] = float(last["Close"])
                    data["target_price_as_of"] = str(history.index[-1].date())
            except Exception as exc:
                return AgentResult(
                    agent_name="market_data",
                    success=False,
                    evidence_items=evidence,
                    summary=f"Market data unavailable for {deal.target_ticker}: {exc}",
                    data=data,
                    error=str(exc),
                )

        if deal.acquirer_ticker:
            if "acquirer_price" in manual:
                data["acquirer_price"] = float(manual["acquirer_price"])
            else:
                try:
                    import yfinance as yf

                    ticker = yf.Ticker(deal.acquirer_ticker)
                    history = await asyncio.to_thread(ticker.history, period="5d")
                    if not history.empty:
                        data["acquirer_price"] = float(history.iloc[-1]["Close"])
                except Exception:
                    data["acquirer_price"] = None

        target_price = data.get("target_price")
        acquirer_price = data.get("acquirer_price")
        summary = (
            "Market Data:\n"
            f"- Target {deal.target_ticker}: "
            f"{target_price if target_price is not None else '[UNVERIFIED missing price]'}\n"
            f"- Acquirer {deal.acquirer_ticker or 'N/A'}: "
            f"{acquirer_price if acquirer_price is not None else 'N/A'}"
        )
        return AgentResult(
            agent_name="market_data",
            success=target_price is not None,
            evidence_items=evidence,
            summary=summary,
            data=data,
        )
