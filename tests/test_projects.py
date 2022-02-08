import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_project(client: AsyncClient, auth_headers: dict) -> None:
    resp = await client.post("/projects", json={"name": "My Project", "description": "Test"}, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "My Project"
    assert "id" in data


@pytest.mark.asyncio
async def test_list_projects(client: AsyncClient, auth_headers: dict) -> None:
    await client.post("/projects", json={"name": "Proj A"}, headers=auth_headers)
    await client.post("/projects", json={"name": "Proj B"}, headers=auth_headers)
    resp = await client.get("/projects", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 2


@pytest.mark.asyncio
async def test_get_project(client: AsyncClient, auth_headers: dict) -> None:
    create = await client.post("/projects", json={"name": "Get Me"}, headers=auth_headers)
    pid = create.json()["id"]
    resp = await client.get(f"/projects/{pid}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == pid


@pytest.mark.asyncio
async def test_get_project_not_found(client: AsyncClient, auth_headers: dict) -> None:
    resp = await client.get("/projects/999999", headers=auth_headers)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_project(client: AsyncClient, auth_headers: dict) -> None:
    create = await client.post("/projects", json={"name": "Old Name"}, headers=auth_headers)
    pid = create.json()["id"]
    resp = await client.patch(f"/projects/{pid}", json={"name": "New Name"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "New Name"


@pytest.mark.asyncio
async def test_delete_project(client: AsyncClient, auth_headers: dict) -> None:
    create = await client.post("/projects", json={"name": "Delete Me"}, headers=auth_headers)
    pid = create.json()["id"]
    resp = await client.delete(f"/projects/{pid}", headers=auth_headers)
    assert resp.status_code == 204
    get_resp = await client.get(f"/projects/{pid}", headers=auth_headers)
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_project_isolation(client: AsyncClient) -> None:
    """User A cannot access User B's projects."""
    await client.post("/auth/register", json={"email": "a@a.com", "password": "pass", "full_name": "A"})
    token_a = (await client.post("/auth/login", json={"email": "a@a.com", "password": "pass"})).json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    await client.post("/auth/register", json={"email": "b@b.com", "password": "pass", "full_name": "B"})
    token_b = (await client.post("/auth/login", json={"email": "b@b.com", "password": "pass"})).json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    create = await client.post("/projects", json={"name": "A's project"}, headers=headers_a)
    pid = create.json()["id"]

    resp = await client.get(f"/projects/{pid}", headers=headers_b)
    assert resp.status_code == 403
