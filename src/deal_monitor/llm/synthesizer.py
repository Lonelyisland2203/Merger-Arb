from __future__ import annotations

import json
from typing import Any, Protocol

from pydantic import ValidationError
from tenacity import retry, retry_if_exception_type, stop_after_attempt

from deal_monitor.agents.base import AgentResult
from deal_monitor.config import get_settings
from deal_monitor.llm.prompts import build_synthesizer_prompt
from deal_monitor.llm.schemas import SynthesizerOutput
from deal_monitor.state.models import Deal


class SynthesizerError(Exception):
    pass


class AnthropicLike(Protocol):
    messages: Any


def _extract_text(response: Any) -> str:
    parts = getattr(response, "content", [])
    if not parts:
        raise SynthesizerError("Anthropic response contained no content")
    first = parts[0]
    text = getattr(first, "text", None)
    if text is None and isinstance(first, dict):
        text = first.get("text")
    if not text:
        raise SynthesizerError("Anthropic response content was not text")
    text = str(text).strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    return text


@retry(
    stop=stop_after_attempt(3),
    retry=retry_if_exception_type((ValidationError, json.JSONDecodeError, SynthesizerError)),
    reraise=True,
)
async def run_synthesizer(
    deal: Deal,
    agent_outputs: dict[str, AgentResult],
    client: AnthropicLike | None = None,
) -> SynthesizerOutput:
    settings = get_settings()
    if client is None:
        from anthropic import AsyncAnthropic

        anthropic = AsyncAnthropic(api_key=settings.anthropic_api_key)
    else:
        anthropic = client
    prompt = build_synthesizer_prompt(deal, agent_outputs)
    response = await anthropic.messages.create(
        model=settings.llm_model,
        max_tokens=settings.llm_max_tokens,
        system=(
            "You are a merger arbitrage analyst in internal extraction mode. "
            "Output JSON only matching the SynthesizerOutput schema."
        ),
        messages=[{"role": "user", "content": prompt}],
    )
    return SynthesizerOutput.model_validate(json.loads(_extract_text(response)))
