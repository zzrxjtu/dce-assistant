"""Data analyst agent — extracts data points, metrics, and chart specs from search results."""
import json
from .base import BaseAgent
from ..state import ResearchState
import logging

logger = logging.getLogger(__name__)


class DataAnalystAgent(BaseAgent):
    def __init__(self):
        super().__init__("data_analyst")

    async def run(self, state: ResearchState) -> dict:
        logger.info("[DataAnalyst] Analyzing search results")

        # Compile search snippets
        snippets = []
        for sr in state.get("search_results", []):
            for item in sr.get("results", []):
                if item.get("snippet"):
                    snippets.append(f"- {item['snippet']}")

        context = "\n".join(snippets[:30])

        messages = [
            {
                "role": "system",
                "content": (
                    "你是数据中心能效优化领域的数据分析专家。"
                    "从搜索结果中提取关键数据点、指标和可视化建议。"
                    "请用中文回答。"
                ),
            },
            {
                "role": "user",
                "content": (
                    f"研究问题：{state['query']}\n\n"
                    f"搜索结果摘要：\n{context}\n\n"
                    "请提取：\n"
                    "1. 关键数据点和指标（数值型数据）\n"
                    "2. 主要发现（3-5条）\n"
                    "3. 建议的图表（2-3个）\n\n"
                    "请按JSON格式返回：\n"
                    '{"data_points": [{"metric":"PUE均值","value":"1.58","unit":"","source":"工信部"}], '
                    '"key_findings": ["..."], '
                    '"charts": [{"title":"...","type":"bar","data":{"labels":[],"values":[]},"description":"..."}]}'
                ),
            },
        ]
        raw = await self.call_llm(messages)
        try:
            start = raw.find('{')
            end = raw.rfind('}') + 1
            data = json.loads(raw[start:end]) if start >= 0 else {}
        except Exception:
            data = {}

        return {
            "data_points": data.get("data_points", []),
            "key_findings": data.get("key_findings", []),
            "charts": data.get("charts", []),
        }
