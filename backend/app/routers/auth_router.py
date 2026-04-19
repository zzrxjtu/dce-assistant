"""
Authentication router for DCE-Assistant.

Endpoints
---------
POST /auth/register  — create a new account
POST /auth/login     — obtain a JWT
GET  /auth/me        — get the authenticated user's profile
"""

import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from core.database import get_db
from core.security import (
    create_access_token,
    decode_token,
    get_password_hash,
    verify_password,
)
from models.user import User
from schemas.user import Token, UserCreate, UserLogin, UserResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)


# ── Auth dependency ───────────────────────────────────────────────────────────

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """
    Extract and validate the Bearer JWT, returning the matching :class:`User`.

    Returns ``None`` (rather than raising) when no token is present, so that
    optional-auth endpoints can distinguish between "no user" and "bad token".
    Raises **401** when a token is present but invalid / expired.
    """
    if credentials is None:
        return None

    token_data = decode_token(credentials.credentials)
    if token_data is None or token_data.user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.query(User).filter(User.id == uuid.UUID(token_data.user_id)).first()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def get_current_user_required(
    user: Optional[User] = Depends(get_current_user),
) -> User:
    """
    Like :func:`get_current_user` but raises **401** when no token is provided.
    Use this for endpoints that *must* be authenticated.
    """
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post(
    "/register",
    response_model=Token,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
async def register(payload: UserCreate, db: Session = Depends(get_db)) -> Token:
    """
    Create a new user account and return an access token so the caller is
    immediately logged in after registration.
    """
    # Check uniqueness
    existing_username = (
        db.query(User).filter(User.username == payload.username.lower()).first()
    )
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already taken",
        )

    existing_email = (
        db.query(User).filter(User.email == payload.email.lower()).first()
    )
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="E-mail address already registered",
        )

    user = User(
        username=payload.username.lower(),
        email=payload.email.lower(),
        hashed_password=get_password_hash(payload.password),
        is_active=True,
        is_superuser=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    access_token = create_access_token(
        {"sub": str(user.id), "username": user.username}
    )
    logger.info("New user registered: %s", user.username)
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/login",
    response_model=Token,
    summary="Log in and receive a JWT access token",
)
async def login(payload: UserLogin, db: Session = Depends(get_db)) -> Token:
    """
    Authenticate with *username* (or e-mail) and *password*.
    Returns a JWT that must be sent as ``Authorization: Bearer <token>``
    on subsequent requests.
    """
    # Allow login by username OR e-mail
    user = (
        db.query(User)
        .filter(
            (User.username == payload.username.lower())
            | (User.email == payload.username.lower())
        )
        .first()
    )

    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )

    access_token = create_access_token(
        {"sub": str(user.id), "username": user.username}
    )
    logger.info("User logged in: %s", user.username)
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the authenticated user's profile",
)
async def get_me(
    current_user: User = Depends(get_current_user_required),
) -> UserResponse:
    """Return the profile of the currently authenticated user."""
    return UserResponse.model_validate(current_user)
