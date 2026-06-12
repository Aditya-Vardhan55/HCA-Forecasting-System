from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.schemas import InventorySummaryResponse
from app.services.inventory_service import get_inventory_summary

router = APIRouter()

@router.get("/inventory/summary", response_model=InventorySummaryResponse)
def inventory_summary(db: Session = Depends(get_db)):
    return get_inventory_summary(db)