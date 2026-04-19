"""
Memory router — CRUD and vector search for long-term memories.

Endpoints
---------
GET    /memory/          — list all memories for the authenticated user
POST   /memory/          — manually create a memory
POST   /memory/search    — semantic search over memories
DELETE /memory/{id}      — delete a memory
"""
import logging
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from core.database import get_db
from routers.auth_router import get_current_user_required
from models.user import User
from services.memory_service import memory_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/memory", tags=["Memory"])


# ── Pydantic schemas ──────────────────────────────────────────────────────────

class MemoryCreate(BaseModel):
    summary: str
    key_insights: Optional[List[str]] = []


class MemoryResponse(BaseModel):
    id: str
    summary: str
    key_insights: Optional[List[str]] = []
    token_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class MemorySearchRequest(BaseModel):
    query: str
    top_k: int = 5


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/", response_model=List[MemoryResponse], summary="List all memories")
def list_memories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """Return all long-term memories for the authenticated user, newest first."""
    memories = memory_service.get_memories(db, str(current_user.id))
    return [
        MemoryResponse(
            id=str(m.id),
            summary=m.summary,
            key_insights=m.key_insights or [],
            token_count=m.token_count or 0,
            created_at=m.created_at,
        )
        for m in memories
    ]


@router.post(
    "/",
    response_model=MemoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Manually create a memory",
)
async def create_memory(
    data: MemoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """Create a memory entry without LLM summarization (manual input)."""
    memory = await memory_service.create_memory_manual(
        db,
        user_id=str(current_user.id),
        summary=data.summary,
        key_insights=data.key_insights,
    )
    return MemoryResponse(
        id=str(memory.id),
        summary=memory.summary,
        key_insights=memory.key_insights or [],
        token_count=memory.token_count or 0,
        created_at=memory.created_at,
    )


@router.post("/search", summary="Semantic search over memories")
async def search_memories(
    data: MemorySearchRequest,
    current_user: User = Depends(get_current_user_required),
):
    """
    Embed the query and retrieve the top-k most semantically similar memories
    from Milvus.
    """
    hits = await memory_service.retrieve_memories(
        data.query, str(current_user.id), data.top_k
    )
    return {"results": hits, "count": len(hits)}


@router.delete("/{memory_id}", summary="Delete a memory")
async def delete_memory(
    memory_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """Remove a memory from both PostgreSQL and the Milvus vector store."""
    ok = await memory_service.delete_memory(db, memory_id, str(current_user.id))
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Memory not found or does not belong to this user",
        )
    return {"message": "Memory deleted successfully", "id": memory_id}
