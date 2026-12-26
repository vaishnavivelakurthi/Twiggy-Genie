
import json
import sqlite3
from pathlib import Path

# Locate project folders automatically
BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
DATABASE_PATH = Path(__file__).resolve().parent / "twiggy.db"

# Read official JSON files
with open(DATASET_DIR / "restaurants.json", "r", encoding="utf-8") as file:
    restaurants = json.load(file)

with open(DATASET_DIR / "dishes.json", "r", encoding="utf-8") as file:
    dishes = json.load(file)

# Create SQLite database
connection = sqlite3.connect(DATABASE_PATH)
cursor = connection.cursor()

# Enable foreign key validation
cursor.execute("PRAGMA foreign_keys = ON")

# Create restaurants table
cursor.execute("""
CREATE TABLE IF NOT EXISTS restaurants (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT,
    cuisine TEXT,
    description TEXT,
    lat REAL,
    lng REAL,
    rating REAL,
    open_hours TEXT,
    is_open INTEGER,
    price_band INTEGER
)
""")

# Create dishes table
cursor.execute("""
CREATE TABLE IF NOT EXISTS dishes (
    id TEXT PRIMARY KEY,
    restaurant_id TEXT NOT NULL,
    name TEXT NOT NULL,
    veg_type TEXT,
    jain_friendly INTEGER,
    spice_level INTEGER,
    allergens TEXT,
    price REAL,
    prep_minutes INTEGER,
    rating REAL,
    FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(id)
)
""")

# Import restaurants
for restaurant in restaurants:
    cursor.execute("""
    INSERT OR REPLACE INTO restaurants
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        restaurant["id"],
        restaurant["name"],
        restaurant["city"],
        restaurant["cuisine"],
        restaurant["description"],
        restaurant["lat"],
        restaurant["lng"],
        restaurant["rating"],
        restaurant["open_hours"],
        int(restaurant["is_open"]),
        restaurant["price_band"]
    ))

# Import dishes
for dish in dishes:
    cursor.execute("""
    INSERT OR REPLACE INTO dishes
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        dish["id"],
        dish["restaurant_id"],
        dish["name"],
        dish["veg_type"],
        int(dish["jain_friendly"]),
        dish["spice_level"],
        json.dumps(dish["allergens"]),
        dish["price"],
        dish["prep_minutes"],
        dish["rating"]
    ))

# Create indexes for faster searches
cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_restaurant_city
ON restaurants(city)
""")

cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_dish_restaurant
ON dishes(restaurant_id)
""")

cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_dish_veg_type
ON dishes(veg_type)
""")

# Save database
connection.commit()

# Verify imported records
restaurant_count = cursor.execute(
    "SELECT COUNT(*) FROM restaurants"
).fetchone()[0]

dish_count = cursor.execute(
    "SELECT COUNT(*) FROM dishes"
).fetchone()[0]

print("\n================================")
print("TWIGGY GENIE DATABASE IMPORT")
print("================================")
print("Restaurants imported:", restaurant_count)
print("Dishes imported:", dish_count)
print("Database location:", DATABASE_PATH)
print("================================")

connection.close()

print("Dataset import completed successfully!")

import json
import sqlite3
from pathlib import Path

# Locate project folders automatically
BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
DATABASE_PATH = Path(__file__).resolve().parent / "twiggy.db"

# Read official JSON files
with open(DATASET_DIR / "restaurants.json", "r", encoding="utf-8") as file:
    restaurants = json.load(file)

with open(DATASET_DIR / "dishes.json", "r", encoding="utf-8") as file:
    dishes = json.load(file)

# Create SQLite database
connection = sqlite3.connect(DATABASE_PATH)
cursor = connection.cursor()

# Enable foreign key validation
cursor.execute("PRAGMA foreign_keys = ON")

# Create restaurants table
cursor.execute("""
CREATE TABLE IF NOT EXISTS restaurants (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT,
    cuisine TEXT,
    description TEXT,
    lat REAL,
    lng REAL,
    rating REAL,
    open_hours TEXT,
    is_open INTEGER,
    price_band INTEGER
)
""")

# Create dishes table
cursor.execute("""
CREATE TABLE IF NOT EXISTS dishes (
    id TEXT PRIMARY KEY,
    restaurant_id TEXT NOT NULL,
    name TEXT NOT NULL,
    veg_type TEXT,
    jain_friendly INTEGER,
    spice_level INTEGER,
    allergens TEXT,
    price REAL,
    prep_minutes INTEGER,
    rating REAL,
    FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(id)
)
""")

# Import restaurants
for restaurant in restaurants:
    cursor.execute("""
    INSERT OR REPLACE INTO restaurants
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        restaurant["id"],
        restaurant["name"],
        restaurant["city"],
        restaurant["cuisine"],
        restaurant["description"],
        restaurant["lat"],
        restaurant["lng"],
        restaurant["rating"],
        restaurant["open_hours"],
        int(restaurant["is_open"]),
        restaurant["price_band"]
    ))

