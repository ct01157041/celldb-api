from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.database import get_db
from app.models import Embryo
from app.schemas import EmbryoCreate, EmbryoResponse
from app.cache import cache_get, cache_set, cache_delete_pattern

router = APIRouter(prefix="/embryos", tags=["embryos"])

CACHE_KEY = "embryo:{id}"
CACHE_LIST_KEY = "embryo:list"


@router.get("/", response_model=List[EmbryoResponse])
async def list_embryos(db: AsyncSession = Depends(get_db)):
    # Try cache first
    cached = await cache_get(CACHE_LIST_KEY)
    if cached:
        return cached

    result = await db.execute(select(Embryo).order_by(Embryo.id))
    embryos = result.scalars().all()
    data = [EmbryoResponse.model_validate(e).model_dump(mode="json") for e in embryos]

    await cache_set(CACHE_LIST_KEY, data)
    return data


@router.get("/{embryo_id}", response_model=EmbryoResponse)
async def get_embryo(embryo_id: int, db: AsyncSession = Depends(get_db)):
    key = CACHE_KEY.format(id=embryo_id)
    cached = await cache_get(key)
    if cached:
        return cached

    embryo = await db.get(Embryo, embryo_id)
    if not embryo:
        raise HTTPException(status_code=404, detail="Embryo not found")

    data = EmbryoResponse.model_validate(embryo).model_dump(mode="json")
    await cache_set(key, data)
    return data


@router.post("/", response_model=EmbryoResponse, status_code=status.HTTP_201_CREATED)
async def create_embryo(payload: EmbryoCreate, db: AsyncSession = Depends(get_db)):
    embryo = Embryo(**payload.model_dump())
    db.add(embryo)
    await db.commit()
    await db.refresh(embryo)

    # Invalidate list cache on write
    await cache_delete_pattern("embryo:*")
    return embryo


@router.delete("/{embryo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_embryo(embryo_id: int, db: AsyncSession = Depends(get_db)):
    embryo = await db.get(Embryo, embryo_id)
    if not embryo:
        raise HTTPException(status_code=404, detail="Embryo not found")

    await db.delete(embryo)
    await db.commit()
    await cache_delete_pattern("embryo:*")
