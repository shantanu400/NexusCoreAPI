"""
Test Configuration
===================

conftest.py is special in pytest.
Fixtures defined here are available to ALL test files automatically.

WHAT ARE FIXTURES?
Reusable setup/teardown code for tests.

Example:
- Create test database
- Create test user
- Get auth token
- Clean up after tests

INDUSTRY PRACTICE:
- Use separate test database (never test on production!)
- Each test should be independent
- Tests should be fast
- Tests should be reliable (no random failures)
"""

import pytest
import asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)

from app.main import app
from app.db.base import Base
from app.db.session import get_db
from app.core.security import hash_password, create_access_token
from app.models.user import User, UserRole


# ─────────────────────────────────────────
# Test Database
# ─────────────────────────────────────────
# Use SQLite for tests (fast, no setup needed)
# In production tests, you might use a test PostgreSQL

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)

TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ─────────────────────────────────────────
# Override database dependency
# ─────────────────────────────────────────

async def override_get_db():
    """
    Provides test database session.
    
    This REPLACES the real get_db in tests.
    So tests use test database, not production database.
    """
    async with TestSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

# Replace real DB with test DB
app.dependency_overrides[get_db] = override_get_db


# ─────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────

@pytest.fixture(autouse=True)
async def setup_database():
    """
    Create tables before each test, drop after.
    
    autouse=True means this runs for EVERY test automatically.
    Each test gets a fresh database.
    """
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield  # test runs here
    
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture(scope="function")
async def client():
    """
    Async HTTP client for testing API endpoints.
    
    Instead of making real HTTP requests,
    this sends requests directly to the FastAPI app.
    Fast and no network needed.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as ac:
        yield ac


@pytest.fixture
async def test_user():
    """
    Create a test user in database.
    
    Returns the user object.
    Useful when you need an existing user for tests.
    """
    async with TestSessionLocal() as session:
        user = User(
            email="testuser@example.com",
            username="testuser",
            hashed_password=hash_password("testpassword123"),
            full_name="Test User",
            role=UserRole.USER,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


@pytest.fixture
async def admin_user():
    """Create an admin test user."""
    async with TestSessionLocal() as session:
        user = User(
            email="admin@example.com",
            username="admin",
            hashed_password=hash_password("adminpassword123"),
            full_name="Admin User",
            role=UserRole.ADMIN,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


@pytest.fixture
async def auth_headers(test_user):
    """
    Get authentication headers for test user.
    
    Returns dict like:
    {"Authorization": "Bearer eyJ..."}
    
    Use in tests:
    response = await client.get("/api/v1/users/me", headers=auth_headers)
    """
    token = create_access_token(
        user_id=test_user.id,
        role=test_user.role.value,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def admin_headers(admin_user):
    """Get admin authentication headers."""
    token = create_access_token(
        user_id=admin_user.id,
        role=admin_user.role.value,
    )
    return {"Authorization": f"Bearer {token}"}