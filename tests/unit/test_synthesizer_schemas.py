import pytest
from pydantic import ValidationError

from deal_monitor.llm.priors import FACTOR_WEIGHT_CAPS
from deal_monitor.llm.schemas import SynthesizerOutput

FACTOR_NAMES = [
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


def valid_payload() -> dict:
    return {
        "deal_id": "TGT_ACQ_20260101",
        "archetype": "strategic_friendly_cash",
        "archetype_prior": 0.94,
        "archetype_reasoning": "Board-recommended all-cash strategic deal.",
        "factor_scores": [
            {
                "factor_name": name,
                "score": 0.0,
                "weight_cap": FACTOR_WEIGHT_CAPS[name],
                "evidence_source": None,
                "evidence_date": None,
                "evidence_summary": "[no recent evidence]",
                "has_evidence": False,
            }
            for name in FACTOR_NAMES
        ],
        "confidence": "wide",
        "confidence_reasoning": "Several factors lack primary-source evidence.",
        "recent_developments": [],
        "catalysts_to_watch": [],
    }


def test_valid_full_output_passes() -> None:
    out = SynthesizerOutput.model_validate(valid_payload())

    assert out.deal_id == "TGT_ACQ_20260101"
    assert len(out.factor_scores) == 12


def test_missing_factor_raises() -> None:
    payload = valid_payload()
    payload["factor_scores"] = payload["factor_scores"][:-1]

    with pytest.raises(ValidationError):
        SynthesizerOutput.model_validate(payload)


def test_extra_factor_raises() -> None:
    payload = valid_payload()
    extra = dict(payload["factor_scores"][0])
    extra["factor_name"] = "not_a_factor"
    payload["factor_scores"].append(extra)

    with pytest.raises(ValidationError):
        SynthesizerOutput.model_validate(payload)


def test_score_outside_range_raises() -> None:
    payload = valid_payload()
    payload["factor_scores"][0]["score"] = 2.1

    with pytest.raises(ValidationError):
        SynthesizerOutput.model_validate(payload)


def test_no_evidence_requires_zero_score() -> None:
    payload = valid_payload()
    payload["factor_scores"][0]["score"] = 0.5

    with pytest.raises(ValidationError, match="score=0.0"):
        SynthesizerOutput.model_validate(payload)


def test_invalid_evidence_date_raises() -> None:
    payload = valid_payload()
    payload["factor_scores"][0].update(
        {
            "score": 0.5,
            "has_evidence": True,
            "evidence_source": "DEFM14A",
            "evidence_date": "04/25/2026",
            "evidence_summary": "Filed definitive proxy.",
        }
    )

    with pytest.raises(ValidationError, match="ISO"):
        SynthesizerOutput.model_validate(payload)
