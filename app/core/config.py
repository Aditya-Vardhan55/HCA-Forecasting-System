from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    APP_NAME: str = "HCA Forecasting API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    DATABASE_URL: str = "sqlite:///./db/hca.db"
    MODELS_DIR: str = "./models"
    DATA_DIR: str = "./data"
    
    DEFAULT_FORECAST_MONTHS: int = 3
    LOW_STOCK_THRESHOLD: int = 3
    URGENT_STOCK_THRESHOLD: int = 1
    
    class Config:
        env_file = ".env"
    
settings = Settings()