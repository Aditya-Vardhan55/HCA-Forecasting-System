from sqlalchemy.orm import Session
from app.core.database import Machine
from app.core.config import settings
from app.services.forecast_service import get_forecast

def get_restock_recommendations(db: Session) -> dict:
    machines        = db.query(Machine).all()
    recommendations = []
    
    for m in machines:
        forecast_data = get_forecast(db, m.id, months=1)
        if not forecast_data or not forecast_data["forecast"]:
            continue
        
        predicted_next  = forecast_data["forecast"][0]["predicted_units"]
        stock           = m.stock_qty
        shortfall       = predicted_next - stock
        
        if shortfall <= 0:
            continue
        
        restock_qty = max(1, round(shortfall + predicted_next * 0.2))
        
        if stock <= settings.URGENT_STOCK_THRESHOLD:
            priority = "urgent"
        elif stock <= settings.LOW_STOCK_THRESHOLD:
            priority = "normal"
        else:
            priority = "low"
            
        recommendations.append({
            "machine_id":                   m.id,
            "machine_name":                 m.name,
            "category":                     m.category,
            "brand":                        m.brand,
            "current_stock":                stock,
            "predicted_demand_next_month":  round(predicted_next, 2),
            "restock_qty":                  restock_qty,
            "priority":                     priority,
        })
        
    priority_order = {"urgent": 0, "normal": 1, "low": 2}
    recommendations.sort(key=lambda x: (
        priority_order[x["priority"]],
        -x["predicted_demand_next_month"]
    ))
    
    return {
        "total_recommendations":    len(recommendations),
        "urgent_count":             sum(1 for r in recommendations if r["priority"] == "urgent"),
        "recommendations":          recommendations
    }