import joblib
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
from app.core.database import SessionLocal, SaleRecord, Machine

CATEGORIES  = ["Sewing", "Cutting", "Finishing", "Automation", "Embroidery", "Mid-Process", "Spares"]
BRANDS      = ["JUITA", "DUKE", "HIKARI", "VIOS"]

def build_training_data(db: Session) -> pd.DataFrame:
    print("Pulling monthly sales from database...")
    
    rows = (
        db.query(
            SaleRecord.machine_id,
            extract("year", SaleRecord.sale_date).label("year"),
            extract("month", SaleRecord.sale_date).label("month"),
            func.sum(SaleRecord.quantity).label("qty"),
        )
        .group_by(SaleRecord.machine_id, "year", "month")
        .order_by(SaleRecord.machine_id, "year", "month")
        .all()
    )
    
    df = pd.DataFrame(rows, columns=["machine_id", "year", "month", "qty"])
    
    # Get machine metadata
    machines = db.query(Machine).all()
    meta = {m.id: {"category": m.category, "brand": m.brand} for m in machines}
    
    # Encode category and brand
    categories  = list(set(m.category for m in machines))
    brands      = list(set(m.brand for m in machines))
    
    df["category_enc"]  = df["machine_id"].map(lambda x: CATEGORIES.index(meta[x]["category"]))
    df["brand_enc"]     = df["machine_id"].map(lambda x: BRANDS.index(meta[x]["brand"]))
    df["quarter"]       = ((df["month"] - 1) // 3 + 1).astype(int)
    
    # Build lag features per machine
    records = []
    for machine_id, group in df.groupby("machine_id"):
        group = group.sort_values(["year", "month"]).reset_index(drop=True)
        qtys = group["qty"].tolist()
        
        for i in range(6, len(group)):
            lag_1           = qtys[i - 1]
            lag_3           = np.mean(qtys[i-3:i])
            rolling_mean    = np.mean(qtys[i-6:i])
            target          = qtys[i]
            
            records.append({
                "month":        group.loc[i, "month"],
                "quarter":      group.loc[i, "quarter"],
                "category_enc": group.loc[i, "category_enc"],
                "brand_enc":    group.loc[i, "brand_enc"],
                "lag_1":        lag_1,
                "lag_3":        lag_3,
                "rolling_mean": rolling_mean,
                "target":       target,
            })
            
    return pd.DataFrame(records)

def train():
    db = SessionLocal()
    try:
        df = build_training_data(db)
        print(f"Training data shape: {df.shape}")
        
        X = df[["month", "quarter", "category_enc", "brand_enc", "lag_1", "lag_3", "rolling_mean"]].values
        y = df["target"]
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        print("Training Random Forest model...")
        model = RandomForestRegressor(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        
        # Evaluate
        preds   = model.predict(X_test)
        mae     = mean_absolute_error(y_test, preds)
        r2      = r2_score(y_test, preds)
        print(f"MAE: {mae:.2f} units")
        print(f"R-Squared: {r2:.3f}")
        
        # Save
        model.version = "random_forest_v1"
        joblib.dump(model, "models/hca_forecast_model.pkl")
        print("Model saved to models/hca_forecast_model.pkl")
        
    finally:
        db.close()
        
        
if __name__ == "__main__":
    train()