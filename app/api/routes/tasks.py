from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional

from app.db.session import get_db
from app.db.models import Task, TaskStatus, TaskPriority
from app.schemas.task import TaskCreate, TaskUpdate, TaskResponse
from app.api.deps import get_current_user_id
from app.services.cache import cache_get, cache_set, cache_delete

router = APIRouter(prefix="/projects/{project_id}/tasks", tags=["tasks"])

def _cache_key(project_id: int) -> str:
    return f"tasks:project:{project_id}"

@router.get("", response_model=List[TaskResponse])
async def list_tasks(
    project_id: int,
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    assigned_to: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    q = select(Task).where(Task.project_id == project_id)
    if status:
        q = q.where(Task.status == status)
    if priority:
        q = q.where(Task.priority == priority)
    if assigned_to:
        q = q.where(Task.assigned_to == assigned_to)
    result = await db.execute(q.order_by(Task.created_at.desc()))
    return result.scalars().all()

@router.post("", response_model=TaskResponse, status_code=201)
async def create_task(
    project_id: int,
    body: TaskCreate,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    task = Task(**body.model_dump(), project_id=project_id, created_by=user_id)
    db.add(task)
    await db.commit()
    await db.refresh(task)
    await cache_delete(_cache_key(project_id))
    return task

@router.post("/{task_id}/assign", response_model=TaskResponse)
async def assign_task(
    project_id: int,
    task_id: int,
    assignee_id: int,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    result = await db.execute(select(Task).where(Task.id == task_id, Task.project_id == project_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task.assigned_to = assignee_id
    await db.commit()
    await db.refresh(task)
    return task

@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    project_id: int, task_id: int, body: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    result = await db.execute(select(Task).where(Task.id == task_id, Task.project_id == project_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(task, k, v)
    await db.commit()
    await db.refresh(task)
    await cache_delete(_cache_key(project_id))
    return task

@router.delete("/{task_id}", status_code=204)
async def delete_task(
    project_id: int, task_id: int,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    result = await db.execute(select(Task).where(Task.id == task_id, Task.project_id == project_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404)
    await db.delete(task)
    await db.commit()
    await cache_delete(_cache_key(project_id))
