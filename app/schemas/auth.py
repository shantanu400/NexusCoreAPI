"""
Authentication Schemas
======================

These define WHAT the API accepts and returns for auth endpoints.

SCHEMA vs MODEL reminder:
- Schema: API contract (what client sees)
- Model: DB structure (what database stores)
"""

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    """
    What client sends to register.

    Validates:
    - email must be valid email format
    - password must be 8-128 chars
    - full_name must be 2-100 chars
    """
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=100)


class LoginRequest(BaseModel):
    """What client sends to login."""
    email: EmailStr
    password: str = Field(min_length=1)


class TokenResponse(BaseModel):
    """
    What API returns after successful login.

    access_token: use this on every API call (short-lived)
    refresh_token: use this to get new access_token (long-lived)
    token_type: always "bearer"
    """
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    """Client sends refresh token to get new access token."""
    refresh_token: str