"""
Session service — CRUD operations for ChatSession and ChatMessage.

All database interactions go through this service so that routers stay thin.
"""

import uuid
from typing import List, Optional, Tuple

from sqlalchemy import desc
from sqlalchemy.orm import Session

from models.chat import ChatMessage, ChatSession
from schemas.chat import MessageCreate, SessionCreate, SessionUpdate


class SessionService:
    """Stateless service; each method receives a DB session as its first arg."""

    # ── Sessions ──────────────────────────────────────────────────────────────

    def create_session(
        self,
        db: Session,
        user_id: uuid.UUID,
        payload: SessionCreate,
    ) -> ChatSession:
        """Create and persist a new chat session."""
        title = payload.title or "New Conversation"
        session = ChatSession(
            user_id=user_id,
            title=title,
            session_type=payload.session_type or "chat",
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        return session

    def get_session(
        self,
        db: Session,
        session_id: uuid.UUID,
        user_id: Optional[uuid.UUID] = None,
    ) -> Optional[ChatSession]:
        """
        Return a single session by *session_id*.

        When *user_id* is supplied the query is further filtered so that users
        can only access their own sessions.
        """
        query = db.query(ChatSession).filter(ChatSession.id == session_id)
        if user_id is not None:
            query = query.filter(ChatSession.user_id == user_id)
        return query.first()

    def list_sessions(
        self,
        db: Session,
        user_id: uuid.UUID,
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[ChatSession], int]:
        """
        Return a paginated list of sessions belonging to *user_id*.

        Returns ``(sessions, total_count)``.
        """
        base_query = (
            db.query(ChatSession)
            .filter(ChatSession.user_id == user_id)
            .order_by(desc(ChatSession.updated_at))
        )
        total = base_query.count()
        sessions = base_query.offset(offset).limit(limit).all()
        return sessions, total

    def update_session(
        self,
        db: Session,
        session: ChatSession,
        payload: SessionUpdate,
    ) -> ChatSession:
        """Apply *payload* changes to *session* and commit."""
        if payload.title is not None:
            session.title = payload.title
        if payload.session_type is not None:
            session.session_type = payload.session_type
        db.commit()
        db.refresh(session)
        return session

    def delete_session(self, db: Session, session: ChatSession) -> None:
        """Permanently delete *session* (cascade deletes messages etc.)."""
        db.delete(session)
        db.commit()

    def auto_title_session(
        self,
        db: Session,
        session: ChatSession,
        question: str,
    ) -> ChatSession:
        """
        Set an auto-generated title from the first user question (≤ 50 chars).

        Only updates if the session still has the default title.
        """
        if session.title == "New Conversation":
            session.title = question[:50].strip() + ("…" if len(question) > 50 else "")
            db.commit()
            db.refresh(session)
        return session

    # ── Messages ──────────────────────────────────────────────────────────────

    def add_message(
        self,
        db: Session,
        session_id: uuid.UUID,
        payload: MessageCreate,
    ) -> ChatMessage:
        """Append a new message to *session_id* and return it."""
        message = ChatMessage(
            session_id=session_id,
            role=payload.role,
            content=payload.content,
            thinking=payload.thinking,
            references_data=payload.references_data,
        )
        db.add(message)
        db.commit()
        db.refresh(message)
        return message

    def get_messages(
        self,
        db: Session,
        session_id: uuid.UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> List[ChatMessage]:
        """Return messages for *session_id*, ordered chronologically."""
        return (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at)
            .offset(offset)
            .limit(limit)
            .all()
        )

    def get_recent_history(
        self,
        db: Session,
        session_id: uuid.UUID,
        max_messages: int = 20,
    ) -> List[dict]:
        """
        Return the most recent *max_messages* as a list of ``{role, content}``
        dicts suitable for feeding directly to the LLM as a chat history.
        """
        messages = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session_id)
            .order_by(desc(ChatMessage.created_at))
            .limit(max_messages)
            .all()
        )
        # Reverse so that the history is in chronological order
        return [
            {"role": msg.role, "content": msg.content}
            for msg in reversed(messages)
        ]

    def update_message_content(
        self,
        db: Session,
        message: ChatMessage,
        content: str,
        thinking: Optional[str] = None,
        references_data: Optional[list] = None,
    ) -> ChatMessage:
        """Update the content of an existing message (e.g. after streaming)."""
        message.content = content
        if thinking is not None:
            message.thinking = thinking
        if references_data is not None:
            message.references_data = references_data
        db.commit()
        db.refresh(message)
        return message


# ── Module-level instance ─────────────────────────────────────────────────────
session_service = SessionService()
