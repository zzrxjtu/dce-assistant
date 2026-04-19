"""
Pydantic schemas for user-related API endpoints.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


# ── Request schemas ───────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    """Payload for POST /auth/register."""

    username: str = Field(..., min_length=3, max_length=64, description="Unique username")
    email: EmailStr = Field(..., description="Unique e-mail address")
    password: str = Field(..., min_length=8, max_length=128, description="Plain-text password (hashed server-side)")

    @field_validator("username")
    @classmethod
    def username_alphanumeric(cls, v: str) -> str:
        if not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError("Username may only contain letters, digits, hyphens and underscores")
        return v.lower()


class UserLogin(BaseModel):
    """Payload for POST /auth/login."""

    username: str = Field(..., description="Username or e-mail address")
    password: str = Field(..., description="Plain-text password")


class UserUpdate(BaseModel):
    """Payload for PATCH /auth/me (all fields optional)."""

    email: Optional[EmailStr] = None
    password: Optional[str] = Field(None, min_length=8, max_length=128)


# ── Response schemas ──────────────────────────────────────────────────────────

class UserResponse(BaseModel):
    """Safe user representation returned to clients (no password hash)."""

    id: UUID
    username: str
    email: str
    is_active: bool
    is_superuser: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Token schema ──────────────────────────────────────────────────────────────

class Token(BaseModel):
    """JWT token response returned after successful login / registration."""

    access_token: str
    token_type: str = "bearer"
    user: Optional[UserResponse] = None


class TokenData(BaseModel):
    """Decoded JWT payload (used internally by auth dependencies)."""

    user_id: Optional[str] = None
    username: Optional[str] = None
