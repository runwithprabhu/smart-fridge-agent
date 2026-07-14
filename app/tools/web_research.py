"""
Web research tool.

Original: Perplexity API for open-domain web research (e.g. ingredient
substitutions, novel questions outside internal RAG).
Prototype: self-hosted SearxNG metasearch. Mocked if not configured.
"""
import logging

import httpx

from app.config import settings

logger = logging.getLogger("web_research")


async def web_research(query: str) -> dict:
    if not settings.searxng_base_url:
        logger.info("[mock] web_research query=%s", query)
        return {
            "query": query,
            "results": [],
            "note": "SearxNG not configured; returning empty result set (mock mode).",
        }

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            f"{settings.searxng_base_url}/search",
            params={"q": query, "format": "json"},
        )
        resp.raise_for_status()
        data = resp.json()
        return {
            "query": query,
            "results": [
                {"title": r.get("title"), "url": r.get("url"), "snippet": r.get("content")}
                for r in data.get("results", [])[:5]
            ],
        }
