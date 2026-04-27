from __future__ import annotations

import json
from datetime import UTC, date, datetime

from deal_monitor.llm.priors import FACTOR_DISPLAY_NAMES
from deal_monitor.state.models import Deal, FactorScoreRead, Prediction


def _pct(value: float | None, decimals: int = 1) -> str:
    if value is None:
        return "N/A"
    return f"{value * 100:.{decimals}f}%"


def _pp(value: float | None) -> str:
    if value is None:
        return "N/A"
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:.1f}pp"


def _money(value: float | None) -> str:
    if value is None:
        return "N/A"
    return f"${value:,.2f}"


def _date(value: date | datetime | None) -> str:
    if value is None:
        return "N/A"
    return value.date().isoformat() if isinstance(value, datetime) else value.isoformat()


def _factor_rows(factors: list[FactorScoreRead]) -> str:
    order = list(FACTOR_DISPLAY_NAMES)
    by_name = {factor.factor_name: factor for factor in factors}
    rows = ["| # | Factor | Score | Weight cap | Evidence (source, date) |", "|---|---|---:|---:|---|"]
    for idx, name in enumerate(order, start=1):
        factor = by_name.get(name)
        if factor is None:
            rows.append(
                f"| {idx} | {FACTOR_DISPLAY_NAMES[name]} | 0.0 | N/A | [no recent evidence] |"
            )
            continue
        evidence = (
            f"{factor.evidence_source}, {_date(factor.evidence_date)}: {factor.evidence_summary}"
            if factor.evidence_source and factor.evidence_date
            else "[no recent evidence]"
        )
        rows.append(
            f"| {idx} | {FACTOR_DISPLAY_NAMES[name]} | {factor.score:+.1f} | "
            f"+/-{factor.weight_cap:.1f} | {evidence} |"
        )
    return "\n".join(rows)


def _calibration_deal_block(
    deal: Deal, prediction: Prediction, factors: list[FactorScoreRead]
) -> dict:
    return {
        "ticker_target": deal.target_ticker,
        "ticker_acquirer": deal.acquirer_ticker,
        "archetype": prediction.archetype or deal.archetype,
        "p_prior": prediction.archetype_prior,
        "factor_scores": {factor.factor_name: factor.score for factor in factors},
        "total_adjustment": prediction.total_log_odds_adjustment,
        "p_market": prediction.p_market,
        "p_options": prediction.p_options,
        "p_factor": prediction.p_factor,
        "p5": prediction.p5,
        "p95": prediction.p95,
        "edge_pp": prediction.edge_pp,
        "confidence": prediction.confidence,
        "ev_per_share": prediction.ev_per_share,
        "annualized_ev": prediction.annualized_ev,
        "recommendation": prediction.recommendation,
        "outcome": 1 if deal.status == "closed" else (0 if deal.status in {"broken", "terminated"} else None),
        "outcome_date": _date(deal.outcome_date) if deal.outcome_date else None,
    }


