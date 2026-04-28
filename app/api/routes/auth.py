"""
Authentication Routes
======================
Endpoint: NexusCoreAPI - User Authentication & Authorization

ENDPOINTS:
  POST /auth/register  → create new account
  POST /auth/login     → get access + refresh tokens
  POST /auth/refresh   → get new access token using refresh token

INDUSTRY PRACTICE:
  Routes should be THIN.
  Route = receptionist at front desk.
  Receptionist does NOT make business decisions.
  Receptionist forwards request to the right department (service).

FLOW:
  Client → Route → Service → Repository → Database
  Database → Repository → Service → Route → Client
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    RefreshRequest,
)
from app.schemas.user import UserResponse
from app.services.auth_service import AuthService
from app.core.exceptions import AppException
from app.tasks.email_tasks import send_welcome_email

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────
# Router Setup
# ─────────────────────────────────────────
# prefix="/auth"  → all routes start with /auth
# tags=["Auth"]   → grouped in Swagger docs

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
)
async def register(
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new user.

    WHAT HAPPENS STEP BY STEP:
    1. FastAPI validates request body using RegisterRequest schema
       - email format checked
       - password length checked
       - full_name length checked
       If invalid → automatic 422 error (you write ZERO validation code)

    2. get_db dependency provides database session

    3. AuthService.register() is called
       - checks duplicate email
       - hashes password
       - creates user

    4. UserResponse schema converts User model to safe response
       - hashed_password is NOT included
       - only safe fields returned

    REQUEST EXAMPLE:
    POST /auth/register
    {
        "email": "alice@example.com",
        "password": "strongpass123",
        "full_name": "Alice Smith"
    }

    RESPONSE EXAMPLE:
    {
        "id": 1,
        "email": "alice@example.com",
        "full_name": "Alice Smith",
        "role": "viewer",
        "is_active": true,
        "created_at": "2024-01-15T10:30:00Z"
    }
    """
    try:
        service = AuthService(db)
        user = await service.register(data)
        
        # ✅ SEND WELCOME EMAIL IN BACKGROUND VIA CELERY
        # This returns IMMEDIATELY (doesn't wait for email to send)
        # Task is queued to Redis, Celery worker picks it up later
        send_welcome_email.delay(user.email, user.full_name)
        logger.info(f"Welcome email task queued for {user.email}")
        
        return user
    except AppException as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post(
    "/login",
    response_model=TokenResponse,
)
async def login(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Login and get tokens.

    WHAT HAPPENS:
    1. Find user by email
    2. Verify password against hash
    3. Generate access token (15 min)
    4. Generate refresh token (7 days)
    5. Return both tokens

    REQUEST:
    POST /auth/login
    {
        "email": "alice@example.com",
        "password": "strongpass123"
    }

    RESPONSE:
    {
        "access_token": "eyJ...",
        "refresh_token": "eyJ...",
        "token_type": "bearer"
    }

    CLIENT USAGE:
    After login, client stores tokens.
    On every API call, client sends:
      Authorization: Bearer <access_token>
    """
    try:
        service = AuthService(db)
        tokens = await service.login(data.email, data.password)
        return tokens
    except AppException as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post(
    "/refresh",
    response_model=TokenResponse,
)
async def refresh_token(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Get new access token using refresh token.

    WHEN IS THIS USED?
    Access token expires after 15 minutes.
    Instead of forcing user to login again:
    1. Client detects 401 error (token expired)
    2. Client sends refresh token to this endpoint
    3. Gets new access token
    4. Retries original request with new token
    
    User never notices the token expired.

    REQUEST:
    POST /auth/refresh
    {
        "refresh_token": "eyJ..."
    }

    RESPONSE:
    {
        "access_token": "new_eyJ...",
        "refresh_token": "eyJ...",
        "token_type": "bearer"
    }
    """
    try:
        service = AuthService(db)
        tokens = await service.refresh_tokens(data.refresh_token)
        return tokens
    except AppException as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)