"""Explorer agent — performs web searches for each sub-question."""
import asyncio
import aiohttp
from .base import BaseAgent
from ..state import ResearchState
from config.settings import SERPER_API_KEY
import logging

logger = logging.getLogger(__name__)

SERPER_API_URL = "https://google.serper.dev/search"


class ExplorerAgent(BaseAgent):
    def __init__(self):
        super().__init__("explorer")

    async def _search_one(self, session: aiohttp.ClientSession, query: str) -> dict:
        """Execute a single web search query using Serper API."""
        if not SERPER_API_KEY:
            logger.warning("[Explorer] SERPER_API_KEY not configured, returning empty results")
            return {"query": query, "results": []}

        try:
            headers = {
                "X-API-KEY": SERPER_API_KEY,
                "Content-Type": "application/json",
            }
            payload = {"q": query, "num": 5, "gl": "cn", "hl": "zh-cn"}
            async with session.post(
                SERPER_API_URL,
                json=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status != 200:
                    logger.warning(f"[Explorer] Serper API returned status {resp.status}")
                    return {"query": query, "results": []}

                data = await resp.json()
                results = []
                for item in data.get("organic", []):
                    results.append({
                        "title": item.get("title", ""),
                        "url": item.get("link", ""),
                        "snippet": item.get("snippet", ""),
                    })
                logger.info(f"[Explorer] Found {len(results)} results for '{query}'")
                return {"query": query, "results": results}
        except Exception as e:
            logger.warning(f"[Explorer] Search failed for '{query}': {e}")
            return {"query": query, "results": []}

    async def run(self, state: ResearchState) -> dict:
        sub_questions = state.get("sub_questions", [state["query"]])
        logger.info(f"[Explorer] Searching {len(sub_questions)} questions")

        async with aiohttp.ClientSession() as session:
            tasks = [self._search_one(session, q) for q in sub_questions]
            results = await asyncio.gather(*tasks)

        urls = []
        for r in results:
            for item in r.get("results", []):
                if item.get("url"):
                    urls.append(item["url"])

        return {
            "search_results": list(results),
            "urls_visited": urls[:20],
        }