def render_monitor_report(
    entries: list[tuple[Deal, Prediction, list[FactorScoreRead]]],
    run_date: date | None = None,
    mode: str = "fresh",
) -> str:
    report_date = run_date or datetime.now(UTC).date()
    lines = [
        "# Merger Arbitrage Monitor",
        f"**Run date:** {report_date.isoformat()} | **Deals tracked:** {len(entries)} | **Mode:** {mode}",
        "",
        "## Summary",
        "",
        "| # | Target/Acquirer | Archetype | Net IRR | P_market | P_options | P_factor | Edge | Conf | Action |",
        "|---|---|---|---:|---:|---:|---:|---:|---|---|",
    ]
    for idx, (deal, prediction, _) in enumerate(entries, start=1):
        pair = f"{deal.target_ticker}/{deal.acquirer_ticker or '-'}"
        lines.append(
            f"| {idx} | {pair} | {prediction.archetype or deal.archetype} | "
            f"{_pct(prediction.annualized_irr)} | {_pct(prediction.p_market, 0)} | "
            f"{_pct(prediction.p_options, 0)} | {_pct(prediction.p_factor, 0)} | "
            f"{_pp(prediction.edge_pp)} | {prediction.confidence or 'N/A'} | "
            f"{prediction.recommendation or 'pass'} |"
        )

    calibration_deals = []
    for idx, (deal, prediction, factors) in enumerate(entries, start=1):
        days_elapsed = (report_date - deal.announce_date).days
        lines.extend(
            [
                "",
                f"## Deal {idx}: {deal.target_name or deal.target_ticker} "
                f"({deal.target_ticker}) / {deal.acquirer_name or deal.acquirer_ticker or 'N/A'} "
                f"({deal.acquirer_ticker or 'N/A'})",
                "",
                f"**Structure:** {deal.structure} | **Announced:** {deal.announce_date.isoformat()} | "
                f"**Expected close:** {_date(deal.expected_close)} | **Days elapsed:** {days_elapsed} | "
                f"**Days remaining:** {prediction.days_remaining if prediction.days_remaining is not None else 'N/A'}",
                "",
                "### Economics",
                "| Metric | Value |",
                "|---|---:|",
                f"| Target price | {_money(prediction.target_price)} |",
                f"| Merger consideration | {_money((prediction.target_price or 0) + (prediction.upside or 0))} |",
                f"| Unaffected price | {_money(deal.unaffected_price)} |",
                f"| Gross spread | {_money(prediction.gross_spread)} |",
                f"| Net spread (after borrow + commissions) | {_money(prediction.net_spread)} |",
                f"| Annualized net IRR | {_pct(prediction.annualized_irr)} |",
                f"| Upside | {_money(prediction.upside)} |",
                f"| Downside | {_money(prediction.downside)} |",
                "",
                "### Probability triangulation",
                "| Source | Value | Notes |",
                "|---|---:|---|",
                f"| P_market (risk-neutral) | {_pct(prediction.p_market, 0)} | Practitioner formula. Add ~20% for physical probability per Van Tassel. |",
                f"| P_options | {_pct(prediction.p_options, 0)} | Options market view, model-dependent. |",
                f"| P_factor (agent view) | {_pct(prediction.p_factor, 0)} "
                f"(P5: {_pct(prediction.p5, 0)}, P95: {_pct(prediction.p95, 0)}) | Bayesian, archetype prior + 12 factors. |",
                f"| **Edge (P_factor - P_market)** | **{_pp(prediction.edge_pp)}** | **Research signal only.** |",
                "",
                "### Archetype prior",
                f"**Classification:** {prediction.archetype or deal.archetype} | "
                f"**Prior P(close):** {_pct(prediction.archetype_prior, 0)} | "
                "**Reasoning:** Stored synthesizer classification.",
                "",
                "### Factor scores (log-odds adjustments)",
                "",
                _factor_rows(factors),
                f"| | **Total adjustment** | **{prediction.total_log_odds_adjustment or 0:+.1f}** | (capped at +/-3.0) | |",
                "",
                "### Trade math",
                "| Metric | Value |",
                "|---|---:|",
                f"| EV per share | {_money(prediction.ev_per_share)} |",
                f"| EV / capital | {_pct((prediction.ev_per_share / prediction.target_price) if prediction.ev_per_share is not None and prediction.target_price else None)} |",
                f"| Annualized EV | {_pct(prediction.annualized_ev)} |",
                "| Half-Kelly size | See stored run state / sizing module |",
                f"| **Recommendation** | **{prediction.recommendation or 'pass'}** |",
                "",
                "### Recent developments (last 30 days)",
                "- See factor evidence table.",
                "",
                "### What to watch (next 30 days)",
                "- Pending primary-source catalysts from synthesizer output and agent evidence.",
                "",
                "### Confidence drivers",
                f"- Band width: {_pp(((prediction.p95 or 0) - (prediction.p5 or 0)) * 50)}",
                f"- Reasons: Confidence classified as {prediction.confidence or 'N/A'}.",
            ]
        )
        calibration_deals.append(_calibration_deal_block(deal, prediction, factors))

    calibration = {
        "run_id": f"merger-arb-{report_date.isoformat()}",
        "run_date": report_date.isoformat(),
        "deals": calibration_deals,
    }
    lines.extend(
        [
            "",
            "---",
            "",
            "## Methodology notes",
            "- P_market uses Accelerate practitioner formula: Downside / (Upside + Downside).",
            "- P_factor uses Bayesian log-odds update on archetype prior with 12 factor evidence inputs.",
            "- P_options decomposes target stock dynamics into success/failure regimes when data exists.",
            "- Confidence bands reflect evidence freshness and pending catalyst density.",
            "",
            "## Disclaimers",
            "Research output only. Not investment advice. Spreads, regulatory statuses, and option prices change in real-time; this report is a snapshot. Verify all primary-source citations before acting.",
            "",
            "```json",
            json.dumps(calibration, indent=2, default=str),
            "```",
        ]
    )
    return "\n".join(lines)
