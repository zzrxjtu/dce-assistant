"""
Checkpoint service — persist and restore research state to/from PostgreSQL.
"""
import uuid
from sqlalchemy.orm import Session
from models.research import ResearchCheckpoint
import logging

logger = logging.getLogger(__name__)


class CheckpointService:
    """CRUD helpers for :class:`ResearchCheckpoint` records.

    Note: ResearchCheckpoint uses session_id as the main lookup key.
    The 'research_id' in the API maps to session_id in the model.
    """

    def save_checkpoint(
        self,
        db: Session,
        research_id: str,
        query: str,
        user_id: str,
        session_id: str | None,
        phase: str,
        state_data: dict,
        ui_state: dict | None = None,
    ) -> ResearchCheckpoint:
        """Create or update a checkpoint for *research_id* (stored as session_id)."""
        cp = (
            db.query(ResearchCheckpoint)
            .filter(ResearchCheckpoint.session_id == research_id)
            .first()
        )
        if cp:
            cp.phase = phase
            cp.state_json = state_data
            if ui_state is not None:
                cp.ui_state_json = ui_state
        else:
            uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
            cp = ResearchCheckpoint(
                id=uuid.uuid4(),
                session_id=research_id,   # use research_id as session_id
                user_id=uid,
                query=query,
                phase=phase,
                state_json=state_data,
                ui_state_json=ui_state or {},
                status="running",
            )
            db.add(cp)
        db.commit()
        db.refresh(cp)
        return cp

    def get_checkpoint(
        self, db: Session, research_id: str, user_id: str
    ) -> ResearchCheckpoint | None:
        """Return the checkpoint for *research_id* owned by *user_id*, or ``None``."""
        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        return (
            db.query(ResearchCheckpoint)
            .filter(
                ResearchCheckpoint.session_id == research_id,
                ResearchCheckpoint.user_id == uid,
            )
            .first()
        )

    def list_checkpoints(
        self, db: Session, user_id: str
    ) -> list[ResearchCheckpoint]:
        """Return up to 20 most-recent checkpoints for *user_id*."""
        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        return (
            db.query(ResearchCheckpoint)
            .filter(ResearchCheckpoint.user_id == uid)
            .order_by(ResearchCheckpoint.created_at.desc())
            .limit(20)
            .all()
        )

    def delete_checkpoint(
        self, db: Session, research_id: str, user_id: str
    ) -> bool:
        """Delete the checkpoint and return ``True``, or ``False`` if not found."""
        cp = self.get_checkpoint(db, research_id, user_id)
        if not cp:
            return False
        db.delete(cp)
        db.commit()
        return True


checkpoint_service = CheckpointService()
