import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import init_db
from app.utils.mqtt_client import start_mqtt_listener, stop_mqtt_listener
from app.routers import auth, iot, procurement, traceability, warehouse, coldchain, dashboard, ws

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up...")
    await init_db()
    await start_mqtt_listener(app)
    # Seed demo data on first start
    try:
        from scripts.seed import seed_demo_data
        await seed_demo_data()
    except Exception as e:
        logger.warning(f"Seed data skipped: {e}")
    yield
    await stop_mqtt_listener(app)
    logger.info("Shutdown complete.")


app = FastAPI(
    title="农产品供应链数字化平台",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(iot.router)
app.include_router(procurement.router)
app.include_router(traceability.router)
app.include_router(warehouse.router)
app.include_router(coldchain.router)
app.include_router(dashboard.router)
app.include_router(ws.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "agri-supply-chain"}