"""
User Service
=============
Service: NexusCoreAPI - User Management Module

Business logic for user management:
- Get user profile
- Update user
- List users (admin)
- Deactivate user (admin)
"""

import logging
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException, ForbiddenException
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserUpdate

logger = logging.getLogger(__name__)


class UserService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)

    async def get_user(self, user_id: int) -> User:
        """Get user by ID."""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundException("User", str(user_id))
        return user

    async def get_users(
        self,
        page: int = 1,
        limit: int = 20,
    ) -> tuple[list[User], int]:
        """
        Get paginated user list.

        PAGINATION:
        page=1, limit=20 → skip=0, get 20
        page=2, limit=20 → skip=20, get 20
        page=3, limit=20 → skip=40, get 20

        WHY?
        Never return all users at once.
        If you have 1 million users, returning all = crash.
        """
        skip = (page - 1) * limit
        users, total = await self.user_repo.get_all(skip=skip, limit=limit)
        return users, total

    async def update_user(
        self,
        user_id: int,
        data: UserUpdate,
        current_user: User,
    ) -> User:
        """
        Update user profile.

        BUSINESS RULES:
        - Users can update their own profile
        - Admin can update anyone
        - Cannot update other user's profile if not admin
        """
        # Check target user exists
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundException("User", str(user_id))

        # Authorization check
        if current_user.id != user_id and current_user.role != UserRole.ADMIN:
            raise ForbiddenException("Cannot update other user's profile")

        # Apply updates (only non-None fields)
        if data.full_name is not None:
            user.full_name = data.full_name
        if data.email is not None:
            user.email = data.email

        user = await self.user_repo.update(user)
        logger.info(f"User updated: {user.id} by {current_user.id}")
        return user

    async def deactivate_user(
        self,
        user_id: int,
        current_user: User,
    ) -> User:
        """
        Deactivate user (soft delete).

        WHY soft delete?
        - Hard delete loses data permanently
        - Soft delete = set is_active=False
        - Data preserved for auditing
        - Can reactivate later

        ONLY admin can deactivate.
        """
        if current_user.role != UserRole.ADMIN:
            raise ForbiddenException("Only admin can deactivate users")

        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundException("User", str(user_id))

        user.is_active = False
        user = await self.user_repo.update(user)

        logger.info(f"User deactivated: {user.id} by admin {current_user.id}")
        return user