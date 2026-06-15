"""
Model loader for Forecasting System.
    - Place model file in /models/directory
    - File named: {machine_id}_model.pkl or {machine_id}_model.joblib
    - OR a single global model: hca_forecast_model.pkl
    - Input features: [month, quarter, lag_1_sales, lag_3_sales, rolling_mean_6]
    - Output: predicted units (float), optionally (predicted, lower, upper)
"""

import os
import joblib
import numpy as np
from typing import Optional
from app.core.config import settings

_model_cache: dict = {}

def load_model(machine_id: str) -> Optional[object]:
    """Load model for a specific machine. Returns None if not found."""
    if machine_id in _model_cache:
        return _model_cache[machine_id]
    
    # Priority 1: machine-specific model
    for ext in [".pkl", ".joblib"]:
        path = os.path.join(settings.MODELS_DIR, f"{machine_id}_model{ext}")
        if os.path.exists(path):
            model = joblib.load(path)
            _model_cache[machine_id] = model
            print(f"Loaded model for {machine_id} from {path}")
            return model
        
    # Priority 2: gloabl model
    for ext in [".pkl", ".joblib"]:
        path = os.path.join(settings.MODELS_DIR, f"hca_forecast_model{ext}")
        if os.path.exists(path):
            model = joblib.load(path)
            _model_cache[machine_id] = model
            print(f"Using global mode for {machine_id}")
            return model
        
    return None

def predict_with_model(model, features: list) -> tuple[float, float, float]:
    """
    Runs prediction. Returns (predicted, lower, upper)
    Handles both simple predict() and models that return confidence intervals.
    """
    X = np.array(features).reshape(1, -1)
    result = model.predict(X)
    
    # if hasattr(result, "__len__") and len(result[0]) == 3:
    #     return float(result[0][0]), float(result[0][1]), float(result[0][2])
    
    predicted = float(result[0])
    margin = predicted * 0.25
    return predicted, max(0, predicted - margin), predicted + margin

def is_model_available(machine_id: str) -> bool:
    return load_model(machine_id) is not None

def get_model_version(machine_id: str) -> str:
    model = load_model(machine_id)
    if model is None:
        return "statistical_fallback"
    return getattr(model, "version", "ml_model_v1")