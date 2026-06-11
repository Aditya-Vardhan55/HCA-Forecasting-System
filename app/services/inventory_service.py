from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import Machine, SaleRecord

def get_velocity(total_sold: int) -> str:
    if total_sold >= 50:
        return "high"
    elif total_sold >= 20:
        return "medium"
    return "low"

def get_inventory_summary(db: Session) -> dict:
    machines = db.query(Machine).all()
    
    result = []
    total_revenue = 0.0
    total_units_sold = 0
    
    for m in machines:
        sold = (
            db.query(func.sum(SaleRecord.quantity))
            .filter(SaleRecord.machine_id == m.id)
            .scalar() or 0
        )
        revenue = sold * m.unit_price
        total_revenue += revenue
        total_units_sold += sold
        
        result.append({
            "machine_id": m.id,
            "name": m.name,
            "category": m.category,
            "brand": m.brand,
            "unit_price": m.unit_price,
            "stock_qty": m.stock_qty,
            "total_sold": sold,
            "revenue_inr": revenue,
            "velocity": get_velocity(sold),
        })
        
    result.sort(key=lambda x: x["total_sold"], reverse=True)
    
    return {
        "total_machines": len(machines),
        "total_revenue": total_revenue,
        "total_units_sold": total_units_sold,
        "machines": result,
    }