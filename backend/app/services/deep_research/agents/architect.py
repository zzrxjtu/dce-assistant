"""Architect agent — decomposes query into research outline and sub-questions."""
import json
from .base import BaseAgent
from ..state import ResearchState
import logging

logger = logging.getLogger(__name__)


class ArchitectAgent(BaseAgent):
    def __init__(self):
        super().__init__("architect")

    async def run(self, state: ResearchState) -> dict:
        logger.info(f"[Architect] Planning research for: {state['query']}")
        messages = [
            {
                "role": "system",
                "content": (
                    "你是一个数据中心能效优化领域的研究规划专家。"
                    "你需要将用户的研究问题拆解为结构化的研究大纲和子问题。"
                    "请用中文回答。"
                ),
            },
            {
                "role": "user",
                "content": (
                    f"请为以下研究问题制定详细的研究计划：\n\n{state['query']}\n\n"
                    "请提供：\n"
                    "1. 研究大纲（Markdown格式，包含主要章节）\n"
                    "2. 3-5个具体的子研究问题\n"
                    "3. 研究策略简述\n\n"
                    "请按以下JSON格式返回（确保是合法JSON）：\n"
                    '{"outline": "...", "sub_questions": ["...", "..."], "research_plan": "..."}'
                ),
            },
        ]
        raw = await self.call_llm(messages)
        try:
            # Try to extract JSON from response
            start = raw.find('{')
            end = raw.rfind('}') + 1
            if start >= 0 and end > start:
                data = json.loads(raw[start:end])
            else:
                data = {}
        except json.JSONDecodeError:
            data = {}

        return {
            "outline": data.get("outline", raw[:500]),
            "sub_questions": data.get("sub_questions", [state["query"]]),
            "research_plan": data.get("research_plan", ""),
        }
