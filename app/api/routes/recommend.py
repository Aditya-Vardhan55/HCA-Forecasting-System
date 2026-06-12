from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.schemas import RestockResponse
from app.services.restock_service import get_restock_recommendations

router = APIRouter()

@router.get("/recommend/restock", response_model=RestockResponse)
def restock_recommendation(db: Session = Depends(get_db)):
    return get_restock_recommendations(db)