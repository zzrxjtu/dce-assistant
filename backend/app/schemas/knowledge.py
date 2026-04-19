"""
Pydantic schemas for knowledge-base and document API endpoints.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class KnowledgeBaseCreate(BaseModel):
    name: str
    description: str = ""


class KnowledgeBaseResponse(BaseModel):
    id: str
    name: str
    description: str
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentResponse(BaseModel):
    id: str
    kb_id: str
    filename: str
    status: str
    chunk_count: int
    created_at: datetime

    class Config:
        from_attributes = True
