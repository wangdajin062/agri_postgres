from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, field_validator


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str
    password: str


class SensorReadingIn(BaseModel):
    plot_id: str
    soil_moisture: Optional[float] = None
    soil_ph: Optional[float] = None
    nitrogen: Optional[float] = None
    phosphorus: Optional[float] = None
    potassium: Optional[float] = None
    air_temperature: Optional[float] = None
    air_humidity: Optional[float] = None
    light_intensity: Optional[float] = None
    co2_concentration: Optional[float] = None
    ndvi_index: Optional[float] = None

    @field_validator('plot_id')
    @classmethod
    def plot_id_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('plot_id must not be empty')
        return v.strip()


class SensorReadingOut(SensorReadingIn):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True


class AlertOut(BaseModel):
    id: int
    plot_id: Optional[str]
    vehicle_id: Optional[str]
    level: str
    category: str
    message: str
    is_resolved: bool
    created_at: datetime

    class Config:
        from_attributes = True


class FarmOut(BaseModel):
    id: str
    name: str
    location: str
    area_ha: float
    manager: str
    latitude: Optional[float]
    longitude: Optional[float]

    class Config:
        from_attributes = True


class PlotOut(BaseModel):
    id: str
    farm_id: str
    plot_code: str
    crop_type: str
    area_ha: float

    class Config:
        from_attributes = True


class ProcurementPlanOut(BaseModel):
    id: str
    created_at: datetime
    period_start: datetime
    period_end: datetime
    crop_type: str
    demand_tons: float
    recommended_quantity_tons: float
    logistics_cost: float
    total_cost: float
    quality_score: float
    status: str
    milp_result: Optional[Any]

    class Config:
        from_attributes = True


class TraceabilityOut(BaseModel):
    id: str
    batch_id: str
    product_name: str
    blockchain_hash: str
    block_index: int
    compliance_status: Any
    events: Any
    created_at: datetime

    class Config:
        from_attributes = True


class WarehouseItemOut(BaseModel):
    id: str
    batch_id: str
    product_name: str
    quantity_kg: float
    location_zone: str
    location_rack: str
    entry_date: datetime
    expiry_date: Optional[datetime]
    status: str

    class Config:
        from_attributes = True


class VehicleOut(BaseModel):
    id: str
    plate_number: str
    driver_name: str
    status: str
    current_latitude: Optional[float]
    current_longitude: Optional[float]
    destination: Optional[str]
    eta: Optional[datetime]
    last_update: datetime

    class Config:
        from_attributes = True


class ColdChainReadingOut(BaseModel):
    id: int
    vehicle_id: str
    timestamp: datetime
    latitude: Optional[float]
    longitude: Optional[float]