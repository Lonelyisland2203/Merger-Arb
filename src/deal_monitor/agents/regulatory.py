from __future__ import annotations

from datetime import UTC, datetime, timedelta

import feedparser
import httpx
from rapidfuzz import fuzz
from tenacity import retry, stop_after_attempt, wait_exponential

from deal_monitor.agents.base import Agent, AgentResult
from deal_monitor.state.models import Deal, EvidenceItem


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8), reraise=True)
async def _fetch_feed(url: str) -> str:
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.text


class RegulatoryAgent(Agent):
    FEEDS = {
        "ftc": "https://www.ftc.gov/news-events/news/press-releases/feed",
        "doj": "https://www.justice.gov/feeds/atr/press-releases-rss.xml",
        "ec": "https://ec.europa.eu/commission/presscorner/api/rss?language=en",
    }
    LOOKBACK_DAYS = 60

    def _matches(self, deal: Deal, text: str) -> bool:
        candidates = [
            deal.target_ticker,
            deal.acquirer_ticker or "",
            deal.target_name or "",
            deal.acquirer_name or "",
        ]
        haystack = text.lower()
        return any(
            candidate and (candidate.lower() in haystack or fuzz.token_sort_ratio(candidate, text) > 70)
            for candidate in candidates
        )

    async def run(self, deal: Deal, run_id: str) -> AgentResult:
        cutoff = datetime.now(UTC) - timedelta(days=self.LOOKBACK_DAYS)
        lines = ["Regulatory Feeds (last 60 days):"]
        evidence: list[EvidenceItem] = []
        matches = []
        for source, url in self.FEEDS.items():
            try:
                raw = await _fetch_feed(url)
            except Exception as exc:
                lines.append(f"- {source.upper()}: [UNVERIFIED] feed unavailable ({exc})")
                continue
            parsed = feedparser.parse(raw)
            for entry in parsed.entries:
                title = entry.get("title", "")
                summary = entry.get("summary", "")
                published = entry.get("published_parsed")
                published_dt = (
                    datetime(*published[:6], tzinfo=UTC) if published else datetime.now(UTC)
                )
                if published_dt < cutoff:
                    continue
                text = f"{title} {summary}"
                if self._matches(deal, text):
                    link = entry.get("link")
                    line = f"- {source.upper()} {published_dt.date().isoformat()}: {title}. URL: {link}"
                    lines.append(line)
                    matches.append(line)
                    evidence.append(
                        EvidenceItem(
                            source_type=source if source in {"ftc", "doj", "ec"} else "news",
                            source_url=link,
                            raw_content=text,
                            pulled_ts=datetime.now(UTC),
                        )
                    )
        if not matches:
            lines.append("- [no recent evidence] No matching regulator feed items found.")
        return AgentResult(
            agent_name="regulatory",
            success=True,
            evidence_items=evidence,
            summary="\n".join(lines),
            data={"matches": matches},
        )
