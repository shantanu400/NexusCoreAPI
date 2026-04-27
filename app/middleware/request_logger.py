"""
Request Logging Middleware
===========================

Logs every HTTP request and response.

LOGS INCLUDE:
- HTTP method (GET, POST, etc.)
- Path (/users, /auth/login)
- Status code (200, 404, 500)
- Response time (how long it took)
- Client IP

WHY?
- Monitor API usage
- Detect slow endpoints
- Debug production issues
- Security auditing

ANALOGY:
Like a CCTV camera at a building entrance.
Records who came, when, and how long they stayed.
"""

import logging
import time
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("api.access")


class RequestLoggerMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):
        # Record start time
        start_time = time.time()

        # Process request
        response = await call_next(request)

        # Calculate duration
        duration = round(time.time() - start_time, 4)

        # Log the request
        logger.info(
            f"{request.method} {request.url.path} "
            f"→ {response.status_code} "
            f"({duration}s) "
            f"[IP: {request.client.host}]"
        )

        # Add response time header (useful for debugging)
        response.headers["X-Response-Time"] = str(duration)

        return response