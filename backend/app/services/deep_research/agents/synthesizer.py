"""Synthesizer agent — builds knowledge graph and synthesizes findings."""
import json
from .base import BaseAgent
from ..state import ResearchState
import logging

logger = logging.getLogger(__name__)


class SynthesizerAgent(BaseAgent):
    def __init__(self):
        super().__init__("synthesizer")

    async def run(self, state: ResearchState) -> dict:
        logger.info("[Synthesizer] Building knowledge graph and synthesis")

        findings = "\n".join(state.get("key_findings", []))
        data_pts = json.dumps(state.get("data_points", [])[:10], ensure_ascii=False)

        messages = [
            {
                "role": "system",
                "content": (
                    "你是知识图谱专家，擅长从研究资料中提取实体关系并进行综合分析。"
                    "请用中文回答。"
                ),
            },
            {
                "role": "user",
                "content": (
                    f"研究问题：{state['query']}\n\n"
                    f"关键发现：\n{findings}\n\n"
                    f"数据点：{data_pts}\n\n"
                    "请提供：\n"
                    "1. 关键实体列表（概念、技术、标准、机构等）\n"
                    "2. 实体间关系\n"
                    "3. 综合分析（300字内）\n\n"
                    "JSON格式：\n"
                    '{"entities":[{"name":"PUE","type":"指标","description":"电能利用效率"}],'
                    '"relationships":[{"source":"液冷","target":"PUE","relation":"显著降低"}],'
                    '"synthesis":"..."}'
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
            "entities": data.get("entities", []),
            "relationships": data.get("relationships", []),
            "synthesis": data.get("synthesis", ""),
        }
