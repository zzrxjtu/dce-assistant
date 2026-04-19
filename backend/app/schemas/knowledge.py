"""
Pydantic schemas for knowledge-base and document API endpoints.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_serializer


class KnowledgeBaseCreate(BaseModel):
    name: str
    description: str = ""


class KnowledgeBaseResponse(BaseModel):
    id: UUID
    name: str
    description: str
    created_at: datetime

    @field_serializer('id')
    def serialize_id(self, value: UUID) -> str:
        return str(value)

    class Config:
        from_attributes = True


class DocumentResponse(BaseModel):
    id: UUID
    kb_id: UUID = Field(alias='knowledge_base_id')
    filename: str
    status: str
    chunk_count: int
    created_at: datetime

    @field_serializer('id', 'kb_id')
    def serialize_uuid(self, value: UUID) -> str:
        return str(value)

    class Config:
        from_attributes = True
        populate_by_name = True
