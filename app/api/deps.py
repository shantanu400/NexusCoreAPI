"""
API Dependencies
=================

FastAPI dependency injection:
- Run code before route handler
- Reusable across routes
- Testable (can override in tests)

EXAMPLE:
@router.get("/profile")
async def profile(user = Depends(get_current_user)):
    # user is already authenticated here
    # if token was invalid, FastAPI already returned 401

ANALOGY:
Dependencies = security guards at building entrance.
Before you enter any room (route), guard checks your badge (token).
"""

import logging
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.core.exceptions import UnauthorizedException, ForbiddenException
from app.db.session import get_db
from app.repositories.user_repository import UserRepository
from app.models.user import User, UserRole

logger = logging.getLogger(__name__)

# This tells FastAPI to expect "Authorization: Bearer <token>" header
security_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Get current authenticated user from JWT token.

    FLOW:
    1. Extract token from Authorization header
    2. Decode and validate JWT
    3. Check it's an access token (not refresh)
    4. Find user in database
    5. Check user is active
    6. Return user object

    If ANY step fails → 401 Unauthorized
    """
    token = credentials.credentials

    # Decode token (raises UnauthorizedException if invalid)
    payload = decode_token(token)

    # Must be access token
    if payload.get("type") != "access":
        raise UnauthorizedException("Invalid token type")

    # Find user
    user_id = int(payload["sub"])
    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)

    if not user:
        raise UnauthorizedException("User not found")

    if not user.is_active:
        raise UnauthorizedException("Account deactivated")

    return user


def require_role(*roles: UserRole):
    """
    RBAC dependency factory.

    USAGE:
    @router.delete("/users/{id}")
    async def delete_user(
        user = Depends(require_role(UserRole.ADMIN))
    ):
        # Only admins reach here

    HOW IT WORKS:
    1. First runs get_current_user (auth check)
    2. Then checks if user's role is in allowed roles
    3. If not → 403 Forbidden
    """
    async def checker(
        current_user: User = Depends(get_current_user),
    ) -> User:
        if current_user.role not in roles:
            logger.warning(
                f"Access denied: user {current_user.id} "
                f"role={current_user.role} "
                f"required={[r.value for r in roles]}"
            )
            raise ForbiddenException(
                f"Requires role: {[r.value for r in roles]}"
            )
        return current_user

    return checker