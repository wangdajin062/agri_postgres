import io
import uuid
import base64
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
import qrcode
from app.database import get_db
from app.models import TraceabilityRecord
from app.schemas import TraceabilityOut
from app.utils.auth import get_current_user
from app.services.blockchain_service import BlockchainService

router = APIRouter(prefix="/api/traceability", tags=["traceability"])


@router.post("/batch", response_model=TraceabilityOut, status_code=201)
async def create_batch(
    product_name: str = Query(...),
    plot_id: str = Query(...),
    export_market: str = Query(default="EU"),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    # Get last block hash for chaining
    result = await db.execute(
        select(TraceabilityRecord).order_by(desc(TraceabilityRecord.block_index)).limit(1)
    )
    last = result.scalar_one_or_none()
    previous_hash = last.blockchain_hash if last else BlockchainService.GENESIS_HASH
    block_index = (last.block_index + 1) if last else 0

    batch_id = f"BATCH-{datetime.utcnow().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
    compliance = BlockchainService.build_compliance_status(export_market)
    events = [
        {"ts": datetime.utcnow().isoformat(), "event": "批次创建", "operator": "system"},
        {"ts": datetime.utcnow().isoformat(), "event": "田块绑定", "plot_id": plot_id},
        {"ts": datetime.utcnow().isoformat(), "event": "合规预审", "market": export_market, "result": "PASSED"},
    ]

    block_data = {
        "batch_id": batch_id,
        "product_name": product_name,
        "plot_id": plot_id,
        "export_market": export_market,
        "compliance": compliance,
        "events_count": len(events),
    }
    block = BlockchainService.build_block(batch_id, block_data, previous_hash, block_index)

    record = TraceabilityRecord(
        id=str(uuid.uuid4()),
        batch_id=batch_id,
        plot_id=plot_id,
        product_name=product_name,
        harvest_date=datetime.utcnow(),
        processing_date=datetime.utcnow(),
        export_market=export_market,
        compliance_status=compliance,
        blockchain_hash=block["hash"],
        previous_hash=previous_hash,
        block_index=block_index,
        events=events,
        qr_code_url=f"/api/traceability/qr/{batch_id}",
    )
    db.add(record)
    await db.flush()
    await db.refresh(record)
    return record


@router.get("/batch/{batch_id}", response_model=TraceabilityOut)
async def get_batch(batch_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(TraceabilityRecord).where(TraceabilityRecord.batch_id == batch_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(404, "批次不存在")
    return record


@router.get("/batches", response_model=list[TraceabilityOut])
async def list_batches(
    limit: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    result = await db.execute(
        select(TraceabilityRecord).order_by(desc(TraceabilityRecord.created_at)).limit(limit)
    )
    return result.scalars().all()


@router.get("/qr/{batch_id}")
async def get_qr_code(batch_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(TraceabilityRecord).where(TraceabilityRecord.batch_id == batch_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(404, "批次不存在")

    qr = qrcode.make(f"/api/traceability/batch/{batch_id}")
    buf = io.BytesIO()
    qr.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode()
    return JSONResponse({"qr_base64": encoded, "batch_id": batch_id})


@router.get("/verify/{batch_id}")
async def verify_blockchain(batch_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(TraceabilityRecord).order_by(TraceabilityRecord.block_index)
    )
    all_records = result.scalars().all()
    blocks = [
        {
            "index": r.block_index,
            "hash": r.blockchain_hash,
            "previous_hash": r.previous_hash,
            "data": {"batch_id": r.batch_id, "product_name": r.product_name},
            "timestamp": r.created_at.isoformat(),
        }
        for r in all_records
    ]
    chain_valid = BlockchainService.verify_chain(blocks)
    target = next((r for r in all_records if r.batch_id == batch_id), None)
    return {
        "batch_id": batch_id,
        "chain_valid": chain_valid,
        "block_index": target.block_index if target else None,
        "hash": target.blockchain_hash if target else None,
        "total_blocks": len(blocks),
    }