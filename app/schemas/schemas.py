from pydantic import BaseModel
from typing import Optional

class MachineSchema(BaseModel):
    machine_id:     str
    name:           str
    category:       str
    brand:          str
    unit_price:     float
    stock_qty:      int
    total_sold:     int
    revenue_inr:    int
    velocity:       str
    
class InventorySummaryResponse(BaseModel):
    total_machines: int
    total_revenue:  float
    total_units_sold: int
    machines:       list[MachineSchema]
    
class ForecastingPoint(BaseModel):
    month: str
    predicted_units: float
    lower: float
    upper: float