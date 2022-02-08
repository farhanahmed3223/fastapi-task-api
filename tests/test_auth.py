import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient) -> None:
    resp = await client.post("/auth/register", json={
        "email": "newuser@example.com",
        "password": "securepass",
        "full_name": "New User",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "newuser@example.com"
    assert "id" in data
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient) -> None:
    payload = {"email": "dup@example.com", "password": "pass", "full_name": "Dup"}
    await client.post("/auth/register", json=payload)
    resp = await client.post("/auth/register", json=payload)
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient) -> None:
    await client.post("/auth/register", json={
        "email": "login@example.com",
        "password": "mypassword",
        "full_name": "Login User",
    })
    resp = await client.post("/auth/login", json={
        "email": "login@example.com",
        "password": "mypassword",
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient) -> None:
    await client.post("/auth/register", json={
        "email": "wrongpass@example.com",
        "password": "correct",
        "full_name": "User",
    })
    resp = await client.post("/auth/login", json={
        "email": "wrongpass@example.com",
        "password": "wrong",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_protected_route_without_token(client: AsyncClient) -> None:
    resp = await client.get("/projects")
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_protected_route_invalid_token(client: AsyncClient) -> None:
    resp = await client.get("/projects", headers={"Authorization": "Bearer invalidtoken"})
    assert resp.status_code == 401
