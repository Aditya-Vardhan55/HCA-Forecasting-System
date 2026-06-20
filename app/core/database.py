from sqlalchemy import create_engine, Column, Integer, String, Float, Date, DateTime, ForeignKey, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False}  # SQLite specific
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ── Models ────────────────────────────────────────────────────────────────────

class Machine(Base):
    __tablename__ = "machines"

    id         = Column(String, primary_key=True, index=True)  # e.g. M001
    name       = Column(String, nullable=False)
    category   = Column(String, nullable=False)                # Sewing, Cutting, etc.
    brand      = Column(String, nullable=False)                # JUITA, DUKE, etc.
    unit_price = Column(Float, nullable=False)
    stock_qty  = Column(Integer, default=0)

    sale_records = relationship("SaleRecord", back_populates="machine")
    predictions  = relationship("Prediction", back_populates="machine")


class SaleRecord(Base):
    __tablename__ = "sale_records"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    machine_id = Column(String, ForeignKey("machines.id"), nullable=False)
    quantity   = Column(Integer, nullable=False)
    sale_date  = Column(Date, nullable=False)
    region     = Column(String, nullable=True)
    is_synthetic = Column(Boolean, default=True)

    machine = relationship("Machine", back_populates="sale_records")


class Prediction(Base):
    __tablename__ = "predictions"

    id               = Column(Integer, primary_key=True, autoincrement=True)
    machine_id       = Column(String, ForeignKey("machines.id"), nullable=False)
    forecast_month   = Column(String, nullable=False)          # "2024-07"
    predicted_units  = Column(Float, nullable=False)
    lower_bound      = Column(Float, nullable=True)
    upper_bound      = Column(Float, nullable=True)
    model_version    = Column(String, default="statistical_fallback")
    created_at       = Column(DateTime, default=datetime.utcnow)

    machine = relationship("Machine", back_populates="predictions")

class LLMCache(Base):
    __tablename__ = "llm_cache"
    
    id          = Column(Integer, primary_key=True, autoincrement=True)
    cache_key   = Column(String, unique=True, nullable=False)
    summary     = Column(String, nullable=False)
    created_at  = Column(DateTime, default=datetime.utcnow)

# ── Helpers ───────────────────────────────────────────────────────────────────

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)