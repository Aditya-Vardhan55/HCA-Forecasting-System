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
    total_machines:     int
    total_revenue:      float
    total_units_sold:   int
    machines:           list[MachineSchema]
    
class ForecastPoint(BaseModel):
    month:              str
    predicted_units:    float
    lower:              float
    upper:              float
    
class ForecastResponse(BaseModel):
    machine_id:     str
    machine_name:   str
    model_version:  str
    forecast:       list[ForecastPoint]
    
class RestockRecommendation(BaseModel):
    machine_id:                     str
    machine_name:                   str
    category:                       str
    brand:                          str
    current_stock:                  str
    predicted_demand_next_month:    float
    restock_qty:                    int
    priority:                       str
    
class RestockResponse(BaseModel):
    total_recommendations:  int
    urgent_count:           int
    recommendations:        list[RestockRecommendation]
    
class HealthResponse(BaseModel):
    status:         str
    version:        str
    db_connected:   bool
    models_loaded:  int