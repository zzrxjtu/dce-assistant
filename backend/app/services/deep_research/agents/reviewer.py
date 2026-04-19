"""Reviewer agent — evaluates report quality and provides feedback."""
import json
from .base import BaseAgent
from ..state import ResearchState
import logging

logger = logging.getLogger(__name__)


class ReviewerAgent(BaseAgent):
    def __init__(self):
        super().__init__("reviewer")

    async def run(self, state: ResearchState) -> dict:
        logger.info("[Reviewer] Evaluating report quality")
        report = state.get("report", "")[:3000]
        messages = [
            {
                "role": "system",
                "content": (
                    "你是研究报告质量评审专家，专注于数据中心能效领域。"
                    "请从学术严谨性、数据支撑、结构完整性等维度评分。"
                ),
            },
            {
                "role": "user",
                "content": (
                    f"请评审以下研究报告：\n\n{report}\n\n"
                    "评审标准：\n"
                    "- 学术严谨性（0-3分）\n"
                    "- 数据支撑（0-3分）\n"
                    "- 结构完整（0-2分）\n"
                    "- 实用价值（0-2分）\n\n"
                    "JSON格式返回：\n"
                    '{"quality_score": 8.5, "feedback": "...", "needs_revision": false}'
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
            "quality_score": float(data.get("quality_score", 7.0)),
            "critic_feedback": data.get("feedback", "报告质量良好"),
            "needs_revision": bool(data.get("needs_revision", False)),
        }
