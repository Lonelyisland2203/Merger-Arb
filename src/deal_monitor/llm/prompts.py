from __future__ import annotations

from pathlib import Path

from deal_monitor.agents.base import AgentResult
from deal_monitor.state.models import Deal

ROOT = Path(__file__).resolve().parents[3]
PROMPT_PATH = ROOT / "claude" / "prompts" / "merger_arb_v2.md"
PRIORS_PATH = ROOT / "claude" / "archetype_priors.md"
FACTORS_PATH = ROOT / "claude" / "factor_definitions.md"


def _read_required(path: Path, min_size: int = 100) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Required prompt asset missing: {path}")
    if path.stat().st_size < min_size:
        raise ValueError(f"Required prompt asset is suspiciously small: {path}")
    return path.read_text(encoding="utf-8")


def validate_prompt_assets() -> None:
    _read_required(PROMPT_PATH, min_size=5000)
    _read_required(PRIORS_PATH)
    _read_required(FACTORS_PATH)


def build_synthesizer_prompt(deal: Deal, agent_outputs: dict[str, AgentResult]) -> str:
    validate_prompt_assets()
    base = PROMPT_PATH.read_text(encoding="utf-8")
    priors = PRIORS_PATH.read_text(encoding="utf-8")
    factors = FACTORS_PATH.read_text(encoding="utf-8")
    evidence_block = "\n\n".join(
        f"## {name.upper()} AGENT\n{result.summary}" for name, result in agent_outputs.items()
    )
    deal_block = f"""
## DEAL UNDER ANALYSIS

Deal ID: {deal.deal_id}
Target: {deal.target_name or deal.target_ticker} ({deal.target_ticker})
Acquirer: {deal.acquirer_name or deal.acquirer_ticker or "N/A"} ({deal.acquirer_ticker or "N/A"})
Structure: {deal.structure}
Cash: {deal.cash_consideration}
Exchange ratio: {deal.exchange_ratio}
Announced: {deal.announce_date}
Expected close: {deal.expected_close}
Unaffected price: {deal.unaffected_price}
Notes: {deal.notes}
"""
    instruction = """
## INTERNAL EXTRACTION MODE

The canonical prompt above describes the analyst report contract. For this application
call, do not write the markdown report. Extract the same analysis into JSON only,
matching the SynthesizerOutput schema.

Output requirements:
- Return JSON only: no prose, no markdown fences.
- Use exactly the 12 factor codes from factor_definitions.md.
- Use exactly the canonical archetype prior from archetype_priors.md.
- If no recent evidence supports a factor, set has_evidence=false, score=0.0,
  evidence_source=null, evidence_date=null, and evidence_summary="[no recent evidence]".
- evidence_date must be ISO YYYY-MM-DD when present.
- Cite primary-source evidence in evidence_summary when available.
"""
    return "\n".join(
        [
            base,
            "\n## CANONICAL PRIORS\n",
            priors,
            "\n## CANONICAL FACTORS\n",
            factors,
            deal_block,
            "\n## AGENT OUTPUTS\n",
            evidence_block,
            instruction,
        ]
    )
