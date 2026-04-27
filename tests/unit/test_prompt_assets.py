from pathlib import Path

from deal_monitor.llm.priors import ARCHETYPE_PRIORS, FACTOR_WEIGHT_CAPS

ROOT = Path(__file__).resolve().parents[2]


def test_canonical_prompt_exists_and_mentions_report_contract() -> None:
    prompt = ROOT / "claude" / "prompts" / "merger_arb_v2.md"

    text = prompt.read_text(encoding="utf-8")

    assert "Role. You are a merger arbitrage analyst" in text
    assert "Step 6: Calibration log block" in text


def test_priors_match_canonical_prompt() -> None:
    assert ARCHETYPE_PRIORS["strategic_friendly_cash"] == 0.94
    assert ARCHETYPE_PRIORS["strategic_friendly_stock"] == 0.92
    assert ARCHETYPE_PRIORS["strategic_mixed"] == 0.93
    assert ARCHETYPE_PRIORS["hostile_contested"] == 0.38
    assert ARCHETYPE_PRIORS["pe_lbo"] == 0.88
    assert ARCHETYPE_PRIORS["mega_cap"] == 0.78
    assert ARCHETYPE_PRIORS["cross_border"] == 0.75
    assert ARCHETYPE_PRIORS["spac"] == 0.70


def test_factor_caps_match_canonical_prompt() -> None:
    assert FACTOR_WEIGHT_CAPS == {
        "reg_primary": 2.0,
        "reg_secondary": 1.0,
        "hostility": 1.5,
        "shareholder": 1.5,
        "financing": 1.5,
        "litigation": 1.0,
        "mac": 1.0,
        "timeline": 1.0,
        "strategic": 1.0,
        "options": 1.5,
        "arb_positioning": 1.0,
        "macro": 1.0,
    }
