from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from deal_monitor.llm.priors import ARCHETYPE_PRIORS, FACTOR_WEIGHT_CAPS

ArchetypeT = Literal[
    "strategic_friendly_cash",
    "strategic_friendly_stock",
    "strategic_mixed",
    "hostile_contested",
    "pe_lbo",
    "mega_cap",
    "cross_border",
    "spac",
]

ConfidenceT = Literal["tight", "medium", "wide"]
RecommendationT = Literal["long", "short", "pass"]

REQUIRED_FACTORS = {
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
}


class FactorScoreLLM(BaseModel):
    factor_name: str = Field(
        pattern=(
            "^(reg_primary|reg_secondary|hostility|shareholder|financing|litigation|mac|"
            "timeline|strategic|options|arb_positioning|macro)$"
        )
    )
    score: float = Field(ge=-2.0, le=2.0)
    weight_cap: float = Field(ge=1.0, le=2.0)
    evidence_source: str | None
    evidence_date: str | None
    evidence_summary: str
    has_evidence: bool

    @model_validator(mode="after")
    def enforce_evidence_contract(self) -> FactorScoreLLM:
        if not self.has_evidence and self.score != 0.0:
            raise ValueError("Factor without evidence must have score=0.0")
        if self.has_evidence:
            if not self.evidence_source:
                raise ValueError("Factor with evidence must include evidence_source")
            if self.evidence_date is None:
                raise ValueError("Factor with evidence must include evidence_date")
            try:
                date.fromisoformat(self.evidence_date)
            except ValueError as exc:
                raise ValueError("evidence_date must be ISO YYYY-MM-DD") from exc
        return self


class SynthesizerOutput(BaseModel):
    deal_id: str
    archetype: ArchetypeT
    archetype_prior: float = Field(ge=0.05, le=0.99)
    archetype_reasoning: str
    factor_scores: list[FactorScoreLLM] = Field(min_length=12, max_length=12)
    confidence: ConfidenceT
    confidence_reasoning: str
    recent_developments: list[str] = Field(max_length=10)
    catalysts_to_watch: list[str] = Field(max_length=5)

    @model_validator(mode="after")
    def all_12_factors_present(self) -> SynthesizerOutput:
        names = {factor.factor_name for factor in self.factor_scores}
        if names != REQUIRED_FACTORS:
            missing = sorted(REQUIRED_FACTORS - names)
            extra = sorted(names - REQUIRED_FACTORS)
            raise ValueError(f"Missing factors: {missing}, extra: {extra}")
        expected_prior = ARCHETYPE_PRIORS[self.archetype]
        if abs(self.archetype_prior - expected_prior) > 0.0001:
            raise ValueError(
                f"archetype_prior for {self.archetype} must be canonical {expected_prior}"
            )
        for factor in self.factor_scores:
            expected_cap = FACTOR_WEIGHT_CAPS[factor.factor_name]
            if abs(factor.weight_cap - expected_cap) > 0.0001:
                raise ValueError(
                    f"weight_cap for {factor.factor_name} must be canonical {expected_cap}"
                )
        return self
