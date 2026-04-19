"""
LangGraph-based deep research workflow for DCE-Assistant.
Streams real-time SSE events as each agent phase completes.
"""
import json
import uuid
from typing import AsyncGenerator

from .state import ResearchState, ResearchPhase, create_initial_state
from .agents.architect import ArchitectAgent
from .agents.scout import ScoutAgent
from .agents.data_analyst import DataAnalystAgent
from .agents.wizard import WizardAgent
from .agents.writer import WriterAgent
from .agents.critic import CriticAgent
from core.redis_client import RedisCache
import logging

logger = logging.getLogger(__name__)


# ── SSE helpers ───────────────────────────────────────────────────────────────

def sse_event(event: str, data: dict) -> str:
    """Format a single SSE event block."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


# ── Research graph ────────────────────────────────────────────────────────────

class DeepResearchGraph:
    """Orchestrates the six-phase deep research pipeline."""

    def __init__(self):
        self.architect = ArchitectAgent()
        self.scout = ScoutAgent()
        self.analyst = DataAnalystAgent()
        self.wizard = WizardAgent()
        self.writer = WriterAgent()
        self.critic = CriticAgent()

    async def run_stream(
        self,
        query: str,
        user_id: str,
        session_id: str | None,
        research_id: str,
        max_iterations: int = 1,
        cache: RedisCache | None = None,
    ) -> AsyncGenerator[str, None]:
        """Run research pipeline and yield SSE-formatted event strings."""
        state: ResearchState = create_initial_state(
            query, user_id, session_id, max_iterations
        )

        # Ordered phases: (enum, display name)
        phases = [
            (ResearchPhase.ARCHITECT, "研究规划"),
            (ResearchPhase.SCOUT,     "信息检索"),
            (ResearchPhase.ANALYST,   "数据分析"),
            (ResearchPhase.WIZARD,    "知识综合"),
            (ResearchPhase.WRITER,    "报告撰写"),
            (ResearchPhase.CRITIC,    "质量评审"),
        ]
        total = len(phases)

        yield sse_event("research_start", {
            "research_id": research_id,
            "query": query,
            "total_phases": total,
        })

        try:
            for idx, (phase, phase_name) in enumerate(phases):
                # ── Cancellation check ────────────────────────────────────────
                if cache:
                    cancelled = await cache.get(f"research:cancel:{research_id}")
                    if cancelled:
                        yield sse_event("research_cancelled", {"research_id": research_id})
                        return

                yield sse_event("phase_start", {
                    "phase": phase.value,
                    "phase_name": phase_name,
                    "phase_index": idx,
                    "total_phases": total,
                })

                # ── Run agent ─────────────────────────────────────────────────
                if phase == ResearchPhase.ARCHITECT:
                    updates = await self.architect.run(state)
                    state = {**state, **updates, "current_phase": phase}
                    yield sse_event("architect_result", {
                        "outline": state.get("outline", ""),
                        "sub_questions": state.get("sub_questions", []),
                        "research_plan": state.get("research_plan", ""),
                    })

                elif phase == ResearchPhase.SCOUT:
                    updates = await self.scout.run(state)
                    state = {**state, **updates, "current_phase": phase}
                    yield sse_event("search_results", {
                        "results": state.get("search_results", []),
                        "urls_count": len(state.get("urls_visited", [])),
                    })

                elif phase == ResearchPhase.ANALYST:
                    updates = await self.analyst.run(state)
                    state = {**state, **updates, "current_phase": phase}
                    yield sse_event("analysis_result", {
                        "data_points": state.get("data_points", []),
                        "key_findings": state.get("key_findings", []),
                        "charts": state.get("charts", []),
                    })

                elif phase == ResearchPhase.WIZARD:
                    updates = await self.wizard.run(state)
                    state = {**state, **updates, "current_phase": phase}
                    yield sse_event("knowledge_graph", {
                        "entities": state.get("entities", []),
                        "relationships": state.get("relationships", []),
                        "synthesis": state.get("synthesis", ""),
                    })

                elif phase == ResearchPhase.WRITER:
                    updates = await self.writer.run(state)
                    state = {**state, **updates, "current_phase": phase}
                    # Stream report in chunks so the frontend can show progressive rendering
                    report = state.get("report", "")
                    chunk_size = 80
                    for i in range(0, len(report), chunk_size):
                        yield sse_event("report_chunk", {
                            "text": report[i: i + chunk_size],
                        })

                elif phase == ResearchPhase.CRITIC:
                    updates = await self.critic.run(state)
                    state = {**state, **updates, "current_phase": phase}
                    yield sse_event("critic_result", {
                        "quality_score": state.get("quality_score", 0.0),
                        "feedback": state.get("critic_feedback", ""),
                        "needs_revision": state.get("needs_revision", False),
                    })

                yield sse_event("phase_complete", {
                    "phase": phase.value,
                    "phase_name": phase_name,
                    "phase_index": idx,
                })

            # ── Final summary event ───────────────────────────────────────────
            yield sse_event("research_complete", {
                "research_id": research_id,
                "quality_score": state.get("quality_score", 0.0),
                "report": state.get("report", ""),
                "charts": state.get("charts", []),
                "entities": state.get("entities", []),
                "relationships": state.get("relationships", []),
                "synthesis": state.get("synthesis", ""),
            })

        except Exception as exc:
            logger.error(f"[DeepResearch] Pipeline error: {exc}", exc_info=True)
            yield sse_event("research_error", {"error": str(exc)})


# Singleton instance reused across requests
deep_research_graph = DeepResearchGraph()
