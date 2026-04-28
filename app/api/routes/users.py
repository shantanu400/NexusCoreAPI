"""
User Routes
============
Endpoint: NexusCoreAPI - User Management & Profile API

ENDPOINTS:
  GET    /users/me         → get my own profile (uses NexusCoreAPI Cache Service)
  GET    /users            → list all users (admin only)
  GET    /users/{user_id}  → get specific user
  PATCH  /users/{user_id}  → update user
  DELETE /users/{user_id}  → deactivate user (admin only)

NOTICE:
  Some routes need authentication only.
  Some routes need specific ROLE (RBAC).

  Depends(get_current_user) → any authenticated user
  Depends(require_role(UserRole.ADMIN)) → admin only
"""
# Add this import at the top of users.py
from app.db.redis import get_redis
from app.services.cache_service import CacheService
import redis.asyncio as aioredis
import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.api.deps import get_current_user, require_role
from app.models.user import User, UserRole
from app.schemas.user import UserResponse, UserUpdate, UserListResponse
from app.services.user_service import UserService
from app.core.exceptions import AppException

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    """
    Get my own profile.

    HOW AUTH WORKS HERE:
    1. Client sends: Authorization: Bearer <token>
    2. Depends(get_current_user) runs BEFORE this function
    3. It decodes token, finds user, checks active
    4. If valid → current_user is available
    5. If invalid → 401 returned automatically

    You write ZERO auth code in this function.
    FastAPI dependency injection handles it.
    """
    return current_user


@router.get("", response_model=UserListResponse)
async def list_users(
    page: int = 1,
    limit: int = 20,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """
    List all users (ADMIN ONLY).

    RBAC IN ACTION:
    - require_role(UserRole.ADMIN) checks:
      1. User is authenticated
      2. User role is ADMIN
    - If user is VIEWER or EDITOR → 403 Forbidden

    PAGINATION:
    - page=1&limit=20 → first 20 users
    - page=2&limit=20 → next 20 users

    RESPONSE:
    {
        "users": [...],
        "total": 150,
        "page": 1,
        "limit": 20
    }
    """
    try:
        service = UserService(db)
        users, total = await service.get_users(page=page, limit=limit)
        return UserListResponse(
            users=users,
            total=total,
            page=page,
            limit=limit,
        )
    except AppException as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)




@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
):
    """
    Get user by ID — WITH CACHING.

    FLOW:
    1. Check Redis cache for user data
    2. If found → return immediately (fast!)
    3. If not found → query database
    4. Store result in Redis for next time
    5. Return user data

    This reduces database load significantly.
    If 1000 users view same profile in 5 minutes,
    only 1 database query happens (first request).
    Other 999 served from Redis cache.
    """
    cache = CacheService(redis)
    cache_key = f"user:{user_id}"

    # Step 1: Check cache
    cached_user = await cache.get(cache_key)
    if cached_user:
        return cached_user  # Cache HIT - no database query!

    # Step 2: Cache miss - query database
    try:
        service = UserService(db)
        user = await service.get_user(user_id)
    except AppException as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)

    # Step 3: Store in cache (5 minutes)
    user_data = UserResponse.model_validate(user).model_dump()
    await cache.set(cache_key, user_data, ttl_seconds=300)

    return user

@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
):
    """
    Update user profile.

    BUSINESS RULES (enforced in service layer):
    - Users can update their OWN profile
    - Admin can update ANYONE
    - Regular user CANNOT update other users

    CACHE INVALIDATION:
    After updating, invalidate the cache so next GET returns fresh data.

    WHY PATCH (not PUT)?
    PATCH = partial update (send only changed fields)
    PUT = full replacement (send ALL fields)

    For profile updates, PATCH is better.
    User might only want to change name, not email.
    """
    try:
        service = UserService(db)
        user = await service.update_user(
            user_id=user_id,
            data=data,
            current_user=current_user,
        )
        
        # Invalidate cache after update
        cache = CacheService(redis)
        cache_key = f"user:{user_id}"
        await cache.delete(cache_key)
        logger.info(f"Cache invalidated for user {user_id} after update")
        
        return user
    except AppException as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.delete("/{user_id}", response_model=UserResponse)
async def deactivate_user(
    user_id: int,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
):
    """
    Deactivate user (ADMIN ONLY).

    WHY DEACTIVATE instead of DELETE?
    - Hard delete = data gone forever
    - Soft delete = set is_active=False
    - Data preserved for:
      - Audit trail
      - Legal requirements
      - Recovery if mistake
      - Analytics

    CACHE INVALIDATION:
    After deactivating, invalidate cache so next GET returns updated state.

    INDUSTRY PRACTICE:
    Most companies use soft delete for user data.
    """
    try:
        service = UserService(db)
        user = await service.deactivate_user(
            user_id=user_id,
            current_user=current_user,
        )
        
        # Invalidate cache after deactivation
        cache = CacheService(redis)
        cache_key = f"user:{user_id}"
        await cache.delete(cache_key)
        logger.info(f"Cache invalidated for user {user_id} after deactivation")
        
        return user
    except AppException as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)