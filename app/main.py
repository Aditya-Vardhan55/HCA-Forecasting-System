from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.core.config import settings
from app.core.data_generator import seed_database
from app.api.routes import health, inventory, forecast, recommend

@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_database()
    yield
    

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Forecasting and inventory management system for Hari Chand Anand & Co.",
    lifespan=lifespan,
)

# Routes
app.include_router(health.router, prefix="/api", tags=["Health"])
app.include_router(inventory.router, prefix="/api", tags=["Inventory"])
app.include_router(forecast.router, prefix="/api", tags=["Forecast"])
app.include_router(recommend.router, prefix="/api", tags=["Recommendations"])

@app.get("/")
def root():
    return {
        "project": "HCA Forecasting System",
        "client": "Hari Chand Anand & Co.",
        "docs": "/docs",
        "version": settings.APP_VERSION,
    }