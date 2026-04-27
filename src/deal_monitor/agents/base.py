from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field

from deal_monitor.state.models import Deal, EvidenceItem


class AgentResult(BaseModel):
    agent_name: str
    success: bool
    evidence_items: list[EvidenceItem] = Field(default_factory=list)
    summary: str
    data: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


class Agent(ABC):
    @abstractmethod
    async def run(self, deal: Deal, run_id: str) -> AgentResult:
        raise NotImplementedError
