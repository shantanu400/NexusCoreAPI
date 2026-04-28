"""
Cache Service
==============
Service: NexusCoreAPI - Redis Caching & Performance Module

HOW CACHING WORKS IN OUR APP:

WITHOUT cache:
  Request → App → Database → App → Response
  Every request hits database. Slow at scale.

WITH cache:
  Request → App → Redis (found?) → Response          (FAST - cache hit)
  Request → App → Redis (not found?) → DB → Redis → Response  (cache miss)

CACHE INVALIDATION:
  When data changes → delete cache → next request rebuilds it
  
  This is the hardest part of caching.
  
  Famous quote:
  "There are only two hard things in computer science:
   cache invalidation and naming things."
"""

import json
import logging
from typing import Optional, Any

import redis.asyncio as aioredis

logger = logging.getLogger(__name__)


class CacheService:

    def __init__(self, redis_client: aioredis.Redis):
        self.redis = redis_client

    async def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.
        
        Returns None if not found (cache miss).
        """
        value = await self.redis.get(key)
        if value:
            logger.debug(f"Cache HIT: {key}")
            return json.loads(value)
        logger.debug(f"Cache MISS: {key}")
        return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl_seconds: int = 300,
    ):
        """
        Store value in cache with expiry.
        
        TTL (Time To Live):
          After ttl_seconds, key automatically deleted.
          This prevents serving stale data forever.
          
        Example:
          ttl_seconds=300 → cached for 5 minutes
          After 5 min → next request fetches fresh data from DB
        """
        await self.redis.setex(
            key,
            ttl_seconds,
            json.dumps(value, default=str),
        )
        logger.debug(f"Cache SET: {key} (TTL: {ttl_seconds}s)")

    async def delete(self, key: str):
        """
        Delete a cache key.
        
        WHEN TO DELETE:
        - User updates their profile → delete user cache
        - Admin changes settings → delete settings cache
        - Data becomes stale → delete it
        """
        await self.redis.delete(key)
        logger.debug(f"Cache DELETE: {key}")

    async def delete_pattern(self, pattern: str):
        """
        Delete all keys matching pattern.
        
        Example:
          delete_pattern("user:*") → deletes all user caches
        """
        deleted = 0
        async for key in self.redis.scan_iter(match=pattern):
            await self.redis.delete(key)
            deleted += 1
        logger.debug(f"Cache DELETE pattern: {pattern} ({deleted} keys)")