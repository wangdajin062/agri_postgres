import json
import logging
import asyncio
import paho.mqtt.client as mqtt
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_message_queue: asyncio.Queue = asyncio.Queue()


def get_message_queue() -> asyncio.Queue:
    return _message_queue


def _on_connect(client, userdata, flags, rc):
    if rc == 0:
        logger.info("MQTT connected")
        client.subscribe("agri/sensors/#")
        client.subscribe("agri/coldchain/#")
        client.subscribe("agri/warehouse/#")
    else:
        logger.error(f"MQTT connection failed: rc={rc}")


def _on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        _message_queue.put_nowait({"topic": msg.topic, "payload": payload})
    except Exception as e:
        logger.warning(f"MQTT message parse error: {e}")


def create_mqtt_client() -> mqtt.Client:
    client = mqtt.Client(client_id="agri-backend", clean_session=True)
    client.on_connect = _on_connect
    client.on_message = _on_message
    return client


async def start_mqtt_listener(app):
    client = create_mqtt_client()
    try:
        client.connect(settings.mqtt_broker, settings.mqtt_port, keepalive=60)
        client.loop_start()
        app.state.mqtt_client = client
        logger.info("MQTT listener started")
    except Exception as e:
        logger.error(f"MQTT start failed: {e}")


async def stop_mqtt_listener(app):
    client = getattr(app.state, "mqtt_client", None)
    if client:
        client.loop_stop()
        client.disconnect()