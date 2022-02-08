import math
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.models import Project, Task, TaskPriority, TaskStatus, User
from app.db.session import get_db
from app.schemas.task import PaginatedTasks, TaskCreate, TaskOut, TaskUpdate
from app.services.cache import cache_bust, cache_get, cache_set

router = APIRouter(prefix="/projects/{project_id}/tasks", tags=["tasks"])

CACHE_KEY_PREFIX = "tasks:project:"


def _cache_key(project_id: int, **kwargs: object) -> str:
    parts = "&".join(f"{k}={v}" for k, v in sorted(kwargs.items()) if v is not None)
    return f"{CACHE_KEY_PREFIX}{project_id}:{parts}"


async def _get_owned_project(project_id: int, user_id: int, db: AsyncSession) -> Project:
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    if project.owner_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your project")
    return project


@router.get("", response_model=PaginatedTasks)
async def list_tasks(
    project_id: int,
    status_filter: TaskStatus | None = Query(None, alias="status"),
    priority: TaskPriority | None = None,
    assigned_to: int | None = None,
    due_before: datetime | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaginatedTasks:
    await _get_owned_project(project_id, current_user.id, db)

    ck = _cache_key(
        project_id,
        status=status_filter,
        priority=priority,
        assigned_to=assigned_to,
        due_before=due_before,
        page=page,
        page_size=page_size,
    )
    cached = await cache_get(ck)
    if cached:
        return PaginatedTasks(**cached)

    query = select(Task).where(Task.project_id == project_id)
    if status_filter:
        query = query.where(Task.status == status_filter)
    if priority:
        query = query.where(Task.priority == priority)
    if assigned_to is not None:
        query = query.where(Task.assigned_to == assigned_to)
    if due_before:
        query = query.where(Task.due_date <= due_before)

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total_count = count_result.scalar_one()

    offset = (page - 1) * page_size
    result = await db.execute(query.offset(offset).limit(page_size))
    tasks = list(result.scalars().all())

    total_pages = max(1, math.ceil(total_count / page_size))
    paginated = PaginatedTasks(
        items=[TaskOut.model_validate(t) for t in tasks],
        total_count=total_count,
        total_pages=total_pages,
        page=page,
        page_size=page_size,
    )
    await cache_set(ck, paginated.model_dump(mode="json"))
    return paginated


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
    project_id: int,
    payload: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Task:
    await _get_owned_project(project_id, current_user.id, db)

    task = Task(
        title=payload.title,
        description=payload.description,
        status=payload.status,
        priority=payload.priority,
        due_date=payload.due_date,
        project_id=project_id,
        assigned_to=payload.assigned_user_id,
        created_by=current_user.id,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    await cache_bust(f"{CACHE_KEY_PREFIX}{project_id}:*")
    return task


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(
    project_id: int,
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Task:
    await _get_owned_project(project_id, current_user.id, db)
    task = await _get_task(task_id, project_id, db)
    return task


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    project_id: int,
    task_id: int,
    payload: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Task:
    await _get_owned_project(project_id, current_user.id, db)
    task = await _get_task(task_id, project_id, db)

    update_data = payload.model_dump(exclude_unset=True)
    if "assigned_user_id" in update_data:
        task.assigned_to = update_data.pop("assigned_user_id")
    for field, value in update_data.items():
        setattr(task, field, value)

    await db.commit()
    await db.refresh(task)
    await cache_bust(f"{CACHE_KEY_PREFIX}{project_id}:*")
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    project_id: int,
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    await _get_owned_project(project_id, current_user.id, db)
    task = await _get_task(task_id, project_id, db)
    await db.delete(task)
    await db.commit()
    await cache_bust(f"{CACHE_KEY_PREFIX}{project_id}:*")


async def _get_task(task_id: int, project_id: int, db: AsyncSession) -> Task:
    result = await db.execute(
        select(Task).where(Task.id == task_id, Task.project_id == project_id)
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task
