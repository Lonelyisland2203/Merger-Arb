from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from typing import Any

from deal_monitor.agents.base import Agent, AgentResult
from deal_monitor.math.options_implied import options_implied_probability
from deal_monitor.state.models import Deal, EvidenceItem


def _notes_json(deal: Deal) -> dict[str, Any]:
    if not deal.notes:
        return {}
    try:
        return json.loads(deal.notes)
    except json.JSONDecodeError:
        return {}


def _parse_options_paste(text: str) -> list[dict[str, Any]]:
    rows = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 7 or parts[0].lower() == "strike":
            continue
        rows.append(
            {
                "strike": float(parts[0]),
                "call_bid": float(parts[1]),
                "call_ask": float(parts[2]),
                "put_bid": float(parts[3]),
                "put_ask": float(parts[4]),
                "iv": float(parts[5]),
                "expiry": parts[6],
            }
        )
    return rows


class OptionsAgent(Agent):
    async def run(self, deal: Deal, run_id: str) -> AgentResult:
        notes = _notes_json(deal)
        target_price = notes.get("market_data", {}).get("target_price")
        offer = (deal.cash_consideration or 0.0) + (deal.exchange_ratio or 0.0) * float(
            notes.get("market_data", {}).get("acquirer_price", 0.0)
        )
        sigma_pre = float(notes.get("sigma_pre", 0.30))
        time_to_expiry = float(notes.get("options_T", 0.5))
        rows = _parse_options_paste(notes.get("options_paste", ""))
        source = "manual Bloomberg OVDV paste"

        if not rows:
            try:
                import yfinance as yf

                ticker = yf.Ticker(deal.target_ticker)
                expiries = await asyncio.to_thread(lambda: ticker.options)
                if expiries:
                    chain = await asyncio.to_thread(ticker.option_chain, expiries[0])
                    calls = chain.calls
                    if target_price is None:
                        history = await asyncio.to_thread(ticker.history, period="5d")
                        target_price = float(history.iloc[-1]["Close"]) if not history.empty else None
                    if target_price is not None and not calls.empty:
                        calls = calls.assign(distance=(calls["strike"] - float(target_price)).abs())
                        atm = calls.sort_values("distance").iloc[0]
                        rows = [
                            {
                                "strike": float(atm["strike"]),
                                "call_bid": float(atm.get("bid", 0.0)),
                                "call_ask": float(atm.get("ask", 0.0)),
                                "iv": float(atm.get("impliedVolatility", sigma_pre)),
                                "expiry": expiries[0],
                            }
                        ]
                        source = "yfinance fallback"
            except Exception:
                rows = []

        p_options = None
        if rows and target_price is not None and offer > 0:
            atm = min(rows, key=lambda row: abs(row["strike"] - float(target_price)))
            call_mid = (atm["call_bid"] + atm["call_ask"]) / 2
            p_options = options_implied_probability(
                market_call_price=call_mid,
                spot=float(target_price),
                offer=offer,
                unaffected=deal.unaffected_price,
                sigma_pre=sigma_pre,
                strike=atm["strike"],
                T=time_to_expiry,
            )

        summary = (
            "Options Market:\n"
            f"- Source: {source if rows else 'N/A'}\n"
            f"- P_options: {p_options if p_options is not None else 'N/A'}\n"
            "- If unavailable, factor 10 must be score 0 with [no recent evidence]."
        )
        evidence = [
            EvidenceItem(source_type="options", raw_content=json.dumps(rows), pulled_ts=datetime.now(UTC))
        ] if rows else []
        return AgentResult(
            agent_name="options",
            success=p_options is not None,
            evidence_items=evidence,
            summary=summary,
            data={"p_options": p_options, "source": source if rows else None},
        )
