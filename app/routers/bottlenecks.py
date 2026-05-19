from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models.schemas import Bottleneck, BottleneckCreate, BottleneckUpdate
from app.services.bottlenecks_store import (
    create_bottleneck as create_bottleneck_item,
    delete_bottleneck as delete_bottleneck_item,
    get_bottleneck as get_bottleneck_item,
    list_bottlenecks as list_bottleneck_items,
    update_bottleneck as update_bottleneck_item,
)

router = APIRouter(prefix="/api/bottlenecks", tags=["bottlenecks"])


@router.get("/", response_model=list[Bottleneck])
async def list_bottlenecks(active_only: bool = False, session: AsyncSession = Depends(get_session)) -> list[Bottleneck]:
    return await list_bottleneck_items(session, active_only=active_only)


@router.get("/{bottleneck_id}", response_model=Bottleneck)
async def get_bottleneck(bottleneck_id: str, session: AsyncSession = Depends(get_session)) -> Bottleneck:
    bottleneck = await get_bottleneck_item(session, bottleneck_id=bottleneck_id)
    if not bottleneck:
        raise HTTPException(status_code=404, detail="Bottleneck not found")
    return bottleneck


@router.post("/", response_model=Bottleneck, status_code=201)
async def create_bottleneck(payload: BottleneckCreate, session: AsyncSession = Depends(get_session)) -> Bottleneck:
    return await create_bottleneck_item(session, payload=payload)


@router.patch("/{bottleneck_id}", response_model=Bottleneck)
async def update_bottleneck(bottleneck_id: str, payload: BottleneckUpdate, session: AsyncSession = Depends(get_session)) -> Bottleneck:
    updated = await update_bottleneck_item(session, bottleneck_id=bottleneck_id, payload=payload)
    if not updated:
        raise HTTPException(status_code=404, detail="Bottleneck not found")
    return updated


@router.delete("/{bottleneck_id}", status_code=204)
async def delete_bottleneck(bottleneck_id: str, session: AsyncSession = Depends(get_session)) -> None:
    deleted = await delete_bottleneck_item(session, bottleneck_id=bottleneck_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Bottleneck not found")
