"""
Research state for DCE-Assistant deep research.
"""
from typing import TypedDict, Optional, Any
from enum import Enum


class ResearchPhase(str, Enum):
    INIT = "init"
    PLANNER = "planner"
    EXPLORER = "explorer"
    ANALYZER = "analyzer"
    SYNTHESIZER = "synthesizer"
    COMPOSER = "composer"
    REVIEWER = "reviewer"
    COMPLETE = "complete"
    ERROR = "error"


class ResearchState(TypedDict):
    # Input
    query: str
    session_id: Optional[str]
    user_id: str
    max_iterations: int
    iteration: int

    # Phase tracking
    current_phase: ResearchPhase
    phases_completed: list[str]

    # Architect output
    outline: Optional[str]
    sub_questions: list[str]
    research_plan: Optional[str]

    # Scout output (web search results)
    search_results: list[dict]  # [{query, results: [{title, url, snippet}]}]
    urls_visited: list[str]

    # Analyst output
    data_points: list[dict]    # [{metric, value, source, unit}]
    key_findings: list[str]
    charts: list[dict]         # [{title, type, data, description}]

    # Wizard output (knowledge graph + synthesis)
    entities: list[dict]       # [{name, type, description}]
    relationships: list[dict]  # [{source, target, relation}]
    synthesis: Optional[str]

    # Writer output
    report: Optional[str]
    report_sections: list[dict]  # [{title, content}]

    # Critic output
    critic_feedback: Optional[str]
    quality_score: float
    needs_revision: bool

    # Metadata
    error: Optional[str]
    checkpoint_id: Optional[str]


def create_initial_state(
    query: str,
    user_id: str,
    session_id: Optional[str] = None,
    max_iterations: int = 1,
) -> ResearchState:
    return ResearchState(
        query=query,
        session_id=session_id,
        user_id=user_id,
        max_iterations=max_iterations,
        iteration=0,
        current_phase=ResearchPhase.INIT,
        phases_completed=[],
        outline=None,
        sub_questions=[],
        research_plan=None,
        search_results=[],
        urls_visited=[],
        data_points=[],
        key_findings=[],
        charts=[],
        entities=[],
        relationships=[],
        synthesis=None,
        report=None,
        report_sections=[],
        critic_feedback=None,
        quality_score=0.0,
        needs_revision=False,
        error=None,
        checkpoint_id=None,
    )
