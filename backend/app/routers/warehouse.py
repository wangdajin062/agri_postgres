import uuid
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from app.database import get_db
from app.models import WarehouseItem
from app.schemas import WarehouseItemOut
from app.utils.auth import get_current_user

router = APIRouter(prefix="/api/warehouse", tags=["warehouse"])


@router.get("/items", response_model=list[WarehouseItemOut])
async def list_items(
    status: str = Query(default="in_stock"),
    zone: str = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    q = select(WarehouseItem).where(WarehouseItem.status == status)
    if zone:
        q = q.where(WarehouseItem.location_zone == zone)
    q = q.order_by(WarehouseItem.entry_date)
    result = await db.execute(q)
    return result.scalars().all()


@router.post("/items", response_model=WarehouseItemOut, status_code=201)
async def add_item(
    batch_id: str = Query(...),
    product_name: str = Query(...),
    quantity_kg: float = Query(..., gt=0),
    location_zone: str = Query(...),
    location_rack: str = Query(...),
    rfid_tag: str = Query(...),
    shelf_life_days: int = Query(default=30, ge=1),
    temperature_zone: str = Query(default="常温"),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    item = WarehouseItem(
        id=str(uuid.uuid4()),
        batch_id=batch_id,
        product_name=product_name,
        quantity_kg=quantity_kg,
        location_zone=location_zone,
        location_rack=location_rack,
        rfid_tag=rfid_tag,
        entry_date=datetime.utcnow(),
        expiry_date=datetime.utcnow() + timedelta(days=shelf_life_days),
        status="in_stock",
        temperature_zone=temperature_zone,
    )
    db.add(item)
    await db.flush()
    await db.refresh(item)
    return item


@router.get("/heatmap")
async def get_heatmap(db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    """Returns zone-level inventory density for heatmap visualization."""
    result = await db.execute(
        select(
            WarehouseItem.location_zone,
            WarehouseItem.location_rack,
            func.count(WarehouseItem.id).label("item_count"),
            func.sum(WarehouseItem.quantity_kg).label("total_kg"),
        )
        .where(WarehouseItem.status == "in_stock")
        .group_by(WarehouseItem.location_zone, WarehouseItem.location_rack)
    )
    rows = result.all()
    return [
        {
            "zone": r.location_zone,
            "rack": r.location_rack,
            "item_count": r.item_count,
            "total_kg": round(r.total_kg or 0, 2),
        }
        for r in rows
    ]


@router.get("/expiry-alerts")
async def get_expiry_alerts(
    days_threshold: int = Query(default=15, ge=1, le=60),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    """Items expiring within the threshold window (FIFO priority)."""
    cutoff = datetime.utcnow() + timedelta(days=days_threshold)
    result = await db.execute(
        select(WarehouseItem)
        .where(WarehouseItem.status == "in_stock", WarehouseItem.expiry_date <= cutoff)
        .order_by(WarehouseItem.expiry_date)
    )
    items = result.scalars().all()
    return [
        {
            "id": i.id,
            "batch_id": i.batch_id,
            "product_name": i.product_name,
            "quantity_kg": i.quantity_kg,
            "location_zone": i.location_zone,
            "location_rack": i.location_rack,
            "expiry_date": i.expiry_date.isoformat() if i.expiry_date else None,
            "days_remaining": (i.expiry_date - datetime.utcnow()).days if i.expiry_date else None,
        }
        for i in items
    ]


@router.get("/kpis")
async def get_kpis(db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    total = await db.execute(select(func.count(WarehouseItem.id)).where(WarehouseItem.status == "in_stock"))
    shipped = await db.execute(select(func.count(WarehouseItem.id)).where(WarehouseItem.status == "shipped"))
    expired = await db.execute(
        select(func.count(WarehouseItem.id)).where(
            WarehouseItem.status == "in_stock",
            WarehouseItem.expiry_date < datetime.utcnow(),
        )
    )
    total_kg = await db.execute(
        select(func.sum(WarehouseItem.quantity_kg)).where(WarehouseItem.status == "in_stock")
    )
    return {
        "in_stock": total.scalar() or 0,
        "shipped": shipped.scalar() or 0,
        "expired": expired.scalar() or 0,
        "total_kg": round(total_kg.scalar() or 0, 2),
    }


@router.patch("/items/{item_id}/ship")
async def ship_item(item_id: str, db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    result = await db.execute(select(WarehouseItem).where(WarehouseItem.id == item_id))
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(404, "货物不存在")
    item.status = "shipped"
    return {"message": "出库成功"}