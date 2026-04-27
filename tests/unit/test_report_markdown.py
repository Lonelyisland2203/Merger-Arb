from datetime import UTC, date, datetime

from deal_monitor.reporting.markdown import render_monitor_report
from deal_monitor.state.models import Deal, FactorScoreRead, Prediction


def test_report_contains_markdown_and_calibration_json() -> None:
    deal = Deal(
        deal_id="TGT_ACQ_20260101",
        target_ticker="TGT",
        acquirer_ticker="ACQ",
        target_name="Target Co",
        acquirer_name="Acquirer Co",
        archetype="strategic_friendly_cash",
        structure="cash",
        cash_consideration=100,
        exchange_ratio=None,
        announce_date=date(2026, 1, 1),
        expected_close=date(2026, 6, 1),
        outside_date=None,
        unaffected_price=70,
        termination_fee=None,
        reverse_termination_fee=None,
        status="active",
        outcome_date=None,
        notes=None,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        updated_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    prediction = Prediction(
        run_id="run-1",
        deal_id=deal.deal_id,
        run_ts=datetime(2026, 4, 25, tzinfo=UTC),
        target_price=95,
        acquirer_price=None,
        gross_spread=5,
        net_spread=4.99,
        annualized_irr=0.21,
        upside=5,
        downside=25,
        p_market=0.8333,
        p_options=None,
        p_factor=0.9,
        p5=0.8,
        p95=0.98,
        edge_pp=6.67,
        confidence="medium",
        ev_per_share=2.0,
        annualized_ev=0.32,
        recommendation="long",
        archetype="strategic_friendly_cash",
        archetype_prior=0.94,
        total_log_odds_adjustment=0.0,
        days_remaining=37,
    )
    factors = [
        FactorScoreRead(
            run_id="run-1",
            deal_id=deal.deal_id,
            factor_name=name,
            score=0.0,
            weight_cap=1.0,
            evidence_source=None,
            evidence_date=None,
            evidence_summary="[no recent evidence]",
        )
        for name in [
            "reg_primary",
            "reg_secondary",
            "hostility",
            "shareholder",
            "financing",
            "litigation",
            "mac",
            "timeline",
            "strategic",
            "options",
            "arb_positioning",
            "macro",
        ]
    ]

    report = render_monitor_report([(deal, prediction, factors)], run_date=date(2026, 4, 25))

    assert "# Merger Arbitrage Monitor" in report
    assert "Research output only. Not investment advice." in report
    assert '```json\n{' in report
    assert '"p_factor": 0.9' in report
