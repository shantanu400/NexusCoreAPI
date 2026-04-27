"""
User Schemas
============

Different schemas for different purposes:
- UserResponse: what we return to client (NO password)
- UserUpdate: what client can modify
- UserListResponse: paginated list
"""

from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional

from app.models.user import UserRole


class UserResponse(BaseModel):
    """
    What API returns for user data.

    NOTICE: NO hashed_password field!

    WHY?
    Client should NEVER see the password hash.
    Even hashed passwords should not be exposed.

    from_attributes = True allows converting
    SQLAlchemy model → Pydantic schema automatically.
    """
    id: int
    email: str
    full_name: Optional[str]
    role: UserRole
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    """What client can update."""
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None


class UserListResponse(BaseModel):
    """
    Paginated user list.

    WHY pagination?
    Returning 1 million users in one response = crash.
    Always return in pages.

    ANALOGY:
    Google shows 10 results per page, not all 1 billion.
    """
    users: list[UserResponse]
    total: int
    page: int
    limit: int