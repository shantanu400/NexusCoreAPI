"""
Database Session Management
============================
Module: NexusCoreAPI - PostgreSQL Database Connection & Session Management

WHAT THIS DOES:
- Creates async database engine (connection to PostgreSQL)
- Configures connection pool
- Provides get_db() dependency for FastAPI routes

CONNECTION POOLING EXPLAINED:
Opening a new DB connection for every request is expensive.
Like buying a new car every time you need to drive.

Connection pool = fleet of reusable cars.
Request borrows a connection, uses it, returns it.

SETTINGS:
- pool_size=20        → 20 persistent connections (the fleet)
- max_overflow=10     → 10 extra connections during peak (rental cars)
- pool_recycle=300    → replace connections every 5 min (prevent stale)
- pool_pre_ping=True  → check if connection works before using
"""

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)
from app.core.config import get_settings

settings = get_settings()

# Create async engine (connection to PostgreSQL)
engine = create_async_engine(
    settings.database_url,
    pool_size=20,
    max_overflow=10,
    pool_recycle=300,
    pool_pre_ping=True,
    echo=settings.debug,  # prints SQL queries in debug mode
)

# Session factory
# Each request gets its own session
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncSession:
    """
    FastAPI dependency that provides database session.

    USAGE IN ROUTES:
        @router.get("/users")
        async def get_users(db: AsyncSession = Depends(get_db)):
            ...

    The session is:
    - Created when request starts
    - Available throughout the request
    - Closed automatically when request ends

    This is the "borrow car from fleet, return when done" pattern.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()