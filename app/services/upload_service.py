"""
Upload Service - handles HCA real data file ingestion.
Reads uploaded Excel/CSV, detects columns, validates against schema,
flags unmappable rows instead of silently corrupting data.
"""

import pandas as pd
from io import BytesIO
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.database import Machine, SaleRecord

# Fields our system requires
REQUIRED_FIELDS = ["machine_name", "quantity", "sale_date"]
OPTIONAL_FIELDS = ["region"]

def read_uploaded_file(file_bytes: bytes, filename: str) -> pd.DataFrame:
    """Reads CSV or Excel into a Dataframe. Raises on unsupported format."""
    if filename.endswith(".csv"):
        return pd.read_csv(BytesIO(file_bytes))
    elif filename.endswith((".xlsx", ".xls")):
        return pd.read_excel(BytesIO(file_bytes))
    else:
        raise ValueError("Unsupported file format. Use CSV or Excel.")
    

def get_columns(df: pd.DataFrame) -> list[str]:
    return list(df.columns)


def suggest_mapping_basic(columns: list[str]) -> dict:
    """
    Simple keyword-based suggestion (non-AI fallback).
    Returns best guess mapping
    """
    suggestions = {field: None for field in REQUIRED_FIELDS + OPTIONAL_FIELDS}
    
    keyword_map = {
        "machine_name": ["machine", "product", "item", "name"],
        "quantity":     ["qty", "quantity", "units", "sold"],
        "sale_data":    ["date", "sale date", "invoice date"],
        "region":       ["region", "city", "location", "state"],
    }
    
    for field, keywords in keyword_map.items():
        for col in columns:
            if any(kw in col.lower() for kw in keywords):
                suggestions[field] = col
                break
            
    return suggestions


def check_required_mapping(mapping: dict) -> list[str]:
    """Returns list of missing required fields. Empty list = all good."""
    missing = [field for field in REQUIRED_FIELDS if not mapping.get(field)]
    return missing


def validate_and_prepare(
    db: Session,
    df: pd.DataFrame,
    mapping: dict
) -> dict:
    """
    Validates row against mapping. Returns:
    { valid_rows: [...], rejected_rows: [{row, reason}], summary: {...} }
    """
    known_machines = {m.name.strip().lower(): m.id for m in db.query(Machine).all()}
    
    valid_rows = []
    rejected_rows = []
    
    for idx, row in df.iterrows():
        try:
            machine_name    = str(row[mapping["machine_name"]]).strip()
            quantity        = row[mapping["quantity"]]
            sale_date       = row[mapping["sale_date"]]
            region          = row[mapping["region"]] if mapping.get("region") else None
            
            # Reject if machine not in out catalogue
            machine_id = known_machines.get(machine_name.lower())
            if not machine_id:
                rejected_rows.append({
                    "row": idx + 1,
                    "reason": f"Unknown machine: '{machine_name}'"
                })
                continue
            
            # Validate quantity is a number
            quantity = int(quantity)
            if quantity <= 0:
                rejected_rows.append({
                    "row": idx + 1,
                    "reason": f"Invalid quantity: {quantity}"
                })
                continue
            
            # Validate date
            sale_date = pd.to_datetime(sale_date).date()
            
            valid_rows.append({
                "machine_id":   machine_id,
                "quantity":     quantity,
                "sale_date":    sale_date,
                "region":       region,
                "is_synthetic": False,
            })
            
        except Exception as e:
            rejected_rows.append({
                "row": idx + 1,
                "reason": f"Parse error: {str(e)}"
            })
            
    return {
        "valid_rows":       valid_rows,
        "rejected_rows":    rejected_rows,
        "summary": {
            "total_rows":       len(df),
            "valid_count":      len(valid_rows),
            "rejected_count":   len(rejected_rows),
        }
    }
    
    
def import_valid_rows(db: Session, valid_rows: list[dict]) -> int:
    """Inserts validated rows into sale_records. Returns count inserted."""
    for row in valid_rows:
        record = SaleRecord(**row)
        db.add(record)
    db.commit()
    return len(valid_rows)
        

def clear_synthetic_data(db: Session) -> int:
    """Remove only synthetic sale records. Real data stays untouched."""
    deleted = db.query(SaleRecord).filter(SaleRecord.is_synthetic == True).delete()
    db.commit()
    return deleted
