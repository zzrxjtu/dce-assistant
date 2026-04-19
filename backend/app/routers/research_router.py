"""
Research router — deep research SSE streaming + checkpoint management.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional

from core.database import get_db
from routers.auth_router import get_current_user
from models.user import User
from services.deep_research.service import run_research_stream
from services.checkpoint_service import checkpoint_service
from core.redis_client import RedisCache

router = APIRouter(prefix="/research", tags=["research"])


# ── Request / Response schemas ────────────────────────────────────────────────

class ResearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Research question")
    session_id: Optional[str] = None
    max_iterations: int = Field(default=1, ge=1, le=5)


# ── SSE stream endpoint ───────────────────────────────────────────────────────

@router.post("/stream", summary="Start a deep-research SSE stream")
async def research_stream(
    req: ResearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Initiates a multi-agent deep research pipeline and streams progress
    as Server-Sent Events.  The ``X-Research-ID`` response header carries
    the unique ID that can be used to cancel the run.
    """
    cache = RedisCache()
    research_id, gen = await run_research_stream(
        query=req.query,
        user_id=str(current_user.id),
        session_id=req.session_id,
        max_iterations=req.max_iterations,
        cache=cache,
    )

    async def event_generator():
        async for chunk in gen:
            yield chunk

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "X-Research-ID": research_id,
        },
    )


# ── Cancellation ──────────────────────────────────────────────────────────────

@router.post("/cancel/{research_id}", summary="Request cancellation of a running research")
async def cancel_research(
    research_id: str,
    current_user: User = Depends(get_current_user),
):
    cache = RedisCache()
    await cache.set(f"research:cancel:{research_id}", "1", expire=300)
    return {"message": "Cancellation requested", "research_id": research_id}


# ── Checkpoint endpoints ──────────────────────────────────────────────────────

@router.get("/checkpoints", summary="List user's research checkpoints")
def list_checkpoints(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    checkpoints = checkpoint_service.list_checkpoints(db, str(current_user.id))
    return [
        {
            "id": str(cp.id),
            "research_id": cp.session_id,  # session_id stores the research_id
            "query": cp.query,
            "phase": cp.phase,
            "created_at": cp.created_at.isoformat(),
        }
        for cp in checkpoints
    ]


@router.get("/checkpoints/{research_id}", summary="Get a single checkpoint")
def get_checkpoint(
    research_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cp = checkpoint_service.get_checkpoint(db, research_id, str(current_user.id))
    if not cp:
        raise HTTPException(status_code=404, detail="Checkpoint not found")
    return cp.to_dict()


@router.delete("/checkpoints/{research_id}", summary="Delete a checkpoint")
def delete_checkpoint(
    research_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ok = checkpoint_service.delete_checkpoint(db, research_id, str(current_user.id))
    if not ok:
        raise HTTPException(status_code=404, detail="Checkpoint not found")
    return {"message": "Deleted"}
