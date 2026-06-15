from datetime import date
from dateutil.relativedelta import relativedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from app.core.database import Machine, SaleRecord
from app.core.model_loader import load_model, predict_with_model, get_model_version

def _get_monthly_sales(db: Session, machine_id: str) -> list[dict]:
    rows = (
        db.query(
            extract("year", SaleRecord.sale_date).label("year"),
            extract("month", SaleRecord.sale_date).label("month"),
            func.sum(SaleRecord.quantity).label("qty"),
        )
        .filter(SaleRecord.machine_id == machine_id)
        .group_by("year", "month")
        .order_by("year", "month")
        .all()
    )
    return [{"year": int(r.year), "month": int(r.month), "qty": int(r.qty)} for r in rows]

def _statistical_forecast(monthly_sales: list[dict], months_ahead: int) -> list[dict]:
    if not monthly_sales:
        return []
    
    qtys = [r["qty"] for r in monthly_sales]
    weights = list(range(1, min(len(qtys), 6) + 1))
    recent = qtys[-len(weights):]
    baseline = sum(w * q for w, q in zip(weights, recent)) / sum(weights)
    
    if len(qtys) >= 6:
        last6 = qtys[-6:]
        trend = (last6[-1] - last6[0]) / 5
    else:
        trend = 0.0
        
    last = monthly_sales[-1]
    current = date(last["year"], last["month"], 1)
    
    results = []
    for i in range(1, months_ahead + 1):
        future = current + relativedelta(months=i)
        predicted = max(0.0, baseline + trend * i)
        margin = predicted * 0.25
        
        results.append({
            "month":            future.strftime("%Y-%m"),
            "predicted_units":  round(predicted, 2),
            "lower":            round(max(0, predicted - margin), 2),
            "upper":            round(predicted + margin, 2),
        })
        
    return results


CATEGORIES  = ["Sewing", "Cutting", "Finishing", "Automation", "Embroidery", "Mid-Process", "Spares"]
BRANDS      = ["JUITA", "DUKE", "HIKARI", "VIOS"]

def get_forecast(db: Session, machine_id: str, months: int = 3) -> dict:
    machine = db.query(Machine).filter(Machine.id == machine_id).first()
    if not machine:
        return None
    
    monthly_sales = _get_monthly_sales(db, machine_id)
    model = load_model(machine_id)
    model_version = get_model_version(machine_id)
    
    if model and monthly_sales:
        last = monthly_sales[-1]
        current = date(last["year"], last["month"], 1)
        forecast = []
        
        for i in range(1, months + 1):
            from dateutil.relativedelta import relativedelta
            future = current + relativedelta(months=i)
            features = [future.month, (future.month - 1) // 3 + 1,
                        CATEGORIES.index(machine.category),
                        BRANDS.index(machine.brand),
                        monthly_sales[-1]["qty"],
                        sum(r["qty"] for r in monthly_sales[-3:]) / 3,
                        sum(r["qty"] for r in monthly_sales[-6:]) / len(monthly_sales[-6:])]
            pred, lower, upper = predict_with_model(model, features)
            forecast.append({
                "month": future.strftime("%Y-%m"),
                "predicted_units": round(pred, 2),
                "lower": round(lower, 2),
                "upper": round(upper, 2),
            })
            
    else:
        forecast = _statistical_forecast(monthly_sales, months)
        
    return {
        "machine_id": machine_id,
        "machine_name": machine.name,
        "model_version": model_version,
        "forecast": forecast,
    }