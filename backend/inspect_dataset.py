
import json
import pandas as pd
from pathlib import Path

DATASET_FOLDER = Path(__file__).resolve().parent.parent / "dataset"

print("\n========== TWIGGY GENIE DATASET ==========")

for filename in [
    "restaurants.json",
    "dishes.json",
    "intents.json"
]:
    filepath = DATASET_FOLDER / filename

    print(f"\n========== {filename} ==========")

    with open(filepath, "r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, list):
        print("Total records:", len(data))
        if data:
            print("Columns:", list(data[0].keys()))
            print("Sample record:")
            print(json.dumps(data[0], indent=2, ensure_ascii=False))

    elif isinstance(data, dict):
        print("Keys:", list(data.keys()))
        print(json.dumps(data, indent=2, ensure_ascii=False)[:2000])

for filename in ["restaurants.csv", "dishes.csv"]:
    filepath = DATASET_FOLDER / filename

    print(f"\n========== {filename} ==========")

    df = pd.read_csv(filepath)

    print("Total rows:", len(df))
    print("Columns:", list(df.columns))
    print("\nFirst 3 records:")
    print(df.head(3).to_string(index=False))

print("\n========== INSPECTION COMPLETED ==========")