import pytest
from httpx import AsyncClient


async def _create_project(client: AsyncClient, headers: dict, name: str = "Test Project") -> int:
    resp = await client.post("/projects", json={"name": name}, headers=headers)
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_create_task(client: AsyncClient, auth_headers: dict) -> None:
    pid = await _create_project(client, auth_headers)
    resp = await client.post(
        f"/projects/{pid}/tasks",
        json={"title": "My Task", "status": "todo", "priority": "high"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "My Task"
    assert data["priority"] == "high"


@pytest.mark.asyncio
async def test_list_tasks(client: AsyncClient, auth_headers: dict) -> None:
    pid = await _create_project(client, auth_headers, "List Tasks Project")
    await client.post(f"/projects/{pid}/tasks", json={"title": "T1"}, headers=auth_headers)
    await client.post(f"/projects/{pid}/tasks", json={"title": "T2"}, headers=auth_headers)
    resp = await client.get(f"/projects/{pid}/tasks", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_count"] >= 2
    assert "items" in data
    assert "total_pages" in data


@pytest.mark.asyncio
async def test_list_tasks_filter_status(client: AsyncClient, auth_headers: dict) -> None:
    pid = await _create_project(client, auth_headers, "Filter Project")
    await client.post(f"/projects/{pid}/tasks", json={"title": "Todo Task", "status": "todo"}, headers=auth_headers)
    await client.post(f"/projects/{pid}/tasks", json={"title": "Done Task", "status": "done"}, headers=auth_headers)

    resp = await client.get(f"/projects/{pid}/tasks?status=done", headers=auth_headers)
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert all(t["status"] == "done" for t in items)


@pytest.mark.asyncio
async def test_list_tasks_filter_priority(client: AsyncClient, auth_headers: dict) -> None:
    pid = await _create_project(client, auth_headers, "Priority Filter")
    await client.post(f"/projects/{pid}/tasks", json={"title": "High", "priority": "high"}, headers=auth_headers)
    await client.post(f"/projects/{pid}/tasks", json={"title": "Low", "priority": "low"}, headers=auth_headers)

    resp = await client.get(f"/projects/{pid}/tasks?priority=high", headers=auth_headers)
    items = resp.json()["items"]
    assert all(t["priority"] == "high" for t in items)


@pytest.mark.asyncio
async def test_list_tasks_pagination(client: AsyncClient, auth_headers: dict) -> None:
    pid = await _create_project(client, auth_headers, "Paging Project")
    for i in range(5):
        await client.post(f"/projects/{pid}/tasks", json={"title": f"Task {i}"}, headers=auth_headers)

    resp = await client.get(f"/projects/{pid}/tasks?page=1&page_size=2", headers=auth_headers)
    data = resp.json()
    assert len(data["items"]) == 2
    assert data["total_pages"] >= 3


@pytest.mark.asyncio
async def test_update_task(client: AsyncClient, auth_headers: dict) -> None:
    pid = await _create_project(client, auth_headers)
    create = await client.post(f"/projects/{pid}/tasks", json={"title": "Old"}, headers=auth_headers)
    tid = create.json()["id"]

    resp = await client.patch(
        f"/projects/{pid}/tasks/{tid}", json={"title": "New", "status": "done"}, headers=auth_headers
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "New"
    assert resp.json()["status"] == "done"


@pytest.mark.asyncio
async def test_delete_task(client: AsyncClient, auth_headers: dict) -> None:
    pid = await _create_project(client, auth_headers)
    create = await client.post(f"/projects/{pid}/tasks", json={"title": "Delete Me"}, headers=auth_headers)
    tid = create.json()["id"]

    resp = await client.delete(f"/projects/{pid}/tasks/{tid}", headers=auth_headers)
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_task_not_found(client: AsyncClient, auth_headers: dict) -> None:
    pid = await _create_project(client, auth_headers)
    resp = await client.get(f"/projects/{pid}/tasks/999999", headers=auth_headers)
    assert resp.status_code == 404
