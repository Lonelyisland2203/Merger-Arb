from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

StructureT = Literal["cash", "stock", "mixed"]
DealStatusT = Literal["active", "closed", "broken", "terminated"]
ConfidenceT = Literal["tight", "medium", "wide"]
RecommendationT = Literal["long", "short", "pass"]
AlertTypeT = Literal[
    "prob_move",
    "new_filing",
    "regulator_action",
    "timeline_breach",
    "archetype_downgrade",
    "recommendation_change",
]
SeverityT = Literal["info", "warn", "critical"]
TriggeredByT = Literal["schedule", "manual", "api"]


class Base(DeclarativeBase):
    pass


class DealORM(Base):
    __tablename__ = "deals"

    deal_id: Mapped[str] = mapped_column(String, primary_key=True)
    target_ticker: Mapped[str] = mapped_column(String, nullable=False)
    acquirer_ticker: Mapped[str | None] = mapped_column(String)
    target_name: Mapped[str | None] = mapped_column(String)
    acquirer_name: Mapped[str | None] = mapped_column(String)
    target_cik: Mapped[str | None] = mapped_column(String)
    acquirer_cik: Mapped[str | None] = mapped_column(String)
    archetype: Mapped[str] = mapped_column(String, nullable=False)
    structure: Mapped[str] = mapped_column(String, nullable=False)
    cash_consideration: Mapped[float | None] = mapped_column(Float)
    exchange_ratio: Mapped[float | None] = mapped_column(Float)
    announce_date: Mapped[date] = mapped_column(Date, nullable=False)
    expected_close: Mapped[date | None] = mapped_column(Date)
    outside_date: Mapped[date | None] = mapped_column(Date)
    unaffected_price: Mapped[float] = mapped_column(Float, nullable=False)
    termination_fee: Mapped[float | None] = mapped_column(Float)
    reverse_termination_fee: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String, nullable=False, default="active")
    outcome_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime)


class PredictionORM(Base):
    __tablename__ = "predictions"

    run_id: Mapped[str] = mapped_column(String, primary_key=True)
    deal_id: Mapped[str] = mapped_column(ForeignKey("deals.deal_id", ondelete="CASCADE"), primary_key=True)
    run_ts: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    target_price: Mapped[float | None] = mapped_column(Float)
    acquirer_price: Mapped[float | None] = mapped_column(Float)
    gross_spread: Mapped[float | None] = mapped_column(Float)
    net_spread: Mapped[float | None] = mapped_column(Float)
    annualized_irr: Mapped[float | None] = mapped_column(Float)
    upside: Mapped[float | None] = mapped_column(Float)
    downside: Mapped[float | None] = mapped_column(Float)
    p_market: Mapped[float | None] = mapped_column(Float)
    p_options: Mapped[float | None] = mapped_column(Float)
    p_factor: Mapped[float | None] = mapped_column(Float)
    p5: Mapped[float | None] = mapped_column(Float)
    p95: Mapped[float | None] = mapped_column(Float)
    edge_pp: Mapped[float | None] = mapped_column(Float)
    confidence: Mapped[str | None] = mapped_column(String)
    ev_per_share: Mapped[float | None] = mapped_column(Float)
    annualized_ev: Mapped[float | None] = mapped_column(Float)
    recommendation: Mapped[str | None] = mapped_column(String)
    archetype: Mapped[str | None] = mapped_column(String)
    archetype_prior: Mapped[float | None] = mapped_column(Float)
    total_log_odds_adjustment: Mapped[float | None] = mapped_column(Float)
    days_remaining: Mapped[int | None] = mapped_column(Integer)


class FactorScoreORM(Base):
    __tablename__ = "factor_scores"

    run_id: Mapped[str] = mapped_column(String, primary_key=True)
    deal_id: Mapped[str] = mapped_column(String, primary_key=True)
    factor_name: Mapped[str] = mapped_column(String, primary_key=True)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    weight_cap: Mapped[float] = mapped_column(Float, nullable=False)
    evidence_source: Mapped[str | None] = mapped_column(String)
    evidence_date: Mapped[date | None] = mapped_column(Date)
    evidence_summary: Mapped[str | None] = mapped_column(Text)


