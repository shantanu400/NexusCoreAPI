"""
Redis Connection Manager
========================

WHAT IS REDIS?
An in-memory key-value store. Extremely fast.

ANALOGY:
Database (PostgreSQL) = filing cabinet (organized, permanent, slower)
Redis = sticky notes on your desk (fast, temporary, limited space)

You keep frequently needed info on sticky notes.
Full records stay in filing cabinet.

USES IN OUR APP:
1. Cache user profiles → avoid DB query every time
2. Rate limiting → count login attempts per IP
3. Celery broker → manage background task queue
4. Temporary data → OTP codes, session tokens
"""

import redis.asyncio as redis
import logging

from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class RedisClient:
    """Manages Redis connection lifecycle."""

    _client: redis.Redis = None

    @classmethod
    async def connect(cls):
        """
        Called once when app starts.
        Creates connection pool to Redis.
        
        GRACEFUL DEGRADATION:
        If Redis is down, app continues without caching.
        """
        try:
            cls._client = redis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True,
            )
            # Test connection
            await cls._client.ping()
            logger.info("✅ Redis connected")
        except Exception as e:
            logger.warning(f"⚠️ Redis connection failed: {str(e)}")
            logger.warning("App will continue without Redis caching")
            cls._client = None

    @classmethod
    async def disconnect(cls):
        """Called when app shuts down."""
        if cls._client:
            await cls._client.close()
            logger.info("Redis disconnected")

    @classmethod
    def get_client(cls) -> redis.Redis:
        """Get Redis client instance."""
        if cls._client is None:
            raise RuntimeError("Redis not connected. Call connect() first.")
        return cls._client


async def get_redis() -> redis.Redis:
    """
    FastAPI dependency for Redis.

    USAGE:
        @router.get("/cached-data")
        async def get_data(redis=Depends(get_redis)):
            cached = await redis.get("my_key")
    """
    return RedisClient.get_client()