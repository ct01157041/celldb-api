from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.database import get_db
from app.models import AnalysisTask, Embryo
from app.schemas import TaskCreate, TaskUpdate, TaskResponse
from app.cache import cache_get, cache_set, cache_delete_pattern

router = APIRouter(prefix="/tasks", tags=["tasks"])

CACHE_KEY = "task:{id}"
CACHE_LIST_KEY = "task:list"


@router.get("/", response_model=List[TaskResponse])
async def list_tasks(db: AsyncSession = Depends(get_db)):
    cached = await cache_get(CACHE_LIST_KEY)
    if cached:
        return cached

    result = await db.execute(select(AnalysisTask).order_by(AnalysisTask.id))
    tasks = result.scalars().all()
    data = [TaskResponse.model_validate(t).model_dump(mode="json") for t in tasks]

    await cache_set(CACHE_LIST_KEY, data)
    return data


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: int, db: AsyncSession = Depends(get_db)):
    key = CACHE_KEY.format(id=task_id)
    cached = await cache_get(key)
    if cached:
        return cached

    task = await db.get(AnalysisTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    data = TaskResponse.model_validate(task).model_dump(mode="json")
    await cache_set(key, data)
    return data


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(payload: TaskCreate, db: AsyncSession = Depends(get_db)):
    # Verify embryo exists
    embryo = await db.get(Embryo, payload.embryo_id)
    if not embryo:
        raise HTTPException(status_code=404, detail="Embryo not found")

    # Enforce business constraint: one embryo → one task
    existing = await db.execute(
        select(AnalysisTask).where(AnalysisTask.embryo_id == payload.embryo_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=409,
            detail="Analysis task already exists for this embryo"
        )

    task = AnalysisTask(embryo_id=payload.embryo_id)
    db.add(task)
    await db.commit()
    await db.refresh(task)

    await cache_delete_pattern("task:*")
    return task


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, payload: TaskUpdate, db: AsyncSession = Depends(get_db)):
    task = await db.get(AnalysisTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)

    await db.commit()
    await db.refresh(task)

    # Invalidate both specific and list caches
    await cache_delete_pattern("task:*")
    return task
