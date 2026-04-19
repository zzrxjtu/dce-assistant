"""
Session router for DCE-Assistant.

All endpoints require authentication.

Endpoints
---------
POST   /sessions/                         — create session
GET    /sessions/                         — list user sessions (paginated)
GET    /sessions/{session_id}             — get session with messages
PUT    /sessions/{session_id}             — update session metadata
DELETE /sessions/{session_id}            — delete session
POST   /sessions/{session_id}/messages   — manually add a message
"""

import uuid
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from core.database import get_db
from models.user import User
from routers.auth_router import get_current_user_required
from schemas.chat import (
    MessageCreate,
    MessageResponse,
    SessionCreate,
    SessionDetailResponse,
    SessionResponse,
    SessionUpdate,
    SuccessResponse,
)
from services.session_service import session_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sessions", tags=["Sessions"])


# ── Helper ────────────────────────────────────────────────────────────────────

def _get_session_or_404(
    session_id: uuid.UUID,
    user_id: uuid.UUID,
    db: Session,
):
    """Return the session or raise 404 if not found / not owned by user."""
    sess = session_service.get_session(db, session_id, user_id)
    if sess is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session {session_id} not found",
        )
    return sess


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post(
    "/",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new chat session",
)
async def create_session(
    payload: SessionCreate,
    current_user: User = Depends(get_current_user_required),
    db: Session = Depends(get_db),
) -> SessionResponse:
    sess = session_service.create_session(db, current_user.id, payload)
    logger.info("Session created: %s by user %s", sess.id, current_user.id)
    return SessionResponse.model_validate(sess)


@router.get(
    "/",
    response_model=List[SessionResponse],
    summary="List the current user's sessions (most-recent first)",
)
async def list_sessions(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user_required),
    db: Session = Depends(get_db),
) -> List[SessionResponse]:
    sessions, _total = session_service.list_sessions(
        db, current_user.id, limit=limit, offset=offset
    )
    return [SessionResponse.model_validate(s) for s in sessions]


@router.get(
    "/{session_id}",
    response_model=SessionDetailResponse,
    summary="Get a session together with its full message history",
)
async def get_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user_required),
    db: Session = Depends(get_db),
) -> SessionDetailResponse:
    sess = _get_session_or_404(session_id, current_user.id, db)
    messages = session_service.get_messages(db, sess.id)
    detail = SessionDetailResponse.model_validate(sess)
    detail.messages = [MessageResponse.model_validate(m) for m in messages]
    return detail


@router.put(
    "/{session_id}",
    response_model=SessionResponse,
    summary="Update a session's title or type",
)
async def update_session(
    session_id: uuid.UUID,
    payload: SessionUpdate,
    current_user: User = Depends(get_current_user_required),
    db: Session = Depends(get_db),
) -> SessionResponse:
    sess = _get_session_or_404(session_id, current_user.id, db)
    sess = session_service.update_session(db, sess, payload)
    return SessionResponse.model_validate(sess)


@router.delete(
    "/{session_id}",
    response_model=SuccessResponse,
    summary="Delete a session and all its messages",
)
async def delete_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user_required),
    db: Session = Depends(get_db),
) -> SuccessResponse:
    sess = _get_session_or_404(session_id, current_user.id, db)
    session_service.delete_session(db, sess)
    logger.info("Session deleted: %s by user %s", session_id, current_user.id)
    return SuccessResponse(message=f"Session {session_id} deleted")


@router.post(
    "/{session_id}/messages",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Manually append a message to an existing session",
)
async def add_message(
    session_id: uuid.UUID,
    payload: MessageCreate,
    current_user: User = Depends(get_current_user_required),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """
    Useful for importing conversation history or persisting assistant responses
    that were streamed directly to the client.
    """
    _get_session_or_404(session_id, current_user.id, db)
    msg = session_service.add_message(db, session_id, payload)
    return MessageResponse.model_validate(msg)