class EvidenceORM(Base):
    __tablename__ = "evidence"

    evidence_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    deal_id: Mapped[str] = mapped_column(String, nullable=False)
    run_id: Mapped[str] = mapped_column(String, nullable=False)
    source_type: Mapped[str] = mapped_column(String, nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text)
    pulled_ts: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    content_hash: Mapped[str] = mapped_column(String, nullable=False)
    raw_content: Mapped[str | None] = mapped_column(Text)


class AlertORM(Base):
    __tablename__ = "alerts"

    alert_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    deal_id: Mapped[str] = mapped_column(String, nullable=False)
    fired_ts: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    alert_type: Mapped[str] = mapped_column(String, nullable=False)
    severity: Mapped[str] = mapped_column(String, nullable=False)
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    acknowledged: Mapped[int] = mapped_column(Integer, nullable=False)


class ModelBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class DealCreate(ModelBase):
    deal_id: str
    target_ticker: str
    acquirer_ticker: str | None = None
    target_name: str | None = None
    acquirer_name: str | None = None
    target_cik: str | None = None
    acquirer_cik: str | None = None
    archetype: str
    structure: StructureT
    cash_consideration: float | None = None
    exchange_ratio: float | None = None
    announce_date: date
    expected_close: date | None = None
    outside_date: date | None = None
    unaffected_price: float = Field(gt=0)
    termination_fee: float | None = None
    reverse_termination_fee: float | None = None
    notes: str | None = None


class Deal(DealCreate):
    status: DealStatusT = "active"
    outcome_date: date | None = None
    created_at: datetime
    updated_at: datetime


class PredictionWrite(ModelBase):
    run_id: str
    deal_id: str
    run_ts: datetime = Field(default_factory=lambda: datetime.now(UTC))
    target_price: float | None = None
    acquirer_price: float | None = None
    gross_spread: float | None = None
    net_spread: float | None = None
    annualized_irr: float | None = None
    upside: float | None = None
    downside: float | None = None
    p_market: float | None = None
    p_options: float | None = None
    p_factor: float | None = None
    p5: float | None = None
    p95: float | None = None
    edge_pp: float | None = None
    confidence: ConfidenceT | None = None
    ev_per_share: float | None = None
    annualized_ev: float | None = None
    recommendation: RecommendationT | None = None
    archetype: str | None = None
    archetype_prior: float | None = None
    total_log_odds_adjustment: float | None = None
    days_remaining: int | None = None


class Prediction(PredictionWrite):
    pass


class FactorScoreWrite(ModelBase):
    factor_name: str
    score: float
    weight_cap: float
    evidence_source: str | None = None
    evidence_date: date | None = None
    evidence_summary: str | None = None

    @field_validator("score")
    @classmethod
    def validate_score(cls, value: float) -> float:
        if not -2.0 <= value <= 2.0:
            raise ValueError("factor score must be between -2.0 and 2.0")
        return value

    @model_validator(mode="after")
    def enforce_evidence_for_nonzero_score(self) -> FactorScoreWrite:
        if self.score != 0.0 and (not self.evidence_source or self.evidence_date is None):
            raise ValueError("non-zero score requires evidence_source and evidence_date")
        return self


class FactorScoreRead(FactorScoreWrite):
    run_id: str
    deal_id: str


class EvidenceItem(ModelBase):
    source_type: Literal["edgar", "ftc", "doj", "ec", "news", "options", "macro", "manual"]
    source_url: str | None = None
    pulled_ts: datetime = Field(default_factory=lambda: datetime.now(UTC))
    raw_content: str
    content_hash: str | None = None


class AlertWrite(ModelBase):
    deal_id: str
    alert_type: AlertTypeT
    severity: SeverityT
    payload: str


class Alert(AlertWrite):
    alert_id: int
    fired_ts: datetime
    acknowledged: bool = False


class CalibrationRun(ModelBase):
    calibration_date: date
    archetype: str
    n_resolved: int
    brier_score: float
    brier_skill_score: float | None
    reliability_data: str
