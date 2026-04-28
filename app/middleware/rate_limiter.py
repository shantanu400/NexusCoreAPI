"""
Rate Limiting Middleware
========================
Module: NexusCoreAPI - Rate Limiting & Security Protection

WHAT:
  Limits how many requests a client can make in a time window.

WHY:
  - Prevent brute force attacks (login)
  - Prevent API abuse
  - Protect server resources
  - Fair usage for all users

HOW:
  Uses Redis to count requests per IP address.
  
  For each request:
  1. Get client IP
  2. Check Redis counter for that IP
  3. If counter >= limit → reject (429 Too Many Requests)
  4. If counter < limit → increment counter, allow request

INDUSTRY TOOLS:
  - Redis-based (what we're doing)
  - API Gateway rate limiting (Nginx, Kong, AWS API Gateway)
  - In production, often done at BOTH levels

ANALOGY:
  Imagine a library borrowing system.
  You can borrow max 5 books per week.
  Librarian (Redis) tracks your count.
  If you try to borrow 6th → "Come back next week."
"""

import logging
import time
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware

from app.db.redis import RedisClient

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware.

    CONFIGURATION:
    - max_requests: how many requests allowed
    - window_seconds: in how many seconds

    Example: max_requests=100, window_seconds=60
    Means: 100 requests per minute per IP
    """

    def __init__(
        self,
        app,
        max_requests: int = 100,
        window_seconds: int = 60,
    ):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds

    async def dispatch(self, request: Request, call_next):
        """
        Called for EVERY request.

        FLOW:
        1. Get client IP
        2. Build Redis key like "rate_limit:192.168.1.1"
        3. Get current count from Redis
        4. If over limit → return 429
        5. If under limit → increment, let request through
        """
        # Get client IP
        client_ip = request.client.host
        
        # Build Redis key
        redis_key = f"rate_limit:{client_ip}"

        try:
            redis_client = RedisClient.get_client()

            # Get current request count
            current_count = await redis_client.get(redis_key)

            if current_count is not None and int(current_count) >= self.max_requests:
                # OVER LIMIT
                logger.warning(
                    f"Rate limit exceeded: IP={client_ip}, "
                    f"count={current_count}"
                )
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Please try again later.",
                )

            # INCREMENT counter
            pipe = redis_client.pipeline()
            pipe.incr(redis_key)
            pipe.expire(redis_key, self.window_seconds)
            await pipe.execute()

        except HTTPException:
            raise  # re-raise rate limit error
        except Exception as e:
            # If Redis is down, DON'T block all requests
            # Log error and allow request through
            # This is GRACEFUL DEGRADATION
            logger.error(f"Rate limiter error: {str(e)}")

        # Let request through
        response = await call_next(request)
        return response