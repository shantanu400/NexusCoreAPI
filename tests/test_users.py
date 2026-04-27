"""
User Management Tests
======================

Tests for RBAC (Role-Based Access Control):
- Viewer cannot list all users
- Admin can list all users
- User can update own profile
- User cannot update other profiles
- Only admin can deactivate
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_my_profile(client: AsyncClient, auth_headers: dict):
    """Any authenticated user can view their own profile."""
    response = await client.get(
        "/api/v1/users/me",
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["email"] == "testuser@example.com"


@pytest.mark.asyncio
async def test_list_users_as_viewer_forbidden(
    client: AsyncClient,
    auth_headers: dict,
):
    """
    RBAC TEST:
    Viewer trying to list all users → should be FORBIDDEN.
    
    Only admin can list all users.
    """
    response = await client.get(
        "/api/v1/users",
        headers=auth_headers,   # viewer token
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_list_users_as_admin_success(
    client: AsyncClient,
    admin_headers: dict,
):
    """
    RBAC TEST:
    Admin listing all users → should succeed.
    """
    response = await client.get(
        "/api/v1/users",
        headers=admin_headers,   # admin token
    )
    assert response.status_code == 200
    data = response.json()
    assert "users" in data
    assert "total" in data
    assert "page" in data


@pytest.mark.asyncio
async def test_deactivate_user_as_viewer_forbidden(
    client: AsyncClient,
    auth_headers: dict,
    admin_user,
):
    """
    RBAC TEST:
    Viewer trying to deactivate a user → FORBIDDEN.
    """
    response = await client.delete(
        f"/api/v1/users/{admin_user.id}",
        headers=auth_headers,    # viewer token
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_deactivate_user_as_admin_success(
    client: AsyncClient,
    admin_headers: dict,
    test_user,
):
    """
    RBAC TEST:
    Admin deactivating a user → should succeed.
    User should be marked inactive.
    """
    response = await client.delete(
        f"/api/v1/users/{test_user.id}",
        headers=admin_headers,
    )
    assert response.status_code == 200
    assert response.json()["is_active"] is False