from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from app.database import get_db
from app.models import Vehicle, ColdChainReading, Alert
from app.schemas import VehicleOut, ColdChainReadingOut
from app.utils.auth import get_current_user
from app.services.alert_service import check_coldchain_alerts

router = APIRouter(prefix="/api/coldchain", tags=["coldchain"])


@router.get("/vehicles", response_model=list[VehicleOut])
async def list_vehicles(db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    result = await db.execute(select(Vehicle).order_by(Vehicle.plate_number))
    return result.scalars().all()


@router.get("/vehicles/{vehicle_id}/readings", response_model=list[ColdChainReadingOut])
async def get_vehicle_readings(
    vehicle_id: str,
    hours: int = Query(default=24, ge=1, le=72),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    since = datetime.utcnow() - timedelta(hours=hours)
    result = await db.execute(
        select(ColdChainReading)
        .where(ColdChainReading.vehicle_id == vehicle_id, ColdChainReading.timestamp >= since)
        .order_by(ColdChainReading.timestamp)
        .limit(300)
    )
    return result.scalars().all()


@router.post("/readings", status_code=201)
async def ingest_reading(
    vehicle_id: str = Query(...),
    latitude: float = Query(...),
    longitude: float = Query(...),
    temperature_front: float = Query(...),
    temperature_rear: float = Query(...),
    humidity: float = Query(...),
    battery_level: float = Query(default=100.0),
    door_opened: bool = Query(default=False),
    shock_detected: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    reading_data = {
        "temperature_front": temperature_front,
        "temperature_rear": temperature_rear,
        "humidity": humidity,
        "battery_level": battery_level,
        "door_opened": door_opened,
        "shock_detected": shock_detected,
    }

    reading = ColdChainReading(
        vehicle_id=vehicle_id,
        latitude=latitude,
        longitude=longitude,
        **reading_data,
    )
    db.add(reading)

    # Update vehicle position
    result = await db.execute(select(Vehicle).where(Vehicle.id == vehicle_id))
    vehicle = result.scalar_one_or_none()
    if vehicle:
        vehicle.current_latitude = latitude
        vehicle.current_longitude = longitude
        vehicle.last_update = datetime.utcnow()

    alerts = check_coldchain_alerts(reading_data, vehicle_id)
    for a in alerts:
        db.add(a)

    await db.flush()
    return {"message": "ok", "alerts_generated": len(alerts)}


@router.get("/live-map")
async def get_live_map(db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    """Returns current position and status of all vehicles for the GIS map."""
    result = await db.execute(select(Vehicle))
    vehicles = result.scalars().all()
    return [
        {
            "id": v.id,
            "plate_number": v.plate_number,
            "status": v.status,
            "latitude": v.current_latitude,
            "longitude": v.current_longitude,
            "destination": v.destination,
            "eta": v.eta.isoformat() if v.eta else None,
            "last_update": v.last_update.isoformat() if v.last_update else None,
        }
        for v in vehicles
        if v.current_latitude is not None
    ]


@router.get("/stats")
async def get_stats(db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    vehicles_total = await db.execute(select(func.count(Vehicle.id)))
    vehicles_moving = await db.execute(select(func.count(Vehicle.id)).where(Vehicle.status == "moving"))
    recent_alerts = await db.execute(
        select(func.count(Alert.id)).where(
            Alert.category == "coldchain",
            Alert.is_resolved == False,
            Alert.created_at >= datetime.utcnow() - timedelta(hours=24),
        )
    )
    avg_temp = await db.execute(
        select(func.avg(ColdChainReading.temperature_front)).where(
            ColdChainReading.timestamp >= datetime.utcnow() - timedelta(hours=1)
        )
    )
    return {
        "vehicles_total": vehicles_total.scalar() or 0,
        "vehicles_in_transit": vehicles_moving.scalar() or 0,
        "active_alerts_24h": recent_alerts.scalar() or 0,
        "avg_temperature_1h": round(avg_temp.scalar() or 4.0, 2),
    }