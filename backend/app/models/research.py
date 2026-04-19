"""
Research checkpoint SQLAlchemy model for DCE-Assistant.

Persists the full LangGraph state between iterations so that long-running
deep-research workflows can survive server restarts and can be resumed or
inspected at any point.
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ResearchCheckpoint(Base):
    __tablename__ = "research_checkpoints"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # The session_id is stored as a plain string so it can be used for
    # look-ups without requiring a DB-level FK (sessions may be ephemeral).
    session_id = Column(String(128), nullable=False, index=True)

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # The research query that triggered this run
    query = Column(Text, nullable=False, default="")

    # Workflow phase label (e.g. "planning", "scouting", "analysis", "writing")
    phase = Column(String(64), nullable=True)
    # Current iteration number (0-based)
    iteration = Column(Integer, default=0, nullable=False)

    # Full LangGraph state serialised to JSON
    state_json = Column(JSONB, nullable=True)
    # UI-visible intermediate state (agent events, search snippets, etc.)
    ui_state_json = Column(JSONB, nullable=True)

    # The final markdown report produced by the writer agent (if complete)
    final_report = Column(Text, nullable=True)

    # "running" | "completed" | "failed" | "cancelled"
    status = Column(String(32), default="running", nullable=False)
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=_utcnow,
        onupdate=_utcnow,
        nullable=False,
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    user = relationship("User", lazy="select")

    # ── Helpers ───────────────────────────────────────────────────────────────

    def to_dict(self) -> Dict[str, Any]:
        """Return a JSON-serialisable dictionary of all fields."""
        return {
            "id": str(self.id),
            "session_id": self.session_id,
            "user_id": str(self.user_id) if self.user_id else None,
            "query": self.query,
            "phase": self.phase,
            "iteration": self.iteration,
            "state_json": self.state_json,
            "ui_state_json": self.ui_state_json,
            "final_report": self.final_report,
            "status": self.status,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<ResearchCheckpoint id={self.id} "
            f"session={self.session_id!r} status={self.status!r}>"
        )
