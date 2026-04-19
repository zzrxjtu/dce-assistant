"""
Pydantic schemas for chat / session API endpoints.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


# ── Chat request schemas ──────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    """Base payload for a chat completion request."""

    session_id: Optional[str] = Field(
        None,
        description="Existing session UUID; omit to start a new session automatically",
    )
    question: str = Field(..., min_length=1, description="User's question or prompt")
    search_knowledge: bool = Field(
        False,
        description="Whether to query the user's knowledge bases before generating a response",
    )
    search_web: bool = Field(
        False,
        description="Whether to run a live web search before generating a response",
    )
    kb_ids: Optional[List[str]] = Field(
        None,
        description="Explicit list of knowledge-base IDs to search; overrides search_knowledge when provided",
    )


class ChatWithAttachmentsRequest(ChatRequest):
    """Chat request that may include previously-uploaded attachment IDs."""

    attachment_ids: List[str] = Field(
        default_factory=list,
        description="UUIDs of ChatAttachment rows to include as context",
    )


class DeepSearchRequest(BaseModel):
    """Payload for a deep-research (multi-agent) query."""

    session_id: Optional[str] = Field(None)
    query: str = Field(..., min_length=1)
    max_iterations: int = Field(3, ge=1, le=10)
    enable_web_search: bool = True
    enable_knowledge_search: bool = True


# ── Message schemas ───────────────────────────────────────────────────────────

class MessageCreate(BaseModel):
    """Payload for manually inserting a message into a session."""

    role: str = Field(..., pattern="^(user|assistant|system)$")
    content: str = Field(..., min_length=0)
    thinking: Optional[str] = None
    references_data: Optional[List[Dict[str, Any]]] = None


class MessageResponse(BaseModel):
    """A single message returned from the API."""

    id: UUID
    session_id: UUID
    role: str
    content: str
    thinking: Optional[str] = None
    references_data: Optional[List[Dict[str, Any]]] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Session schemas ───────────────────────────────────────────────────────────

class SessionCreate(BaseModel):
    """Payload for POST /sessions."""

    title: Optional[str] = Field(
        None,
        max_length=255,
        description="Human-readable session title; auto-generated if omitted",
    )
    session_type: Optional[str] = Field(
        "chat",
        pattern="^(chat|deepsearch)$",
        description="Session type: 'chat' or 'deepsearch'",
    )


class SessionUpdate(BaseModel):
    """Payload for PUT /sessions/{session_id}."""

    title: Optional[str] = Field(None, max_length=255)
    session_type: Optional[str] = Field(None, pattern="^(chat|deepsearch)$")


class SessionResponse(BaseModel):
    """Session metadata returned to the client."""

    id: UUID
    user_id: UUID
    title: str
    session_type: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SessionDetailResponse(SessionResponse):
    """Session with full message history."""

    messages: List[MessageResponse] = Field(default_factory=list)


# ── Attachment schemas ────────────────────────────────────────────────────────

class AttachmentResponse(BaseModel):
    """File attachment metadata returned to the client."""

    id: UUID
    session_id: UUID
    filename: str
    file_type: Optional[str] = None
    file_size: Optional[int] = None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Generic response wrappers ─────────────────────────────────────────────────

class SuccessResponse(BaseModel):
    """Generic success acknowledgement."""

    success: bool = True
    message: str = "OK"


class ErrorResponse(BaseModel):
    """Generic error response."""

    success: bool = False
    error: str
    detail: Optional[str] = None