# Import dishes
for dish in dishes:
    cursor.execute("""
    INSERT OR REPLACE INTO dishes
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        dish["id"],
        dish["restaurant_id"],
        dish["name"],
        dish["veg_type"],
        int(dish["jain_friendly"]),
        dish["spice_level"],
        json.dumps(dish["allergens"]),
        dish["price"],
        dish["prep_minutes"],
        dish["rating"]
    ))

# Create indexes for faster searches
cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_restaurant_city
ON restaurants(city)
""")

cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_dish_restaurant
ON dishes(restaurant_id)
""")

cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_dish_veg_type
ON dishes(veg_type)
""")

# Save database
connection.commit()

# Verify imported records
restaurant_count = cursor.execute(
    "SELECT COUNT(*) FROM restaurants"
).fetchone()[0]

dish_count = cursor.execute(
    "SELECT COUNT(*) FROM dishes"
).fetchone()[0]

print("\n================================")
print("TWIGGY GENIE DATABASE IMPORT")
print("================================")
print("Restaurants imported:", restaurant_count)
print("Dishes imported:", dish_count)
print("Database location:", DATABASE_PATH)
print("================================")

connection.close()

print("Dataset import completed successfully!")

import json
import sqlite3
from pathlib import Path

# Locate project folders automatically
BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
DATABASE_PATH = Path(__file__).resolve().parent / "twiggy.db"

# Read official JSON files
with open(DATASET_DIR / "restaurants.json", "r", encoding="utf-8") as file:
    restaurants = json.load(file)

with open(DATASET_DIR / "dishes.json", "r", encoding="utf-8") as file:
    dishes = json.load(file)

# Create SQLite database
connection = sqlite3.connect(DATABASE_PATH)
cursor = connection.cursor()

# Enable foreign key validation
cursor.execute("PRAGMA foreign_keys = ON")

# Create restaurants table
cursor.execute("""
CREATE TABLE IF NOT EXISTS restaurants (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT,
    cuisine TEXT,
    description TEXT,
    lat REAL,
    lng REAL,
    rating REAL,
    open_hours TEXT,
    is_open INTEGER,
    price_band INTEGER
)
""")

# Create dishes table
cursor.execute("""
CREATE TABLE IF NOT EXISTS dishes (
    id TEXT PRIMARY KEY,
    restaurant_id TEXT NOT NULL,
    name TEXT NOT NULL,
    veg_type TEXT,
    jain_friendly INTEGER,
    spice_level INTEGER,
    allergens TEXT,
    price REAL,
    prep_minutes INTEGER,
    rating REAL,
    FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(id)
)
""")

# Import restaurants
for restaurant in restaurants:
    cursor.execute("""
    INSERT OR REPLACE INTO restaurants
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        restaurant["id"],
        restaurant["name"],
        restaurant["city"],
        restaurant["cuisine"],
        restaurant["description"],
        restaurant["lat"],
        restaurant["lng"],
        restaurant["rating"],
        restaurant["open_hours"],
        int(restaurant["is_open"]),
        restaurant["price_band"]
    ))

# Import dishes
for dish in dishes:
    cursor.execute("""
    INSERT OR REPLACE INTO dishes
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        dish["id"],
        dish["restaurant_id"],
        dish["name"],
        dish["veg_type"],
        int(dish["jain_friendly"]),
        dish["spice_level"],
        json.dumps(dish["allergens"]),
        dish["price"],
        dish["prep_minutes"],
        dish["rating"]
    ))

# Create indexes for faster searches
cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_restaurant_city
ON restaurants(city)
""")

cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_dish_restaurant
ON dishes(restaurant_id)
""")

cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_dish_veg_type
ON dishes(veg_type)
""")

# Save database
connection.commit()

# Verify imported records
restaurant_count = cursor.execute(
    "SELECT COUNT(*) FROM restaurants"
).fetchone()[0]

dish_count = cursor.execute(
    "SELECT COUNT(*) FROM dishes"
).fetchone()[0]

print("\n================================")
print("TWIGGY GENIE DATABASE IMPORT")
print("================================")
print("Restaurants imported:", restaurant_count)
print("Dishes imported:", dish_count)
print("Database location:", DATABASE_PATH)
print("================================")

connection.close()

print("Dataset import completed successfully!")

import json
import sqlite3
from pathlib import Path

# Locate project folders automatically
BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
DATABASE_PATH = Path(__file__).resolve().parent / "twiggy.db"

# Read official JSON files
with open(DATASET_DIR / "restaurants.json", "r", encoding="utf-8") as file:
    restaurants = json.load(file)

with open(DATASET_DIR / "dishes.json", "r", encoding="utf-8") as file:
    dishes = json.load(file)

# Create SQLite database
connection = sqlite3.connect(DATABASE_PATH)
cursor = connection.cursor()

# Enable foreign key validation
cursor.execute("PRAGMA foreign_keys = ON")

# Create restaurants table
cursor.execute("""
CREATE TABLE IF NOT EXISTS restaurants (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT,
    cuisine TEXT,
    description TEXT,
    lat REAL,
    lng REAL,
    rating REAL,
    open_hours TEXT,
    is_open INTEGER,
    price_band INTEGER
)
""")

# Create dishes table
cursor.execute("""
CREATE TABLE IF NOT EXISTS dishes (
    id TEXT PRIMARY KEY,
    restaurant_id TEXT NOT NULL,
    name TEXT NOT NULL,
    veg_type TEXT,
    jain_friendly INTEGER,
    spice_level INTEGER,
    allergens TEXT,
    price REAL,
    prep_minutes INTEGER,
    rating REAL,
    FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(id)
)
""")

# Import restaurants
for restaurant in restaurants:
    cursor.execute("""
    INSERT OR REPLACE INTO restaurants
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        restaurant["id"],
        restaurant["name"],
        restaurant["city"],
        restaurant["cuisine"],
        restaurant["description"],
        restaurant["lat"],
        restaurant["lng"],
        restaurant["rating"],
        restaurant["open_hours"],
        int(restaurant["is_open"]),
        restaurant["price_band"]
    ))

# Import dishes
for dish in dishes:
    cursor.execute("""
    INSERT OR REPLACE INTO dishes
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        dish["id"],
        dish["restaurant_id"],
        dish["name"],
        dish["veg_type"],
        int(dish["jain_friendly"]),
        dish["spice_level"],
        json.dumps(dish["allergens"]),
        dish["price"],
        dish["prep_minutes"],
        dish["rating"]
    ))

# Create indexes for faster searches
cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_restaurant_city
ON restaurants(city)
""")

cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_dish_restaurant
ON dishes(restaurant_id)
""")

cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_dish_veg_type
ON dishes(veg_type)
""")

# Save database
connection.commit()

# Verify imported records
restaurant_count = cursor.execute(
    "SELECT COUNT(*) FROM restaurants"
).fetchone()[0]

dish_count = cursor.execute(
    "SELECT COUNT(*) FROM dishes"
).fetchone()[0]

print("\n================================")
print("TWIGGY GENIE DATABASE IMPORT")
print("================================")
print("Restaurants imported:", restaurant_count)
print("Dishes imported:", dish_count)
print("Database location:", DATABASE_PATH)
print("================================")

connection.close()

print("Dataset import completed successfully!")

import json
import sqlite3
from pathlib import Path

# Locate project folders automatically
BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
DATABASE_PATH = Path(__file__).resolve().parent / "twiggy.db"

# Read official JSON files
with open(DATASET_DIR / "restaurants.json", "r", encoding="utf-8") as file:
    restaurants = json.load(file)

with open(DATASET_DIR / "dishes.json", "r", encoding="utf-8") as file:
    dishes = json.load(file)

# Create SQLite database
connection = sqlite3.connect(DATABASE_PATH)
cursor = connection.cursor()

# Enable foreign key validation
cursor.execute("PRAGMA foreign_keys = ON")

# Create restaurants table
cursor.execute("""
CREATE TABLE IF NOT EXISTS restaurants (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT,
    cuisine TEXT,
    description TEXT,
    lat REAL,
    lng REAL,
    rating REAL,
    open_hours TEXT,
    is_open INTEGER,
    price_band INTEGER
)
""")

# Create dishes table
cursor.execute("""
CREATE TABLE IF NOT EXISTS dishes (
    id TEXT PRIMARY KEY,
    restaurant_id TEXT NOT NULL,
    name TEXT NOT NULL,
    veg_type TEXT,
    jain_friendly INTEGER,
    spice_level INTEGER,
    allergens TEXT,
    price REAL,
    prep_minutes INTEGER,
    rating REAL,
    FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(id)
)
""")

