from datetime import datetime
from app.models import Alert, AlertLevel


SENSOR_THRESHOLDS = {
    "soil_moisture": (20.0, 80.0),
    "soil_ph": (5.5, 7.5),
    "nitrogen": (10.0, 200.0),
    "air_temperature": (5.0, 40.0),
    "air_humidity": (30.0, 90.0),
    "co2_concentration": (300.0, 1500.0),
    "ndvi_index": (0.3, 1.0),
}

COLDCHAIN_THRESHOLDS = {
    "temperature_front": (2.0, 8.0),
    "temperature_rear": (2.0, 8.0),
    "humidity": (70.0, 95.0),
    "battery_level": (20.0, 100.0),
}


def check_sensor_alerts(reading: dict, plot_id: str) -> list[Alert]:
    alerts = []
    for field, (low, high) in SENSOR_THRESHOLDS.items():
        value = reading.get(field)
        if value is None:
            continue
        if value < low or value > high:
            level = AlertLevel.CRITICAL if (value < low * 0.8 or value > high * 1.2) else AlertLevel.WARNING
            alerts.append(
                Alert(
                    plot_id=plot_id,
                    level=level,
                    category="sensor",
                    message=f"{field} 超出阈值: 当前值={value:.2f}, 正常范围=[{low}, {high}]",
                    created_at=datetime.utcnow(),
                )
            )
    return alerts


def check_coldchain_alerts(reading: dict, vehicle_id: str) -> list[Alert]:
    alerts = []
    for field, (low, high) in COLDCHAIN_THRESHOLDS.items():
        value = reading.get(field)
        if value is None:
            continue
        if value < low or value > high:
            level = AlertLevel.CRITICAL if field in ("temperature_front", "temperature_rear") else AlertLevel.WARNING
            alerts.append(
                Alert(
                    vehicle_id=vehicle_id,
                    level=level,
                    category="coldchain",
                    message=f"[冷链] {field} 异常: 当前值={value:.2f}, 标准范围=[{low}, {high}]",
                    created_at=datetime.utcnow(),
                )
            )
    if reading.get("door_opened"):
        alerts.append(
            Alert(
                vehicle_id=vehicle_id,
                level=AlertLevel.WARNING,
                category="coldchain",
                message="车门被打开 — 请核实是否为计划性操作",
                created_at=datetime.utcnow(),
            )
        )
    if reading.get("shock_detected"):
        alerts.append(
            Alert(
                vehicle_id=vehicle_id,
                level=AlertLevel.WARNING,
                category="coldchain",
                message="检测到剧烈震动事件",
                created_at=datetime.utcnow(),
            )
        )
    return alerts