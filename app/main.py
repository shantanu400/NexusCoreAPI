"""
Main Application Entry Point
==============================

THIS IS WHERE EVERYTHING CONNECTS.

STARTUP ORDER:
1. Create FastAPI app
2. Configure logging
3. Register exception handlers
4. Add middleware (rate limiting, request logging)
5. Include route modules
6. On startup: connect DB, Redis, Kafka
7. On shutdown: disconnect everything

ANALOGY:
This file is like the MAIN SWITCHBOARD of a building.
- Connects electricity (database)
- Connects water (Redis)
- Connects phone lines (Kafka)
- Sets up security cameras (middleware)
- Opens reception desk (routes)
"""

import logging
import traceback
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logging_config import setup_logging
from app.core.exceptions import AppException
from app.db.redis import RedisClient
from app.kafka_app.producer import KafkaEventProducer
from app.middleware.rate_limiter import RateLimitMiddleware
from app.middleware.request_logger import RequestLoggerMiddleware

# Import routes
from app.api.routes import auth, users, ai

settings = get_settings()
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────
# Lifespan: Startup and Shutdown
# ─────────────────────────────────────────
# This runs ONCE when app starts and ONCE when app stops.
# Perfect for connecting/disconnecting external services.

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan events.

    STARTUP:
    - Setup logging
    - Connect Redis
    - Connect Kafka

    SHUTDOWN:
    - Disconnect Redis
    - Disconnect Kafka

    WHY HERE?
    These connections should be created ONCE
    and shared across all requests.
    Not per-request (that would be wasteful).
    """
    # ── STARTUP ──────────────────────────
    setup_logging()
    # Service: NexusCoreAPI - AI-powered backend with LLM integration
    logger.info(f"🚀 Starting {settings.app_name}...")
    logger.info(f"📍 Environment: {settings.app_env}")

    # Connect Redis
    try:
        await RedisClient.connect()
    except Exception as e:
        logger.warning(f"Redis connection failed: {e}")
        logger.warning("App will run without caching/rate-limiting")

    # Connect Kafka
    try:
        await KafkaEventProducer.connect()
    except Exception as e:
        logger.warning(f"Kafka connection failed: {e}")
        logger.warning("App will run without event streaming")

    logger.info(f"✅ {settings.app_name} is ready!")

    yield  # App runs here

    # ── SHUTDOWN ─────────────────────────
    logger.info(f"🛑 Shutting down {settings.app_name}...")
    await RedisClient.disconnect()
    await KafkaEventProducer.disconnect()
    logger.info("Goodbye! 👋")


# ─────────────────────────────────────────
# Create FastAPI Application
# ─────────────────────────────────────────
# Service: NexusCoreAPI - Enterprise AI Backend
# Integrates: PostgreSQL, Redis, Kafka, Celery, LLM Providers

app = FastAPI(
    title=settings.app_name,  # NexusCoreAPI
    description="Enterprise-level AI Backend API with LLM Integration",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,     # Swagger UI
    redoc_url="/redoc" if settings.debug else None,    # ReDoc
)


# ─────────────────────────────────────────
# Exception Handlers
# ─────────────────────────────────────────
# Catches our custom exceptions and returns proper HTTP responses.

@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    """
    Global exception handler for all AppExceptions.

    WHY GLOBAL HANDLER?
    Instead of try/except in every route,
    one handler catches all custom exceptions.
    """
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "detail": exc.detail,
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Catch ALL unhandled exceptions and log them with full traceback.
    
    This makes debugging 100x easier - you'll see:
    - Full stack trace in terminal
    - File names and line numbers where error occurred
    - The actual error message
    """
    # Log FULL ERROR with complete traceback to terminal
    logger.error(
        f"🔴 ERROR in {request.method} {request.url.path}",
        exc_info=True
    )
    
    # In debug mode: return error details to help debugging
    if settings.debug:
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "detail": "Internal Server Error",
                "message": str(exc),
                "type": type(exc).__name__,
            },
        )
    
    # In production: don't expose internals
    return JSONResponse(
        status_code=500,
        content={
            "error": True,
            "detail": "Internal Server Error",
        },
    )


# ─────────────────────────────────────────
# Middleware (order matters — last added runs first)
# ─────────────────────────────────────────

# CORS (Cross-Origin Resource Sharing)
# Allows frontend on different domain to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production: list specific domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Logger
app.add_middleware(RequestLoggerMiddleware)

# Rate Limiter
app.add_middleware(
    RateLimitMiddleware,
    max_requests=100,       # 100 requests
    window_seconds=60,      # per minute
)


# ─────────────────────────────────────────
# Routes
# ─────────────────────────────────────────

app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(ai.router, prefix="/api/v1")


# ─────────────────────────────────────────
# Health Check
# ─────────────────────────────────────────

@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint.

    WHY?
    - Load balancers check this to know if app is alive
    - Monitoring systems use this
    - Docker/Kubernetes use this for container health

    If this returns 200 → app is running
    If this fails → something is very wrong
    """
    return {
        "status": "healthy",
        "app": settings.app_name,
        "environment": settings.app_env,
    }