# Import restaurants
for restaurant in restaurants:
    cursor.execute("""
    INSERT OR REPLACE INTO restaurants
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        restaurant["id"],
        restaurant["name"],
        restaurant["city"],
        restaurant["cuisine"],
        restaurant["description"],
        restaurant["lat"],
        restaurant["lng"],
        restaurant["rating"],
        restaurant["open_hours"],
        int(restaurant["is_open"]),
        restaurant["price_band"]
    ))

# Import dishes
for dish in dishes:
    cursor.execute("""
    INSERT OR REPLACE INTO dishes
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        dish["id"],
        dish["restaurant_id"],
        dish["name"],
        dish["veg_type"],
        int(dish["jain_friendly"]),
        dish["spice_level"],
        json.dumps(dish["allergens"]),
        dish["price"],
        dish["prep_minutes"],
        dish["rating"]
    ))

# Create indexes for faster searches
cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_restaurant_city
ON restaurants(city)
""")

cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_dish_restaurant
ON dishes(restaurant_id)
""")

cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_dish_veg_type
ON dishes(veg_type)
""")

# Save database
connection.commit()

# Verify imported records
restaurant_count = cursor.execute(
    "SELECT COUNT(*) FROM restaurants"
).fetchone()[0]

dish_count = cursor.execute(
    "SELECT COUNT(*) FROM dishes"
).fetchone()[0]

print("\n================================")
print("TWIGGY GENIE DATABASE IMPORT")
print("================================")
print("Restaurants imported:", restaurant_count)
print("Dishes imported:", dish_count)
print("Database location:", DATABASE_PATH)
print("================================")

connection.close()

print("Dataset import completed successfully!")

import json
import sqlite3
from pathlib import Path

# Locate project folders automatically
BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
DATABASE_PATH = Path(__file__).resolve().parent / "twiggy.db"

# Read official JSON files
with open(DATASET_DIR / "restaurants.json", "r", encoding="utf-8") as file:
    restaurants = json.load(file)

with open(DATASET_DIR / "dishes.json", "r", encoding="utf-8") as file:
    dishes = json.load(file)

# Create SQLite database
connection = sqlite3.connect(DATABASE_PATH)
cursor = connection.cursor()

# Enable foreign key validation
cursor.execute("PRAGMA foreign_keys = ON")

# Create restaurants table
cursor.execute("""
CREATE TABLE IF NOT EXISTS restaurants (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT,
    cuisine TEXT,
    description TEXT,
    lat REAL,
    lng REAL,
    rating REAL,
    open_hours TEXT,
    is_open INTEGER,
    price_band INTEGER
)
""")

# Create dishes table
cursor.execute("""
CREATE TABLE IF NOT EXISTS dishes (
    id TEXT PRIMARY KEY,
    restaurant_id TEXT NOT NULL,
    name TEXT NOT NULL,
    veg_type TEXT,
    jain_friendly INTEGER,
    spice_level INTEGER,
    allergens TEXT,
    price REAL,
    prep_minutes INTEGER,
    rating REAL,
    FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(id)
)
""")

# Import restaurants
for restaurant in restaurants:
    cursor.execute("""
    INSERT OR REPLACE INTO restaurants
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        restaurant["id"],
        restaurant["name"],
        restaurant["city"],
        restaurant["cuisine"],
        restaurant["description"],
        restaurant["lat"],
        restaurant["lng"],
        restaurant["rating"],
        restaurant["open_hours"],
        int(restaurant["is_open"]),
        restaurant["price_band"]
    ))

# Import dishes
for dish in dishes:
    cursor.execute("""
    INSERT OR REPLACE INTO dishes
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        dish["id"],
        dish["restaurant_id"],
        dish["name"],
        dish["veg_type"],
        int(dish["jain_friendly"]),
        dish["spice_level"],
        json.dumps(dish["allergens"]),
        dish["price"],
        dish["prep_minutes"],
        dish["rating"]
    ))

# Create indexes for faster searches
cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_restaurant_city
ON restaurants(city)
""")

cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_dish_restaurant
ON dishes(restaurant_id)
""")

cursor.execute("""
CREATE INDEX IF NOT EXISTS idx_dish_veg_type
ON dishes(veg_type)
""")

# Save database
connection.commit()

# Verify imported records
restaurant_count = cursor.execute(
    "SELECT COUNT(*) FROM restaurants"
).fetchone()[0]

dish_count = cursor.execute(
    "SELECT COUNT(*) FROM dishes"
).fetchone()[0]

print("\n================================")
print("TWIGGY GENIE DATABASE IMPORT")
print("================================")
print("Restaurants imported:", restaurant_count)
print("Dishes imported:", dish_count)
print("Database location:", DATABASE_PATH)
print("================================")

connection.close()

print("Dataset import completed successfully!")
