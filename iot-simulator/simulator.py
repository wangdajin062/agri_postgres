"""
IoT data simulator — publishes realistic sensor and cold-chain data via MQTT.
Runs every 60 seconds; simulates anomalies periodically to trigger alerts.
"""
import json
import math
import random
import time
import logging
import os
import requests

import paho.mqtt.client as mqtt

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

MQTT_BROKER = os.getenv("MQTT_BROKER", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")
ADMIN_USER = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASS = os.getenv("ADMIN_PASSWORD", "Admin@2024!")

PUBLISH_INTERVAL = 60  # seconds


def get_token() -> str:
    for attempt in range(5):
        try:
            resp = requests.post(
                f"{BACKEND_URL}/api/auth/login",
                json={"username": ADMIN_USER, "password": ADMIN_PASS},
                timeout=10,
            )
            resp.raise_for_status()
            return resp.json()["access_token"]
        except Exception as e:
            logger.warning(f"Auth attempt {attempt+1} failed: {e}")
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("Cannot authenticate with backend")


def get_plots(token: str) -> list[dict]:
    resp = requests.get(
        f"{BACKEND_URL}/api/iot/plots",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def get_vehicles(token: str) -> list[dict]:
    resp = requests.get(
        f"{BACKEND_URL}/api/coldchain/vehicles",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def simulate_sensor(plot_id: str, cycle: int) -> dict:
    # Introduce a periodic anomaly every 20 cycles
    anomaly = (cycle % 20 == 0)
    return {
        "plot_id": plot_id,
        "soil_moisture": 15.0 if anomaly else random.gauss(58, 6),
        "soil_ph": random.gauss(6.5, 0.3),
        "nitrogen": random.gauss(100, 20),
        "phosphorus": random.gauss(50, 10),
        "potassium": random.gauss(180, 30),
        "air_temperature": random.gauss(25, 3),
        "air_humidity": random.gauss(68, 8),
        "light_intensity": max(0, 40000 + 35000 * math.sin(cycle * 0.26)),  # diurnal cycle
        "co2_concentration": random.gauss(420, 30),
        "ndvi_index": random.gauss(0.70, 0.05),
    }


def simulate_coldchain(vehicle_id: str, cycle: int) -> dict:
    anomaly_temp = (cycle % 15 == 0)
    return {
        "vehicle_id": vehicle_id,
        "latitude": 45.75 + 0.01 * cycle * random.uniform(-1, 1),
        "longitude": 126.63 + 0.01 * cycle * random.uniform(-1, 1),
        "temperature_front": 12.5 if anomaly_temp else random.gauss(4.0, 0.5),
        "temperature_rear": random.gauss(4.5, 0.6),
        "humidity": random.gauss(82, 3),
        "battery_level": max(20, 90 - cycle * 0.05),
        "door_opened": (cycle % 30 == 0),
        "shock_detected": (cycle % 50 == 0),
    }


def publish_sensor(client: mqtt.Client, data: dict):
    topic = f"agri/sensors/{data['plot_id']}"
    client.publish(topic, json.dumps(data), qos=1)


def publish_coldchain(client: mqtt.Client, data: dict):
    topic = f"agri/coldchain/{data['vehicle_id']}"
    client.publish(topic, json.dumps(data), qos=1)


def ingest_sensor_via_api(data: dict, token: str):
    try:
        requests.post(
            f"{BACKEND_URL}/api/iot/readings",
            json=data,
            headers={"Authorization": f"Bearer {token}"},
            timeout=10,
        )
    except Exception as e:
        logger.warning(f"Sensor ingest failed: {e}")


def ingest_coldchain_via_api(data: dict, token: str):
    try:
        params = {k: v for k, v in data.items() if k != "vehicle_id"}
        requests.post(
            f"{BACKEND_URL}/api/coldchain/readings",
            params={"vehicle_id": data["vehicle_id"], **params},
            headers={"Authorization": f"Bearer {token}"},
            timeout=10,
        )
    except Exception as e:
        logger.warning(f"Cold chain ingest failed: {e}")


def main():
    # Wait for broker
    time.sleep(10)

    client = mqtt.Client(client_id="agri-iot-simulator")
    for attempt in range(10):
        try:
            client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
            client.loop_start()
            logger.info("MQTT connected")
            break
        except Exception as e:
            logger.warning(f"MQTT connect attempt {attempt+1}: {e}")
            time.sleep(5)

    # Wait for backend
    time.sleep(20)

    token = get_token()
    token_refresh_cycle = 0