from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.models import Farm, Alert, Vehicle, WarehouseItem, ProcurementPlan, SensorReading
from app.schemas import DashboardKPI
from app.utils.auth import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/kpis", response_model=DashboardKPI)
async def get_kpis(db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    farms = await db.execute(select(func.count(Farm.id)))
    active_alerts = await db.execute(select(func.count(Alert.id)).where(Alert.is_resolved == False))
    vehicles_moving = await db.execute(select(func.count(Vehicle.id)).where(Vehicle.status == "moving"))
    warehouse_items = await db.execute(select(func.count(WarehouseItem.id)).where(WarehouseItem.status == "in_stock"))
    pending_plans = await db.execute(
        select(func.count(ProcurementPlan.id)).where(ProcurementPlan.status == "recommended")
    )

    # Avg sensor values from last hour
    since = datetime.utcnow() - timedelta(hours=1)
    avg_moisture = await db.execute(
        select(func.avg(SensorReading.soil_moisture)).where(SensorReading.timestamp >= since)
    )
    avg_ndvi = await db.execute(
        select(func.avg(SensorReading.ndvi_index)).where(SensorReading.timestamp >= since)
    )

    total_plans = await db.execute(select(func.count(ProcurementPlan.id)))
    confirmed_plans = await db.execute(
        select(func.count(ProcurementPlan.id)).where(ProcurementPlan.status == "confirmed")
    )
    total = total_plans.scalar() or 1
    confirmed = confirmed_plans.scalar() or 0

    return DashboardKPI(
        total_farms=farms.scalar() or 0,
        active_alerts=active_alerts.scalar() or 0,
        avg_soil_moisture=round(avg_moisture.scalar() or 55.0, 1),
        avg_ndvi=round(avg_ndvi.scalar() or 0.65, 3),
        vehicles_in_transit=vehicles_moving.scalar() or 0,
        warehouse_items=warehouse_items.scalar() or 0,
        pending_procurement_plans=pending_plans.scalar() or 0,
        supply_plan_completion_rate=round(confirmed / total * 100, 1),
    )