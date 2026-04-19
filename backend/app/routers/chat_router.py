"""
Chat router for DCE-Assistant.

Endpoints
---------
POST /chat/completion   — SSE streaming chat completion (auth optional)
POST /chat/completion/authed — SSE streaming chat with session persistence (auth required)
"""

import asyncio
import json
import logging
import uuid
from typing import AsyncGenerator, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from core.database import get_db
from models.user import User
from routers.auth_router import get_current_user, get_current_user_required
from schemas.chat import ChatRequest, ChatWithAttachmentsRequest, SessionCreate
from services.chat_service import chat_service
from services.session_service import session_service
from services.memory_service import memory_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["Chat"])


# ── Background task helpers ───────────────────────────────────────────────────

async def _create_memory_background(user_id: str, session_id: str) -> None:
    """Background task to create memory from conversation history."""
    try:
        # Create a new DB session for the background task
        from core.database import SessionLocal
        db = SessionLocal()
        try:
            # Fetch recent messages
            messages = session_service.get_recent_history(db, uuid.UUID(session_id), limit=20)
            if messages:
                await memory_service.create_memory_from_conversation(
                    db=db,
                    user_id=user_id,
                    session_id=session_id,
                    messages=messages,
                )
                logger.info(f"Successfully created auto-memory for session {session_id}")
        finally:
            db.close()
    except Exception as exc:
        logger.error(f"Background memory creation failed: {exc}")


# ── SSE helpers ───────────────────────────────────────────────────────────────

def _sse(payload: dict) -> str:
    """Format a dict as an SSE data line."""
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post(
    "/completion",
    summary="SSE streaming chat completion",
    response_description="Server-Sent Events stream",
)
async def chat_completion(
    request: ChatRequest,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """
    Stream an LLM response for *request.question*.

    ### SSE event types

    | type       | payload fields         | description                    |
    |------------|------------------------|--------------------------------|
    | `thinking` | `content`              | Chain-of-thought reasoning     |
    | `answer`   | `content`              | Response text chunk            |
    | `meta`     | `session_id`, `msg_id` | Session / message identifiers  |
    | `done`     | `session_id`           | Stream complete                |
    | `error`    | `content`              | Error detail                   |

    The stream always ends with a bare ``data: [DONE]`` line.

    Authentication is **optional**.  When a valid Bearer token is supplied the
    conversation is persisted to the database.
    """
    # ── Resolve / create session ──────────────────────────────────────────────
    session_id: Optional[str] = request.session_id
    db_session = None
    history = []

    if current_user is not None:
        if session_id:
            try:
                sid_uuid = uuid.UUID(session_id)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="session_id must be a valid UUID",
                )
            db_session = session_service.get_session(db, sid_uuid, current_user.id)
            if db_session is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Session {session_id} not found",
                )
        else:
            # Auto-create a new session
            db_session = session_service.create_session(
                db,
                current_user.id,
                SessionCreate(title="New Conversation", session_type="chat"),
            )
            session_id = str(db_session.id)

        # Fetch recent history for context
        history = session_service.get_recent_history(db, db_session.id)

        # Persist the user's message immediately
        from schemas.chat import MessageCreate
        user_msg = session_service.add_message(
            db,
            db_session.id,
            MessageCreate(role="user", content=request.question),
        )
        # Auto-set session title from first question
        session_service.auto_title_session(db, db_session, request.question)

    # ── Accumulate the full streamed response for persistence ────────────────
    full_answer = []
    full_thinking = []
    assistant_msg_id: Optional[str] = None
    message_count = 0  # Track conversation length for auto-memory trigger

    async def generate() -> AsyncGenerator[str, None]:
        nonlocal assistant_msg_id, message_count

        # Send metadata event so the client knows the session_id early
        if session_id:
            yield _sse({"type": "meta", "session_id": session_id})

        async for chunk in chat_service.stream_chat_completion(
            question=request.question,
            session_id=session_id,
            history=history,
            kb_ids=request.kb_ids or [],
            user_id=str(current_user.id) if current_user else None,
        ):
            # Accumulate for DB persistence
            if chunk.startswith("data: ") and not chunk.strip() == "data: [DONE]":
                raw = chunk[len("data: "):].strip()
                try:
                    evt = json.loads(raw)
                    if evt.get("type") == "answer":
                        full_answer.append(evt.get("content", ""))
                    elif evt.get("type") == "thinking":
                        full_thinking.append(evt.get("content", ""))
                except json.JSONDecodeError:
                    pass

            yield chunk

        # Persist assistant reply to DB (best-effort, after stream)
        if current_user is not None and db_session is not None:
            try:
                from schemas.chat import MessageCreate as MC
                answer_text = "".join(full_answer)
                thinking_text = "".join(full_thinking) or None
                assistant_msg = session_service.add_message(
                    db,
                    db_session.id,
                    MC(role="assistant", content=answer_text, thinking=thinking_text),
                )
                assistant_msg_id = str(assistant_msg.id)

                # Count messages in this session for auto-memory trigger
                message_count = len(session_service.get_recent_history(db, db_session.id, limit=100))
            except Exception as exc:
                logger.warning("Failed to persist assistant message: %s", exc)

        # ── Auto-trigger memory creation after every 10 messages ──────────────
        if current_user is not None and db_session is not None and message_count >= 10 and message_count % 10 == 0:
            try:
                # Run memory creation in background (non-blocking)
                asyncio.create_task(_create_memory_background(
                    user_id=str(current_user.id),
                    session_id=str(db_session.id),
                ))
                logger.info(f"Auto-triggered memory creation for session {db_session.id} after {message_count} messages")
            except Exception as exc:
                logger.warning("Failed to trigger auto-memory creation: %s", exc)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",   # disable Nginx buffering
            "Connection": "keep-alive",
        },
    )


