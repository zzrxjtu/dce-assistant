"""
Knowledge base router — CRUD for knowledge bases and documents.

Endpoints
---------
POST   /knowledge/bases                        — create a knowledge base
GET    /knowledge/bases                        — list knowledge bases
DELETE /knowledge/bases/{kb_id}                — delete a knowledge base
GET    /knowledge/bases/{kb_id}/documents      — list documents in a KB
POST   /knowledge/bases/{kb_id}/documents      — upload & ingest a document
DELETE /knowledge/documents/{doc_id}           — delete a document
"""
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from core.database import get_db
from routers.auth_router import get_current_user
from models.user import User
from schemas.knowledge import (
    DocumentResponse,
    KnowledgeBaseCreate,
    KnowledgeBaseResponse,
)
from services.knowledge_service import knowledge_service

router = APIRouter(prefix="/knowledge", tags=["Knowledge"])


# ── Knowledge bases ───────────────────────────────────────────────────────────

@router.post("/bases", response_model=KnowledgeBaseResponse, status_code=201)
def create_kb(
    data: KnowledgeBaseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new knowledge base for the authenticated user."""
    return knowledge_service.create_knowledge_base(
        db, current_user.id, data.name, data.description
    )


@router.get("/bases", response_model=List[KnowledgeBaseResponse])
def list_kbs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all knowledge bases owned by the authenticated user."""
    return knowledge_service.get_knowledge_bases(db, current_user.id)


@router.delete("/bases/{kb_id}")
def delete_kb(
    kb_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a knowledge base and all its documents."""
    ok = knowledge_service.delete_knowledge_base(db, kb_id, current_user.id)
    if not ok:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    return {"message": "Deleted"}


# ── Documents ─────────────────────────────────────────────────────────────────

@router.get("/bases/{kb_id}/documents", response_model=List[DocumentResponse])
def list_docs(
    kb_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all documents in a knowledge base."""
    kb = knowledge_service.get_knowledge_base(db, kb_id, current_user.id)
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    return knowledge_service.get_documents(db, kb_id, current_user.id)


@router.post(
    "/bases/{kb_id}/documents",
    response_model=DocumentResponse,
    status_code=201,
)
async def upload_doc(
    kb_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Upload a document to a knowledge base.

    The file is parsed, chunked, embedded, and indexed into Milvus
    asynchronously during this request.  The returned ``status`` field will
    be ``completed`` on success or ``failed`` if processing encountered an
    error.
    """
    kb = knowledge_service.get_knowledge_base(db, kb_id, current_user.id)
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    content = await file.read()
    doc = await knowledge_service.upload_document(
        db,
        kb_id=kb_id,
        user_id=current_user.id,
        filename=file.filename or "unknown",
        content=content,
    )
    return doc


@router.delete("/documents/{doc_id}")
async def delete_doc(
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a document and remove its vectors from Milvus."""
    ok = await knowledge_service.delete_document(db, doc_id, current_user.id)
    if not ok:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"message": "Deleted"}
