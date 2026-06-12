from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.schemas import ForecastResponse
from app.services.forecast_service import get_forecast

router = APIRouter()

@router.get("/forecast/{machine_id}", response_model=ForecastResponse)
def forecast_machine(
    machine_id: str,
    months: int = Query(default=3, ge=1, le=12),
    db: Session = Depends(get_db),
):
    result = get_forecast(db, machine_id, months)
    if not result:
        raise HTTPException(status_code=404, detail=f"Machine {machine_id} not found")
    return result