"""
Security Module
===============

HANDLES:
1. Password hashing with bcrypt
2. JWT access token creation
3. JWT refresh token creation
4. Token decoding and validation

PASSWORD HASHING:
- bcrypt is intentionally SLOW → brute force harder
- Includes salt automatically → same password = different hash
- NEVER store plain passwords

ANALOGY:
Plain password stored = leaving house key under doormat
Hashed password stored = storing fingerprint scan result
You can verify the person, but can't reverse the fingerprint back to the person

JWT TOKENS:
- Access token  = short visitor badge (15 min)
- Refresh token = membership card (7 days)
- When badge expires, show membership card to get new badge
- If membership card stolen, it can be revoked
"""

from datetime import datetime, timedelta
from typing import Optional
import logging

from jose import jwt, JWTError
from passlib.context import CryptContext

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedException

logger = logging.getLogger(__name__)
settings = get_settings()

# ─────────────────────────────────────────
# Password Hashing Setup
# ─────────────────────────────────────────
# schemes=["bcrypt"]     → use bcrypt algorithm
# deprecated="auto"      → auto-handle old hash formats

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """
    Hash a plain text password.

    Input:  "mysecret123"
    Output: "\$2b$12$LJ3m4ys..." (irreversible)

    Used during: user registration, password change
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Check if plain password matches the stored hash.

    Used during: login

    HOW IT WORKS:
    1. Takes plain password
    2. Hashes it with same salt
    3. Compares result with stored hash
    4. Returns True/False
    """
    return pwd_context.verify(plain_password, hashed_password)


# ─────────────────────────────────────────
# JWT Token Functions
# ─────────────────────────────────────────

def create_access_token(
    user_id: int,
    role: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create short-lived access token.

    Contains:
    - sub: user ID (subject)
    - role: user role for RBAC
    - exp: expiry timestamp
    - type: "access" to distinguish from refresh

    Default expiry: 15 minutes
    """
    expire = datetime.utcnow() + (
        expires_delta
        or timedelta(minutes=settings.access_token_expire_minutes)
    )

    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": expire,
        "type": "access",
    }

    token = jwt.encode(
        payload,
        settings.secret_key,
        algorithm=settings.algorithm,
    )

    logger.debug(f"Access token created for user {user_id}")
    return token


def create_refresh_token(
    user_id: int,
    role: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create long-lived refresh token.

    Used ONLY to get new access token.
    NOT sent on every API request.

    Default expiry: 7 days
    """
    expire = datetime.utcnow() + (
        expires_delta
        or timedelta(days=settings.refresh_token_expire_days)
    )

    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": expire,
        "type": "refresh",
    }

    token = jwt.encode(
        payload,
        settings.secret_key,
        algorithm=settings.algorithm,
    )

    logger.debug(f"Refresh token created for user {user_id}")
    return token


def decode_token(token: str) -> dict:
    """
    Decode and validate JWT token.

    Checks:
    - Valid signature (not tampered)
    - Not expired
    - Correct algorithm

    Raises UnauthorizedException if invalid.
    """
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
        )
        return payload
    except JWTError as e:
        logger.warning(f"Token decode failed: {str(e)}")
        raise UnauthorizedException("Invalid or expired token")