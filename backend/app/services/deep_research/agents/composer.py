"""Composer agent — generates the final research report."""
from .base import BaseAgent
from ..state import ResearchState
import logging

logger = logging.getLogger(__name__)


class ComposerAgent(BaseAgent):
    def __init__(self):
        super().__init__("composer")

    async def run(self, state: ResearchState) -> dict:
        logger.info("[Composer] Generating research report")

        sections = []
        if state.get("outline"):
            sections.append(f"## 研究大纲\n{state['outline']}")
        if state.get("key_findings"):
            sections.append(
                "## 主要发现\n" + "\n".join(f"- {f}" for f in state["key_findings"])
            )
        if state.get("synthesis"):
            sections.append(f"## 综合分析\n{state['synthesis']}")

        context = "\n\n".join(sections)

        messages = [
            {
                "role": "system",
                "content": (
                    "你是一位专业的数据中心能效优化研究报告撰写专家。"
                    "请基于研究材料撰写结构完整、内容翔实的研究报告。"
                    "使用Markdown格式，包含摘要、正文和结论。"
                    "请用中文撰写。"
                ),
            },
            {
                "role": "user",
                "content": (
                    f"研究问题：{state['query']}\n\n"
                    f"研究材料：\n{context}\n\n"
                    "请撰写一份完整的研究报告，包含：\n"
                    "1. 执行摘要\n"
                    "2. 研究背景\n"
                    "3. 主要发现与分析\n"
                    "4. 结论与建议\n"
                    "5. 参考来源（如有）"
                ),
            },
        ]
        report = await self.call_llm(messages, stream=True)

        # Extract sections
        report_sections = []
        current_section: dict = {"title": "报告", "content": ""}
        for line in report.split("\n"):
            if line.startswith("## "):
                if current_section["content"].strip():
                    report_sections.append(current_section)
                current_section = {"title": line[3:].strip(), "content": ""}
            else:
                current_section["content"] += line + "\n"
        if current_section["content"].strip():
            report_sections.append(current_section)

        return {
            "report": report,
            "report_sections": report_sections,
        }
