import random
import numpy as np
import pandas as pd
from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, init_db, Machine, SaleRecord

MACHINES = [
    # id    name                category    brand   price(INR)  base_monthly_sales
    ("M001",  "Automatic Pocket Setter JT-A3",           "Sewing",      "JUITA",  285000,     3),
    ("M002",  "360° Template Sewing Machine JTK-8060A",  "Sewing",      "JUITA",  420000,     2),
    ("M003",  "Compound Feed Lockstitch Machine",        "Sewing",      "HIKARI", 95000,      6),
    ("M004",  "Double Head Elastic Joining Machine",     "Sewing",      "JUITA",  360000,     2),
    ("M005",  "Computerized Embroidery Machine",         "Embroidery",  "JUITA",  520000,     2),
    ("M006",  "Multi-Head Embroidery Machine",           "Embroidery",  "HIKARI", 680000,     1),
    ("M007",  "Straight Knife Cutting Machine",          "Cutting",     "DUKE",   55000,      7),
    ("M008",  "Round Knife Cutting Machine",             "Cutting",     "DUKE",   48000,      5),
    ("M009",  "Band Knife Cutting Machine",              "Cutting",     "VIOS",   125000,     3),
    ("M010",  "Automatic Spreading Machine",             "Cutting",     "VIOS",   310000,     2),
    ("M011",  "Steam Iron Press Machine",                "Finishing",   "HIKARI", 42000,      8),
    ("M012",  "Tunnel Finisher Machine",                 "Finishing",   "DUKE",   185000,     3),
    ("M013",  "Automatic Shirt Folding Machine",         "Finishing",   "JUITA",  240000,     2),
    ("M014",  "Needle Detector Machine",                 "Mid-Process", "HIKARI", 38000,      5),
    ("M015",  "Button Hole Sewing Machine",              "Mid-Process", "DUKE",   72000,      4),
    ("M016",  "Button Attaching Machine",                "Mid-Process", "DUKE",   68000,      4),
    ("M017",  "Automated Pattern Maker",                 "Automation",  "JUITA",  890000,     1),
    ("M018",  "Conveyor Belt System",                    "Automation",  "VIOS",   450000,     1),
    ("M019",  "Spare Parts Kit - JUITA Series",          "Spares",      "JUITA",  12000,      10),
    ("M020",  "Spare Parts Kit - HIKARI Series",         "Spares",      "HIKARI", 9500,       8),
]

REGIONS = ["Delhi", "Mumbai", "Bangalore", "Chennai", "Kolkata", "Surat", "Ludhiana", "Tirupur"]

SEASONAL_MULTIPLIERS = {
    1: 0.8,   # Jan - slow
    2: 1.2,   # Feb - pre-summer orders
    3: 1.3,   # Mar - peak summer prep
    4: 0.9,   # Apr
    5: 0.8,   # May
    6: 0.7,   # Jun - slowest
    7: 0.9,   # Jul
    8: 1.3,   # Aug - pre-festive
    9: 1.4,   # Sep - festive peak
    10: 1.3,  # Oct - Diwali season
    11: 0.9,  # Nov
    12: 0.8,  # Dec
}

def generate_sales_data(start_date: date, end_date: date, seed: int = 42) -> list[dict]:
    random.seed(seed)
    np.random.seed(seed)
    
    records = []
    record_id = 1
    
    current = start_date
    while current <= end_date:
        month = current.month
        seasonality = SEASONAL_MULTIPLIERS[month]
        year_growth = 1.0 + (current.year - start_date.year) * 0.08     # 8% YoY growth
        
        for m in MACHINES:
            machine_id, _, _, _, _, base_sales = m[0], m[1], m[2], m[3], m[4], m[5]
            
            # Expected monthly sales with seasonality + growth
            expected = base_sales * seasonality * year_growth
            # Poisson distribution gives realistic discrete sale counts
            monthly_qty = max(0, np.random.poisson(expected))
            
            days_in_month = (
                (current.replace(month=current.month % 12 + 1, day=1) if current.month < 12
                 else current.replace(year=current.year + 1, month=1, day=1)) - timedelta(days=1)
            ).day
            
            remaining = monthly_qty
            while remaining > 0:
                units = min(remaining, max(1, np.random.poisson(1.5)))
                sale_day = random.randint(1, days_in_month)
                try:
                    sale_date = current.replace(day=sale_day)
                except ValueError:
                    sale_date = current.replace(day=days_in_month)
 
                records.append({
                    "machine_id": machine_id,
                    "quantity":   units,
                    "sale_date":  sale_date,
                    "region":     random.choice(REGIONS),
                })
                record_id += 1
                remaining -= units
 
        # Move to next month
        if current.month == 12:
            current = current.replace(year=current.year + 1, month=1, day=1)
        else:
            current = current.replace(month=current.month + 1, day=1)
 
    return records
 
 
def seed_database():
    print("Initialising database...")
    init_db()
 
    db: Session = SessionLocal()
 
    try:
        # Skip if already seeded
        if db.query(Machine).count() > 0:
            print("Database already seeded. Skipping.")
            return
 
        print("Seeding machines...")
        for m in MACHINES:
            machine = Machine(
                id=m[0], name=m[1], category=m[2],
                brand=m[3], unit_price=m[4],
                stock_qty=random.randint(2, 10)
            )
            db.add(machine)
        db.commit()
 
        print("Generating 3 years of synthetic sales data...")
        start = date(2022, 1, 1)
        end   = date(2024, 12, 31)
        records = generate_sales_data(start, end)
 
        print(f"Inserting {len(records)} sale records...")
        for r in records:
            sale = SaleRecord(**r)
            db.add(sale)
        db.commit()
 
        print(f"Done. {len(records)} records inserted across {len(MACHINES)} machines.")
 
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()
 
 
if __name__ == "__main__":
    seed_database()