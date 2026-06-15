from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db, Machine
from app.core.config import settings
from app.schemas.schemas import HealthResponse
import os

router = APIRouter()

@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)):
    try:
        db_ok = db.query(Machine).count() >= 0
    except Exception:
        db_ok = False
        
    models_loaded = len([
        f for f in os.listdir(settings.MODELS_DIR)
        if f.endswith((".pkl", ".joblib"))
    ]) if os.path.exists(settings.MODELS_DIR) else 0
    
    return HealthResponse(
        status="ok",
        version=settings.APP_VERSION,
        db_connected=db_ok,
        models_loaded=models_loaded,
    )