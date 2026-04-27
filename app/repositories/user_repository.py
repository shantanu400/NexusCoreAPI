"""
User Repository
================

ONLY talks to database. No business logic here.

WHY?
- If we change database, only this file changes
- Easy to mock in tests
- All user DB operations in one place
- Service layer stays clean

ANALOGY:
Repository = warehouse worker
Only knows how to store, find, update, remove items.
Doesn't make business decisions.
"""

import logging
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.user import User

logger = logging.getLogger(__name__)


class UserRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, user_id: int) -> Optional[User]:
        """Find user by ID."""
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Find user by email.

        This uses the INDEX on email column.
        Without index → slow full table scan.
        With index → instant lookup.
        """
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[User], int]:
        """
        Get paginated users.

        Returns: (list of users, total count)

        WHY two queries?
        1. Count total users → for pagination info
        2. Fetch one page → actual data

        Client needs to know: "page 2 of 50 pages"
        """
        # Total count
        count_result = await self.db.execute(
            select(func.count()).select_from(User)
        )
        total = count_result.scalar()

        # Fetch page
        result = await self.db.execute(
            select(User)
            .offset(skip)
            .limit(limit)
            .order_by(User.created_at.desc())  # newest first
        )
        users = list(result.scalars().all())

        return users, total

    async def create(self, user: User) -> User:
        """Insert new user into database."""
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)  # get auto-generated fields (id, created_at)
        logger.info(f"User created: id={user.id}, email={user.email}")
        return user

    async def update(self, user: User) -> User:
        """Save changes to existing user."""
        await self.db.commit()
        await self.db.refresh(user)
        logger.info(f"User updated: id={user.id}")
        return user

    async def delete(self, user: User) -> None:
        """Permanently delete user."""
        await self.db.delete(user)
        await self.db.commit()
        logger.info(f"User deleted: id={user.id}")

        