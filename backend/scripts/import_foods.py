"""Load the checked-in, documented food dataset into local MySQL."""
import csv
import sys
from pathlib import Path

# Add backend directory to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select
from app.database import SessionLocal
from app.models.food import Food

CSV_PATH = Path(__file__).resolve().parents[2] / "data" / "foods.csv"

def value(v):
    if v is None or str(v).strip() == "":
        return None
    try:
        return float(v)
    except ValueError:
        return None

def main():
    db = SessionLocal()
    count = 0
    updated = 0
    try:
        with CSV_PATH.open(newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                food_name = row["food_name"].strip()
                existing = db.scalar(select(Food).where(Food.food_name == food_name))
                text_fields = {
                    "food_name": food_name,
                    "category": row["category"].strip(),
                    "serving_description": row["serving_description"].strip(),
                    "serving_unit": row["serving_unit"].strip(),
                }
                numeric_fields = {
                    k: value(row[k]) for k in row if k not in text_fields
                }
                
                if existing:
                    for k, v in {**text_fields, **numeric_fields}.items():
                        setattr(existing, k, v)
                    updated += 1
                else:
                    new_food = Food(**text_fields, **numeric_fields)
                    db.add(new_food)
                    count += 1
                    
        db.commit()
        print(f"Successfully processed {CSV_PATH.name}: {count} inserted, {updated} updated.")
    finally:
        db.close()

if __name__ == "__main__":
    main()