@router.post(
    "/completion/authed",
    summary="SSE streaming chat completion (authentication required)",
    response_description="Server-Sent Events stream",
)
async def chat_completion_authed(
    request: ChatWithAttachmentsRequest,
    current_user: User = Depends(get_current_user_required),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """
    Authenticated variant of ``/chat/completion``.
    Supports additional *attachment_ids* for file-context injection.
    """
    # ── Resolve / create session ──────────────────────────────────────────────
    session_id: Optional[str] = request.session_id
    db_session = None
    history = []

    if session_id:
        try:
            sid_uuid = uuid.UUID(session_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="session_id must be a valid UUID",
            )
        db_session = session_service.get_session(db, sid_uuid, current_user.id)
        if db_session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found",
            )
    else:
        # Auto-create a new session
        from schemas.chat import SessionCreate
        db_session = session_service.create_session(
            db,
            current_user.id,
            SessionCreate(title="New Conversation", session_type="chat"),
        )
        session_id = str(db_session.id)

    # Fetch recent history for context
    history = session_service.get_recent_history(db, db_session.id)

    # ── Query attachment content ──────────────────────────────────────────────
    attachment_context = None
    if request.attachment_ids:
        from models.chat import ChatAttachment
        try:
            attachment_uuids = [uuid.UUID(aid) for aid in request.attachment_ids]
            attachments = (
                db.query(ChatAttachment)
                .filter(
                    ChatAttachment.id.in_(attachment_uuids),
                    ChatAttachment.user_id == current_user.id,
                    ChatAttachment.status == "ready",
                )
                .all()
            )
            if attachments:
                attachment_texts = []
                for att in attachments:
                    if att.content_text:
                        attachment_texts.append(
                            f"【附件：{att.filename}】\n{att.content_text}"
                        )
                if attachment_texts:
                    attachment_context = (
                        "以下是用户上传的附件内容，请结合这些内容回答问题：\n\n"
                        + "\n\n---\n\n".join(attachment_texts)
                        + "\n\n---\n以上是附件内容。"
                    )
        except (ValueError, Exception) as exc:
            logger.warning("Failed to load attachments: %s", exc)

    # Persist the user's message immediately
    from schemas.chat import MessageCreate
    user_msg = session_service.add_message(
        db,
        db_session.id,
        MessageCreate(role="user", content=request.question),
    )
    # Auto-set session title from first question
    session_service.auto_title_session(db, db_session, request.question)

    # ── Accumulate the full streamed response for persistence ────────────────
    full_answer = []
    full_thinking = []
    assistant_msg_id: Optional[str] = None
    message_count = 0  # Track conversation length for auto-memory trigger

    async def generate() -> AsyncGenerator[str, None]:
        nonlocal assistant_msg_id, message_count

        # Send metadata event so the client knows the session_id early
        if session_id:
            yield _sse({"type": "meta", "session_id": session_id})

        async for chunk in chat_service.stream_chat_completion(
            question=request.question,
            session_id=session_id,
            history=history,
            kb_ids=request.kb_ids or [],
            user_id=str(current_user.id),
            attachment_context=attachment_context,
        ):
            # Accumulate for DB persistence
            if chunk.startswith("data: ") and not chunk.strip() == "data: [DONE]":
                raw = chunk[len("data: "):].strip()
                try:
                    evt = json.loads(raw)
                    if evt.get("type") == "answer":
                        full_answer.append(evt.get("content", ""))
                    elif evt.get("type") == "thinking":
                        full_thinking.append(evt.get("content", ""))
                except json.JSONDecodeError:
                    pass

            yield chunk

        # Persist assistant reply to DB (best-effort, after stream)
        try:
            from schemas.chat import MessageCreate as MC
            answer_text = "".join(full_answer)
            thinking_text = "".join(full_thinking) or None
            assistant_msg = session_service.add_message(
                db,
                db_session.id,
                MC(role="assistant", content=answer_text, thinking=thinking_text),
            )
            assistant_msg_id = str(assistant_msg.id)

            # Count messages in this session for auto-memory trigger
            message_count = len(session_service.get_recent_history(db, db_session.id, limit=100))
        except Exception as exc:
            logger.warning("Failed to persist assistant message: %s", exc)

        # ── Auto-trigger memory creation after every 10 messages ──────────────
        if message_count >= 10 and message_count % 10 == 0:
            try:
                # Run memory creation in background (non-blocking)
                asyncio.create_task(_create_memory_background(
                    user_id=str(current_user.id),
                    session_id=str(db_session.id),
                ))
                logger.info(f"Auto-triggered memory creation for session {db_session.id} after {message_count} messages")
            except Exception as exc:
                logger.warning("Failed to trigger auto-memory creation: %s", exc)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@router.get(
    "/health",
    summary="Chat service health check",
)
async def chat_health() -> dict:
    """Simple liveness probe for the chat service."""
    return {"status": "ok", "service": "chat"}
