"""
MILP-based procurement optimization using PuLP.
Minimizes total cost subject to demand, quality, risk, and logistics constraints.
"""
from typing import Optional
import logging

logger = logging.getLogger(__name__)


def run_procurement_optimization(
    demand_tons: float,
    suppliers: list[dict],
    crop_type: str,
) -> Optional[dict]:
    """
    suppliers: list of dicts with keys:
        id, name, available_tons, price_per_ton, logistics_cost_per_ton,
        quality_score (0-1), risk_score (0-1, lower=better), loss_rate (0-1)
    Returns dict with allocation per supplier and total cost.
    """
    try:
        import pulp

        prob = pulp.LpProblem("Procurement_Optimization", pulp.LpMinimize)

        # Decision variables: quantity allocated to each supplier (tons)
        x = {
            s["id"]: pulp.LpVariable(f"x_{s['id']}", lowBound=0, upBound=s["available_tons"])
            for s in suppliers
        }

        # Objective: minimize total cost (price + logistics) weighted by risk
        prob += pulp.lpSum(
            (s["price_per_ton"] + s["logistics_cost_per_ton"]) * (1 + 0.2 * s["risk_score"]) * x[s["id"]]
            for s in suppliers
        )

        # Constraint: total supply must meet demand
        prob += pulp.lpSum(x[s["id"]] * (1 - s["loss_rate"]) for s in suppliers) >= demand_tons

        # Constraint: minimum quality threshold
        for s in suppliers:
            if s["quality_score"] < 0.6:
                prob += x[s["id"]] == 0

        # Constraint: no single supplier > 60% of demand (diversification)
        for s in suppliers:
            prob += x[s["id"]] <= 0.6 * demand_tons / (1 - s["loss_rate"])

        prob.solve(pulp.PULP_CBC_CMD(msg=0))

        if pulp.LpStatus[prob.status] != "Optimal":
            logger.warning(f"MILP non-optimal status: {pulp.LpStatus[prob.status]}")
            return None

        allocation = {s["id"]: round(pulp.value(x[s["id"]]) or 0, 2) for s in suppliers}
        total_cost = round(pulp.value(prob.objective) or 0, 2)

        best_supplier = max(
            [(sid, qty) for sid, qty in allocation.items() if qty > 0],
            key=lambda t: t[1],
            default=(None, 0),
        )

        return {
            "status": "optimal",
            "allocation": allocation,
            "total_cost": total_cost,
            "best_supplier_id": best_supplier[0],
            "best_supplier_qty": best_supplier[1],
        }

    except Exception as e:
        logger.error(f"MILP optimization error: {e}")
        return None