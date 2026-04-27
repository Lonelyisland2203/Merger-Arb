from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any

from deal_monitor.agents.base import Agent, AgentResult
from deal_monitor.config import get_settings
from deal_monitor.state.models import Deal, EvidenceItem


def _setup_edgar() -> None:
    from edgar import set_identity, set_rate_limit

    settings = get_settings()
    name, email = settings.edgar_user_agent.rsplit(" ", 1)
    set_identity(name=name, email=email)
    set_rate_limit(8)


class FilingsAgent(Agent):
    RELEVANT_FORM_TYPES = {
        "DEFM14A",
        "PREM14A",
        "S-4",
        "8-K",
        "SC 13D",
        "SC 13D/A",
        "SC TO-T",
        "SC TO-I",
        "13F-HR",
        "DEFA14A",
        "425",
    }
    LOOKBACK_DAYS = 90

    @staticmethod
    def _filing_attr(filing: Any, name: str) -> Any:
        value = getattr(filing, name, None)
        return value() if callable(value) else value

    async def run(self, deal: Deal, run_id: str) -> AgentResult:
        try:
            from edgar import Company

            _setup_edgar()
            company = await asyncio.to_thread(Company, deal.target_cik or deal.target_ticker)
            filings = await asyncio.to_thread(company.get_filings)
        except Exception as exc:
            return AgentResult(
                agent_name="filings",
                success=False,
                summary=f"EDGAR Filings: [UNVERIFIED] unavailable ({exc})",
                error=str(exc),
            )

        cutoff = datetime.now(UTC).date() - timedelta(days=self.LOOKBACK_DAYS)
        lines = ["EDGAR Filings (last 90 days):"]
        evidence: list[EvidenceItem] = []
        count = 0
        for filing in list(filings)[:100]:
            form = str(self._filing_attr(filing, "form") or self._filing_attr(filing, "form_type") or "")
            if form not in self.RELEVANT_FORM_TYPES:
                continue
            filing_date = self._filing_attr(filing, "filing_date") or self._filing_attr(filing, "date")
            filing_date_text = str(filing_date)[:10] if filing_date else datetime.now(UTC).date().isoformat()
            try:
                if datetime.fromisoformat(filing_date_text).date() < cutoff:
                    continue
            except ValueError:
                pass
            url = (
                self._filing_attr(filing, "primary_doc_url")
                or self._filing_attr(filing, "document_url")
                or self._filing_attr(filing, "homepage_url")
            )
            accession = self._filing_attr(filing, "accession_number") or ""
            summary = f"{form} filed {filing_date_text}: accession {accession}. URL: {url}"
            lines.append(summary)
            evidence.append(
                EvidenceItem(
                    source_type="edgar",
                    source_url=str(url) if url else None,
                    raw_content=summary,
                    pulled_ts=datetime.now(UTC),
                )
            )
            count += 1
        lines.append(f"[Total: {count} filings retrieved]")
        return AgentResult(
            agent_name="filings",
            success=True,
            evidence_items=evidence,
            summary="\n".join(lines),
            data={"n_filings": count},
        )
