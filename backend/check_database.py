
import sqlite3
from pathlib import Path

db_path = Path(__file__).resolve().parent / "twiggy.db"

connection = sqlite3.connect(db_path)
cursor = connection.cursor()

print("\nDATABASE VERIFICATION")

for table in ["restaurants", "dishes"]:
    count = cursor.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]

    print(f"{table}: {count} records")

print("\nSample restaurants:")

rows = cursor.execute("""
SELECT id, name, city, cuisine
FROM restaurants
LIMIT 5
""").fetchall()

for row in rows:
    print(row)

print("\nSample dishes:")

rows = cursor.execute("""
SELECT id, name, veg_type, price
FROM dishes
LIMIT 5
""").fetchall()

for row in rows:
    print(row)

connection.close()
