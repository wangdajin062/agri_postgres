"""
Seed demo data into the database on first startup.
Idempotent: skips if data already exists.
"""
import uuid
import logging
from datetime import datetime, timedelta
import random
from sqlalchemy import select, func
from app.database import AsyncSessionLocal
from app.models import Farm, Plot, Supplier, Vehicle, SensorReading, ColdChainReading, WarehouseItem, VehicleStatus

logger = logging.getLogger(__name__)

FARMS = [
    {"name": "黑龙江绿源农场", "location": "黑龙江省哈尔滨市", "lat": 45.75, "lon": 126.63, "area": 500.0, "manager": "王大明"},
    {"name": "山东寿光蔬菜基地", "location": "山东省寿光市", "lat": 36.85, "lon": 118.73, "area": 200.0, "manager": "李秀英"},
    {"name": "云南高原有机农场", "location": "云南省大理州", "lat": 25.60, "lon": 100.26, "area": 120.0, "manager": "张云峰"},
]

VEHICLES = [
    {"plate": "黑A 12345", "driver": "刘师傅", "phone": "13800138001", "cap": 20.0, "dest": "上海港", "lat": 46.5, "lon": 127.1},
    {"plate": "鲁B 67890", "driver": "陈师傅", "phone": "13800138002", "cap": 15.0, "dest": "青岛港", "lat": 37.2, "lon": 119.5},
    {"plate": "云C 11111", "driver": "赵师傅", "phone": "13800138003", "cap": 10.0, "dest": "昆明海关", "lat": 25.0, "lon": 102.7},
]

SUPPLIERS = [
    {"name": "绿源农业合作社", "risk": 0.05, "credit": "AAA", "logistics": 45.0, "lat": 45.75, "lon": 126.63},
    {"name": "寿光蔬菜出口公司", "risk": 0.10, "credit": "AA", "logistics": 55.0, "lat": 36.85, "lon": 118.73},
    {"name": "云农高原有机", "risk": 0.08, "credit": "AA", "logistics": 70.0, "lat": 25.60, "lon": 100.26},
    {"name": "内蒙古草原牧业", "risk": 0.15, "credit": "A", "logistics": 80.0, "lat": 41.80, "lon": 111.65},
]


async def seed_demo_data():
    async with AsyncSessionLocal() as db:
        # Check if already seeded
        existing = await db.execute(select(func.count(Farm.id)))
        if (existing.scalar() or 0) > 0:
            return

        logger.info("Seeding demo data...")

        farm_ids = []
        for f in FARMS:
            farm_id = str(uuid.uuid4())
            farm_ids.append(farm_id)
            db.add(Farm(
                id=farm_id, name=f["name"], location=f["location"],
                area_ha=f["area"], manager=f["manager"],
                latitude=f["lat"], longitude=f["lon"],
            ))

        await db.flush()

        # Create 2 plots per farm with sensor history
        plot_ids = []
        for i, farm_id in enumerate(farm_ids):
            for j in range(2):
                plot_id = str(uuid.uuid4())
                plot_ids.append(plot_id)
                crops = ["大豆", "玉米", "蔬菜", "水果", "小麦", "水稻"]
                db.add(Plot(
                    id=plot_id,
                    farm_id=farm_id,
                    plot_code=f"PLOT-{i+1:02d}-{j+1:02d}",
                    crop_type=crops[(i * 2 + j) % len(crops)],
                    area_ha=random.uniform(20, 80),
                    planted_date=datetime.utcnow() - timedelta(days=random.randint(30, 90)),
                ))
                # 48 hours of sensor history (15-min intervals)
                for k in range(48 * 4):
                    ts = datetime.utcnow() - timedelta(minutes=15 * k)
                    db.add(SensorReading(
                        plot_id=plot_id,
                        timestamp=ts,
                        soil_moisture=random.uniform(40, 75),
                        soil_ph=random.uniform(5.8, 7.2),
                        nitrogen=random.uniform(50, 150),
                        phosphorus=random.uniform(20, 80),
                        potassium=random.uniform(100, 250),
                        air_temperature=random.uniform(18, 32),
                        air_humidity=random.uniform(55, 80),
                        light_intensity=random.uniform(5000, 80000),
                        co2_concentration=random.uniform(380, 650),
                        ndvi_index=random.uniform(0.55, 0.85),
                    ))

        await db.flush()

        # Suppliers
        supplier_ids = []
        for s in SUPPLIERS:
            sid = str(uuid.uuid4())
            supplier_ids.append(sid)
            db.add(Supplier(
                id=sid, name=s["name"],
                risk_score=s["risk"], credit_rating=s["credit"],
                logistics_cost_per_ton=s["logistics"],
                latitude=s["lat"], longitude=s["lon"],
            ))

        # Flush suppliers before adding vehicles (FK integrity)
        await db.flush()

        # Vehicles with cold chain history
        vehicle_ids = []
        for v in VEHICLES:
            vid = str(uuid.uuid4())
            vehicle_ids.append((vid, v))
            db.add(Vehicle(
                id=vid, plate_number=v["plate"],
                driver_name=v["driver"], driver_phone=v["phone"],
                capacity_tons=v["cap"], is_refrigerated=True,
                status=VehicleStatus.MOVING,
                current_latitude=v["lat"], current_longitude=v["lon"],
                destination=v["dest"],
                eta=datetime.utcnow() + timedelta(hours=random.randint(4, 24)),
                last_update=datetime.utcnow(),
            ))

        # Flush vehicles before inserting cold chain readings (FK dependency)
        await db.flush()

        for vid, v in vehicle_ids:
            # Last 24h cold chain readings (every 60s — limit to 1440 entries per vehicle)
            for k in range(24 * 60):
                ts = datetime.utcnow() - timedelta(minutes=k)
                db.add(ColdChainReading(
                    vehicle_id=vid,
                    timestamp=ts,
                    latitude=v["lat"] + random.uniform(-0.5, 0.5),
                    longitude=v["lon"] + random.uniform(-0.5, 0.5),
                    temperature_front=random.uniform(2.5, 5.5),
                    temperature_rear=random.uniform(3.0, 6.0),
                    humidity=random.uniform(78, 88),
                    door_opened=False,
                    shock_detected=False,
                    battery_level=random.uniform(60, 95),
                ))

        # Warehouse items
        zones = ["A", "B", "C", "D"]
        products = ["大豆原料", "玉米粒", "有机蔬菜", "冷冻水果"]
        for i in range(30):
            db.add(WarehouseItem(
                id=str(uuid.uuid4()),
                batch_id=f"BATCH-SEED-{i:03d}",
                product_name=random.choice(products),
                quantity_kg=random.uniform(500, 5000),