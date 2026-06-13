from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from datetime import datetime, timedelta
from typing import Optional
from app.database import get_db
from app.models import SensorReading, Plot, Farm, Alert
from app.schemas import SensorReadingIn, SensorReadingOut, AlertOut, FarmOut, PlotOut
from app.utils.auth import get_current_user
from app.services.alert_service import check_sensor_alerts

router = APIRouter(prefix="/api/iot", tags=["iot"])


@router.get("/farms", response_model=list[FarmOut])
async def list_farms(db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    result = await db.execute(select(Farm))
    return result.scalars().all()


@router.get("/plots", response_model=list[PlotOut])
async def list_plots(
    farm_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    q = select(Plot)
    if farm_id:
        q = q.where(Plot.farm_id == farm_id)
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/readings", response_model=list[SensorReadingOut])
async def get_readings(
    plot_id: str,
    hours: int = Query(default=24, ge=1, le=168),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    since = datetime.utcnow() - timedelta(hours=hours)
    result = await db.execute(
        select(SensorReading)
        .where(SensorReading.plot_id == plot_id, SensorReading.timestamp >= since)
        .order_by(SensorReading.timestamp)
        .limit(500)
    )
    return result.scalars().all()


@router.get("/readings/latest")
async def get_latest_readings(db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    subq = (
        select(SensorReading.plot_id, func.max(SensorReading.timestamp).label("max_ts"))
        .group_by(SensorReading.plot_id)
        .subquery()
    )
    result = await db.execute(
        select(SensorReading)
        .join(subq, (SensorReading.plot_id == subq.c.plot_id) & (SensorReading.timestamp == subq.c.max_ts))
    )
    rows = result.scalars().all()
    return [SensorReadingOut.model_validate(r) for r in rows]


@router.post("/readings", response_model=SensorReadingOut, status_code=201)
async def ingest_reading(
    body: SensorReadingIn,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    reading = SensorReading(**body.model_dump())
    db.add(reading)

    alerts = check_sensor_alerts(body.model_dump(), body.plot_id)
    for a in alerts:
        db.add(a)

    await db.flush()
    await db.refresh(reading)
    return reading


@router.get("/alerts", response_model=list[AlertOut])
async def get_alerts(
    resolved: Optional[bool] = False,
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    q = select(Alert).where(Alert.is_resolved == resolved).order_by(desc(Alert.created_at)).limit(limit)
    result = await db.execute(q)
    return result.scalars().all()


@router.patch("/alerts/{alert_id}/resolve")
async def resolve_alert(
    alert_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(404, "Alert not found")
    alert.is_resolved = True
    alert.resolved_at = datetime.utcnow()
    return {"message": "已解除"}