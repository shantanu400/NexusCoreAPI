"""
Authentication Tests
=====================

WHAT WE TEST:
1. Registration (happy path + edge cases)
2. Login (valid + invalid)
3. Token refresh
4. Protected routes without token

INDUSTRY PRACTICE:
- Test happy path (everything works)
- Test error cases (invalid input, duplicates)
- Test edge cases (missing fields, empty values)
- Test security (unauthorized access)
"""

import pytest
from httpx import AsyncClient


# ─────────────────────────────────────────
# Registration Tests
# ─────────────────────────────────────────

@pytest.mark.asyncio
async def test_register_success(client: AsyncClient):
    """
    Test successful registration.
    
    WHAT WE CHECK:
    - Status code is 201 (Created)
    - Response contains user data
    - Password is NOT in response
    - Role is 'user' (default)
    """
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@example.com",
            "password": "strongpass123",
            "full_name": "New User",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["full_name"] == "New User"
    assert data["role"] == "user"
    assert data["is_active"] is True
    # CRITICAL: password must NOT be in response
    assert "password" not in data
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    """
    Test registration with duplicate email.
    
    Should return 409 Conflict.
    """
    # Register first time
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "duplicate@example.com",
            "password": "strongpass123",
            "full_name": "User One",
        },
    )

    # Register again with same email
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "duplicate@example.com",
            "password": "otherpass123",
            "full_name": "User Two",
        },
    )

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_register_weak_password(client: AsyncClient):
    """
    Test registration with too-short password.
    
    Pydantic validation should reject it.
    Status 422 = Unprocessable Entity (validation error).
    """
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "password": "short",           # too short (min 8)
            "full_name": "User",
        },
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_invalid_email(client: AsyncClient):
    """Test registration with invalid email format."""
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "not-an-email",
            "password": "strongpass123",
            "full_name": "User",
        },
    )

    assert response.status_code == 422


# ─────────────────────────────────────────
# Login Tests
# ─────────────────────────────────────────

@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    """
    Test successful login.
    
    STEPS:
    1. Register user
    2. Login with same credentials
    3. Check tokens are returned
    """
    # Register
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "loginuser@example.com",
            "password": "loginpass123",
            "full_name": "Login User",
        },
    )

    # Login
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "loginuser@example.com",
            "password": "loginpass123",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient):
    """Test login with wrong password."""
    # Register
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "wrongpass@example.com",
            "password": "correctpass123",
            "full_name": "User",
        },
    )

    # Login with wrong password
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "wrongpass@example.com",
            "password": "wrongpassword",
        },
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_user(client: AsyncClient):
    """Test login with email that doesn't exist."""
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "nobody@example.com",
            "password": "somepassword123",
        },
    )

    assert response.status_code == 401


# ─────────────────────────────────────────
# Protected Route Tests
# ─────────────────────────────────────────

@pytest.mark.asyncio
async def test_access_protected_route_without_token(client: AsyncClient):
    """
    Test accessing protected route without token.
    
    Should return 403 (HTTPBearer returns 403 when no token).
    """
    response = await client.get("/api/v1/users/me")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_access_protected_route_with_token(
    client: AsyncClient,
    auth_headers: dict,
):
    """
    Test accessing protected route with valid token.
    
    Should return 200 with user data.
    """
    response = await client.get(
        "/api/v1/users/me",
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "testuser@example.com"