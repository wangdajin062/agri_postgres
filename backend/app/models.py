from datetime import datetime
from sqlalchemy import (
    Column, String, Float, Integer, Boolean, DateTime,
    ForeignKey, Text, JSON, Enum as SAEnum
)
from sqlalchemy.orm import relationship
import enum
from app.database import Base


class AlertLevel(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class VehicleStatus(str, enum.Enum):
    MOVING = "moving"
    IDLE = "idle"
    ALERT = "alert"


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    role = Column(String(32), default="operator")
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)


class Farm(Base):
    __tablename__ = "farms"
    id = Column(String, primary_key=True)
    name = Column(String(128), nullable=False)
    location = Column(String(256))
    area_ha = Column(Float)
    manager = Column(String(128))
    latitude = Column(Float)
    longitude = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)
    plots = relationship("Plot", back_populates="farm")


class Plot(Base):
    __tablename__ = "plots"
    id = Column(String, primary_key=True)
    farm_id = Column(String, ForeignKey("farms.id"), nullable=False)
    plot_code = Column(String(64), unique=True, nullable=False)
    crop_type = Column(String(64))
    area_ha = Column(Float)
    planted_date = Column(DateTime)
    farm = relationship("Farm", back_populates="plots")
    sensor_readings = relationship("SensorReading", back_populates="plot")


class SensorReading(Base):
    __tablename__ = "sensor_readings"
    id = Column(Integer, primary_key=True, autoincrement=True)
    plot_id = Column(String, ForeignKey("plots.id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    soil_moisture = Column(Float)
    soil_ph = Column(Float)
    nitrogen = Column(Float)
    phosphorus = Column(Float)
    potassium = Column(Float)
    air_temperature = Column(Float)
    air_humidity = Column(Float)
    light_intensity = Column(Float)
    co2_concentration = Column(Float)
    ndvi_index = Column(Float)
    plot = relationship("Plot", back_populates="sensor_readings")


class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True, autoincrement=True)
    plot_id = Column(String, ForeignKey("plots.id"), nullable=True)
    vehicle_id = Column(String, nullable=True)
    level = Column(SAEnum(AlertLevel), nullable=False)
    category = Column(String(64))
    message = Column(Text, nullable=False)
    is_resolved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    resolved_at = Column(DateTime, nullable=True)


class Supplier(Base):
    __tablename__ = "suppliers"
    id = Column(String, primary_key=True)
    name = Column(String(128), nullable=False)
    farm_id = Column(String, ForeignKey("farms.id"), nullable=True)
    contact = Column(String(128))
    risk_score = Column(Float, default=0.1)
    credit_rating = Column(String(8), default="A")
    logistics_cost_per_ton = Column(Float)
    latitude = Column(Float)
    longitude = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)


class ProcurementPlan(Base):
    __tablename__ = "procurement_plans"
    id = Column(String, primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    crop_type = Column(String(64))
    demand_tons = Column(Float)
    recommended_supplier_id = Column(String, ForeignKey("suppliers.id"))
    recommended_quantity_tons = Column(Float)
    logistics_cost = Column(Float)
    total_cost = Column(Float)
    quality_score = Column(Float)
    status = Column(String(32), default="pending")
    milp_result = Column(JSON)


class TraceabilityRecord(Base):
    __tablename__ = "traceability_records"
    id = Column(String, primary_key=True)
    batch_id = Column(String(64), unique=True, nullable=False, index=True)
    plot_id = Column(String, ForeignKey("plots.id"))
    product_name = Column(String(128))
    harvest_date = Column(DateTime)
    processing_date = Column(DateTime)
    export_market = Column(String(64))
    compliance_status = Column(JSON)
    blockchain_hash = Column(String(64), unique=True)
    previous_hash = Column(String(64))
    block_index = Column(Integer)
    qr_code_url = Column(String(256))
    events = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)


class WarehouseItem(Base):
    __tablename__ = "warehouse_items"
    id = Column(String, primary_key=True)
    batch_id = Column(String(64), nullable=False, index=True)
    product_name = Column(String(128))
    quantity_kg = Column(Float)
    location_zone = Column(String(16))
    location_rack = Column(String(16))
    rfid_tag = Column(String(64), unique=True)
    entry_date = Column(DateTime, default=datetime.utcnow)
    expiry_date = Column(DateTime)
    status = Column(String(32), default="in_stock")
    temperature_zone = Column(String(32))