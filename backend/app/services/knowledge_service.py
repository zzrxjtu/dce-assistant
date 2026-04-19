"""
Knowledge service — document ingestion pipeline for DCE-Assistant.

Flow: upload file → extract text → chunk → embed → store in Milvus + PostgreSQL
"""
import io
import re
import uuid
from typing import Optional

from sqlalchemy.orm import Session

from models.knowledge import Document, KnowledgeBase
from services.embedding_service import embedding_service
from services.milvus_service import milvus_service
import logging

logger = logging.getLogger(__name__)

CHUNK_SIZE = 800    # characters
CHUNK_OVERLAP = 100


# ── Text utilities ────────────────────────────────────────────────────────────

def _chunk_text(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[str]:
    """Split *text* into overlapping fixed-size chunks."""
    text = re.sub(r'\s+', ' ', text).strip()
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return [c for c in chunks if len(c.strip()) > 20]


def _extract_text(filename: str, content: bytes) -> str:
    """Extract plain text from PDF, TXT, or MD files."""
    fname = filename.lower()
    if fname.endswith('.pdf'):
        # Try pypdf first, fall back to pdfplumber
        try:
            import pypdf
            reader = pypdf.PdfReader(io.BytesIO(content))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except ImportError:
            pass
        try:
            import pdfplumber
            with pdfplumber.open(io.BytesIO(content)) as pdf:
                return "\n".join(page.extract_text() or "" for page in pdf.pages)
        except Exception as e:
            logger.warning(f"PDF extraction failed: {e}")
            return ""
    elif fname.endswith(('.txt', '.md')):
        return content.decode('utf-8', errors='ignore')
    else:
        # Best-effort UTF-8 decode for unknown types
        return content.decode('utf-8', errors='ignore')


# ── Service ───────────────────────────────────────────────────────────────────

class KnowledgeService:

    # ── Knowledge base CRUD ───────────────────────────────────────────────────

    def create_knowledge_base(
        self,
        db: Session,
        user_id: str,
        name: str,
        description: str = "",
    ) -> KnowledgeBase:
        kb = KnowledgeBase(
            id=uuid.uuid4(),
            user_id=uuid.UUID(user_id) if isinstance(user_id, str) else user_id,
            name=name,
            description=description,
        )
        db.add(kb)
        db.commit()
        db.refresh(kb)
        return kb

    def get_knowledge_bases(self, db: Session, user_id: str) -> list[KnowledgeBase]:
        return (
            db.query(KnowledgeBase)
            .filter(KnowledgeBase.user_id == user_id)
            .order_by(KnowledgeBase.created_at.desc())
            .all()
        )

    def get_knowledge_base(
        self,
        db: Session,
        kb_id: str,
        user_id: str,
    ) -> Optional[KnowledgeBase]:
        return (
            db.query(KnowledgeBase)
            .filter(KnowledgeBase.id == kb_id, KnowledgeBase.user_id == user_id)
            .first()
        )

    def delete_knowledge_base(self, db: Session, kb_id: str, user_id: str) -> bool:
        kb = self.get_knowledge_base(db, kb_id, user_id)
        if not kb:
            return False
        docs = db.query(Document).filter(Document.knowledge_base_id == kb_id).all()
        for doc in docs:
            db.delete(doc)
        db.delete(kb)
        db.commit()
        return True

    # ── Document CRUD ─────────────────────────────────────────────────────────

    def get_documents(
        self,
        db: Session,
        kb_id: str,
        user_id: str,
    ) -> list[Document]:
        return (
            db.query(Document)
            .filter(Document.knowledge_base_id == kb_id, Document.user_id == user_id)
            .order_by(Document.created_at.desc())
            .all()
        )

    async def upload_document(
        self,
        db: Session,
        kb_id: str,
        user_id: str,
        filename: str,
        content: bytes,
    ) -> Document:
        """
        Full ingestion pipeline:
          1. Create a ``processing`` DB record immediately (so the client gets an ID).
          2. Extract text from the file.
          3. Split into overlapping chunks.
          4. Generate embeddings for every chunk.
          5. Insert chunk vectors into Milvus.
          6. Update the DB record to ``completed`` (or ``failed``).
        """
        doc = Document(
            id=uuid.uuid4(),
            knowledge_base_id=uuid.UUID(kb_id) if isinstance(kb_id, str) else kb_id,
            user_id=uuid.UUID(user_id) if isinstance(user_id, str) else user_id,
            filename=filename,
            status="processing",
            chunk_count=0,
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

        try:
            text = _extract_text(filename, content)
            if not text.strip():
                raise ValueError("No text could be extracted from the document")

            chunks = _chunk_text(text)
            embeddings = await embedding_service.embed_batch(chunks)

            await milvus_service.insert_chunks(
                doc_id=str(doc.id),
                kb_id=str(kb_id),
                user_id=str(user_id),
                chunks=chunks,
                embeddings=embeddings,
            )

            doc.status = "completed"
            doc.chunk_count = len(chunks)

        except Exception as e:
            logger.error(f"Document processing failed for '{filename}': {e}")
            doc.status = "failed"

        db.commit()
        db.refresh(doc)
        return doc

    async def delete_document(self, db: Session, doc_id: str, user_id: str) -> bool:
        doc = (
            db.query(Document)
            .filter(Document.id == doc_id, Document.user_id == user_id)
            .first()
        )
        if not doc:
            return False
        await milvus_service.delete_document_chunks(doc_id)
        db.delete(doc)
        db.commit()
        return True


# Module-level singleton
knowledge_service = KnowledgeService()
