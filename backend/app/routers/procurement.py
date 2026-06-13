from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from datetime import datetime, timedelta
import uuid
from app.database import get_db
from app.models import ProcurementPlan, Supplier
from app.schemas import ProcurementPlanOut
from app.utils.auth import get_current_user
from app.services.milp_service import run_procurement_optimization

router = APIRouter(prefix="/api/procurement", tags=["procurement"])


@router.get("/suppliers")
async def list_suppliers(db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    result = await db.execute(select(Supplier))
    suppliers = result.scalars().all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "risk_score": s.risk_score,
            "credit_rating": s.credit_rating,
            "logistics_cost_per_ton": s.logistics_cost_per_ton,
            "latitude": s.latitude,
            "longitude": s.longitude,
        }
        for s in suppliers
    ]


@router.post("/optimize", response_model=ProcurementPlanOut, status_code=201)
async def optimize_procurement(
    crop_type: str = Query(..., description="农产品品类"),
    demand_tons: float = Query(..., gt=0, description="需求量(吨)"),
    period_days: int = Query(default=30, ge=7, le=90),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    # Fetch suppliers and build input for MILP
    result = await db.execute(select(Supplier))
    suppliers = result.scalars().all()
    if not suppliers:
        raise HTTPException(400, "无可用供应商，请先初始化数据")

    supplier_data = [
        {
            "id": s.id,
            "name": s.name,
            "available_tons": demand_tons * 1.5,  # assumes each supplier can supply up to 1.5x demand
            "price_per_ton": 800 + (s.risk_score * 200),
            "logistics_cost_per_ton": s.logistics_cost_per_ton or 50,
            "quality_score": 1.0 - s.risk_score,
            "risk_score": s.risk_score,
            "loss_rate": 0.03 + s.risk_score * 0.05,
        }
        for s in suppliers
    ]

    milp_result = run_procurement_optimization(demand_tons, supplier_data, crop_type)
    if not milp_result:
        raise HTTPException(500, "MILP优化计算失败")

    best_id = milp_result.get("best_supplier_id")
    best_qty = milp_result.get("best_supplier_qty", 0)
    best_supplier = next((s for s in supplier_data if s["id"] == best_id), None)
    logistics_cost = (best_supplier["logistics_cost_per_ton"] * best_qty) if best_supplier else 0
    quality_score = (best_supplier["quality_score"] if best_supplier else 0.8)

    plan = ProcurementPlan(
        id=str(uuid.uuid4()),
        period_start=datetime.utcnow(),
        period_end=datetime.utcnow() + timedelta(days=period_days),
        crop_type=crop_type,
        demand_tons=demand_tons,
        recommended_supplier_id=best_id,
        recommended_quantity_tons=best_qty,
        logistics_cost=round(logistics_cost, 2),
        total_cost=round(milp_result["total_cost"], 2),
        quality_score=round(quality_score, 3),
        status="recommended",
        milp_result=milp_result,
    )
    db.add(plan)
    await db.flush()
    await db.refresh(plan)
    return plan


@router.get("/plans", response_model=list[ProcurementPlanOut])
async def list_plans(
    limit: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    result = await db.execute(select(ProcurementPlan).order_by(desc(ProcurementPlan.created_at)).limit(limit))
    return result.scalars().all()


@router.patch("/plans/{plan_id}/confirm")
async def confirm_plan(
    plan_id: str,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    result = await db.execute(select(ProcurementPlan).where(ProcurementPlan.id == plan_id))
    plan = result.scalar_one_or_none()
    if not plan:
        raise HTTPException(404, "采购计划不存在")
    plan.status = "confirmed"
    return {"message": "已确认"}