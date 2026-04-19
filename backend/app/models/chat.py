"""
Chat-related SQLAlchemy models for DCE-Assistant.

Models
------
- ChatSession   — a conversation thread
- ChatMessage   — individual message inside a session
- ChatAttachment — files uploaded in the context of a session/message
- LongTermMemory — compressed memory snapshots for a user
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import relationship

from core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ── ChatSession ───────────────────────────────────────────────────────────────

class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    title = Column(String(255), default="New Conversation", nullable=False)
    # "chat" | "deepsearch"
    session_type = Column(String(32), default="chat", nullable=False)

    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=_utcnow,
        onupdate=_utcnow,
        nullable=False,
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    user = relationship("User", back_populates="sessions")
    messages = relationship(
        "ChatMessage",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at",
        lazy="select",
    )
    memories = relationship(
        "LongTermMemory",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="select",
    )
    attachments = relationship(
        "ChatAttachment",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ChatSession id={self.id} title={self.title!r}>"


# ── ChatMessage ───────────────────────────────────────────────────────────────

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(
        UUID(as_uuid=True),
        ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # "user" | "assistant" | "system"
    role = Column(String(32), nullable=False)
    content = Column(Text, nullable=False, default="")
    # Chain-of-thought / reasoning content (optional)
    thinking = Column(Text, nullable=True)
    # Serialised list of reference documents / search snippets
    references_data = Column(JSONB, nullable=True)

    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    # ── Relationships ─────────────────────────────────────────────────────────
    session = relationship("ChatSession", back_populates="messages")
    attachment = relationship(
        "ChatAttachment",
        back_populates="message",
        uselist=False,
        lazy="select",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ChatMessage id={self.id} role={self.role!r}>"


# ── ChatAttachment ────────────────────────────────────────────────────────────

class ChatAttachment(Base):
    __tablename__ = "chat_attachments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # FK to the message that triggered the upload (nullable — can be pre-uploaded)
    message_id = Column(
        UUID(as_uuid=True),
        ForeignKey("chat_messages.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    session_id = Column(
        UUID(as_uuid=True),
        ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    filename = Column(String(512), nullable=False)
    file_type = Column(String(64), nullable=True)     # MIME type
    file_size = Column(BigInteger, nullable=True)      # bytes
    file_path = Column(String(1024), nullable=True)    # server-side storage path

    # Extracted plain-text content for embedding / context
    content_text = Column(Text, nullable=True)

    # "pending" | "processing" | "ready" | "failed"
    status = Column(String(32), default="pending", nullable=False)
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=_utcnow,
        onupdate=_utcnow,
        nullable=False,
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    message = relationship("ChatMessage", back_populates="attachment")
    session = relationship("ChatSession", back_populates="attachments")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ChatAttachment id={self.id} filename={self.filename!r}>"


# ── LongTermMemory ────────────────────────────────────────────────────────────

class LongTermMemory(Base):
    __tablename__ = "long_term_memories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    session_id = Column(
        UUID(as_uuid=True),
        ForeignKey("chat_sessions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Human-readable summary of the memory chunk
    summary = Column(Text, nullable=False, default="")
    # Structured key insights extracted by the LLM
    key_insights = Column(JSONB, nullable=True)
    # IDs of vectors stored in Milvus for this memory
    milvus_ids = Column(ARRAY(Text), nullable=True)
    # Approximate token count of the original content
    token_count = Column(Integer, default=0, nullable=False)

    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    # ── Relationships ─────────────────────────────────────────────────────────
    user = relationship("User", back_populates="memories")
    session = relationship("ChatSession", back_populates="memories")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<LongTermMemory id={self.id} user_id={self.user_id}>"
