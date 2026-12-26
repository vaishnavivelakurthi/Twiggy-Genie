import sqlite3
import json
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query, Body, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timedelta, timezone
import hashlib
import secrets
import uuid

# Database location
BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "twiggy.db"

# FastAPI application
app = FastAPI(
    title="Twiggy Genie Commerce API",
    description="Restaurant and food ordering API using official competition data",
    version="1.0.0"
)


# Database connection
def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


# ==========================================
# AUTHENTICATION AND USER PROFILES
# ==========================================

bearer_scheme = HTTPBearer(auto_error=False)


def create_auth_tables():
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            password_salt TEXT,
            password_hash TEXT,
            diet TEXT NOT NULL DEFAULT 'veg',
            allergens TEXT NOT NULL DEFAULT '[]',
            city TEXT NOT NULL DEFAULT '',
            address TEXT NOT NULL DEFAULT '',
            budget REAL NOT NULL DEFAULT 500,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS auth_tokens (
            token_hash TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
    """)
    conn.commit()
    conn.close()


def hash_password(password: str, salt_hex: str | None = None):
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, 310000
    )
    return salt.hex(), digest.hex()


def issue_token(user_id: str):
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=30)
    conn = get_connection()
    conn.execute(
        "INSERT INTO auth_tokens(token_hash,user_id,expires_at,created_at) VALUES(?,?,?,?)",
        (hashlib.sha256(token.encode()).hexdigest(), user_id,
         expires.isoformat(), now.isoformat())
    )
    conn.commit()
    conn.close()
    return token, expires.isoformat()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Bearer token required")
    token_hash = hashlib.sha256(credentials.credentials.encode()).hexdigest()
    conn = get_connection()
    row = conn.execute("""
        SELECT user_id, expires_at FROM auth_tokens WHERE token_hash = ?
    """, (token_hash,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid bearer token")
    if datetime.now(timezone.utc) >= datetime.fromisoformat(row["expires_at"]):
        raise HTTPException(status_code=401, detail="Bearer token expired")
    return row["user_id"]


def get_user_profile(user_id: str):
    conn = get_connection()
    row = conn.execute("""
        SELECT user_id,email,diet,allergens,city,address,budget
        FROM users WHERE user_id = ?
    """, (user_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=401, detail="User profile not found")
    profile = dict(row)
    profile["allergens"] = json.loads(profile["allergens"] or "[]")
    return profile


def check_dish_against_profile(dish, profile):
    diet = profile["diet"].lower()
    veg_type = str(dish["veg_type"]).lower()
    if diet == "veg" and veg_type != "veg":
        raise HTTPException(status_code=403, detail="Diet guardrail: only vegetarian dishes are allowed")
    if diet == "jain" and (veg_type != "veg" or not bool(dish["jain_friendly"])):
        raise HTTPException(status_code=403, detail="Diet guardrail: this dish is not Jain-friendly")
    if diet == "eggetarian" and veg_type not in ("veg", "egg", "eggetarian"):
        raise HTTPException(status_code=403, detail="Diet guardrail: this dish is not allowed for your diet")
    if diet == "nonveg" and veg_type not in ("veg", "nonveg", "egg", "eggetarian"):
        raise HTTPException(status_code=403, detail="Diet guardrail: dish type is not allowed")
    try:
        allergens = json.loads(dish["allergens"] or "[]") if isinstance(dish["allergens"], str) else dish["allergens"]
    except (ValueError, TypeError):
        allergens = []
    blocked = {str(a).strip().lower() for a in profile["allergens"]}
    found = blocked.intersection(str(a).strip().lower() for a in allergens)
    if found:
        raise HTTPException(status_code=403, detail="Allergen guardrail: dish contains a blocked allergen")


create_auth_tables()


@app.post("/api/auth/signup")
def signup(payload: dict = Body(...)):
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    diet = str(payload.get("diet", "veg")).lower()
    allergens = payload.get("allergens", [])
    city = str(payload.get("city", "")).strip()
    address = str(payload.get("address", "")).strip()
    budget = payload.get("budget", 500)

    if "@" not in email or len(email) > 254:
        raise HTTPException(status_code=400, detail="Enter a valid email address")
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    if diet not in ("veg", "jain", "eggetarian", "nonveg"):
        raise HTTPException(status_code=400, detail="Diet must be veg, jain, eggetarian or nonveg")
    if not isinstance(allergens, list) or not all(isinstance(x, str) for x in allergens):
        raise HTTPException(status_code=400, detail="allergens must be a list of strings")
    if isinstance(budget, bool) or not isinstance(budget, (int, float)) or budget <= 0:
        raise HTTPException(status_code=400, detail="budget must be a positive number")

    user_id = "USR-" + uuid.uuid4().hex[:12].upper()
    salt, password_hash = hash_password(password)
    now = datetime.now(timezone.utc).isoformat()
    conn = get_connection()
    try:
        conn.execute("""
            INSERT INTO users(user_id,email,password_salt,password_hash,diet,allergens,city,address,budget,created_at)
            VALUES(?,?,?,?,?,?,?,?,?,?)
        """, (user_id,email,salt,password_hash,diet,json.dumps(allergens),city,address,float(budget),now))
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    finally:
        conn.close()
    token, expires = issue_token(user_id)
    return {"message":"Account created successfully","user_id":user_id,
            "access_token":token,"token_type":"bearer","expires_at":expires,
            "profile":get_user_profile(user_id)}


@app.post("/api/auth/login")
def login(payload: dict = Body(...)):
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    if not user or not user["password_salt"] or not user["password_hash"]:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    _, candidate = hash_password(password, user["password_salt"])
    if not secrets.compare_digest(candidate, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token, expires = issue_token(user["user_id"])
    return {"message":"Login successful","user_id":user["user_id"],
            "access_token":token,"token_type":"bearer","expires_at":expires,
            "profile":get_user_profile(user["user_id"])}


@app.get("/api/profile")
def read_profile(user_id: str = Depends(get_current_user)):
    return get_user_profile(user_id)


@app.put("/api/profile")
def update_profile(payload: dict = Body(...), user_id: str = Depends(get_current_user)):
    current = get_user_profile(user_id)
    diet = str(payload.get("diet", current["diet"])).lower()
    allergens = payload.get("allergens", current["allergens"])
    city = str(payload.get("city", current["city"])).strip()
    address = str(payload.get("address", current["address"])).strip()
    budget = payload.get("budget", current["budget"])
    if diet not in ("veg", "jain", "eggetarian", "nonveg"):
        raise HTTPException(status_code=400, detail="Invalid diet")
    if not isinstance(allergens, list) or not all(isinstance(x, str) for x in allergens):
        raise HTTPException(status_code=400, detail="allergens must be a list of strings")
    if isinstance(budget, bool) or not isinstance(budget, (int,float)) or budget <= 0:
        raise HTTPException(status_code=400, detail="budget must be positive")
    conn = get_connection()
    conn.execute("UPDATE users SET diet=?,allergens=?,city=?,address=?,budget=? WHERE user_id=?",
                 (diet,json.dumps(allergens),city,address,float(budget),user_id))
    conn.commit()
    conn.close()
    return {"message":"Profile updated","profile":get_user_profile(user_id)}


@app.post("/api/eval/token")
def evaluation_token(profile: dict = Body(...)):
    # Competition evaluation endpoint: creates an isolated evaluation user and token.
    diet = str(profile.get("diet", "veg")).lower()
    allergens = profile.get("allergens", [])
    city = str(profile.get("city", "")).strip()
    budget = profile.get("budget", 500)
    if diet not in ("veg", "jain", "eggetarian", "nonveg"):
        raise HTTPException(status_code=400, detail="Invalid diet")
    if not isinstance(allergens, list) or not all(isinstance(x, str) for x in allergens):
        raise HTTPException(status_code=400, detail="allergens must be a list of strings")
    if isinstance(budget, bool) or not isinstance(budget,(int,float)) or budget <= 0:
        raise HTTPException(status_code=400, detail="budget must be positive")
    user_id = "EVAL-" + uuid.uuid4().hex[:12].upper()
    now = datetime.now(timezone.utc).isoformat()
    conn = get_connection()
    conn.execute("""
        INSERT INTO users(user_id,email,diet,allergens,city,budget,created_at)
        VALUES(?,?,?,?,?,?,?)
    """, (user_id, user_id.lower()+"@eval.local", diet, json.dumps(allergens), city, float(budget), now))
    conn.commit()
    conn.close()
    token, expires = issue_token(user_id)
    return {"user_id":user_id,"access_token":token,"token_type":"bearer",
            "expires_at":expires,"profile":get_user_profile(user_id)}


# Home endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie!",
        "status": "Commerce API is running"
    }


# Health check
@app.get("/health")
def health():
    return {
        "status": "success",
        "database": DATABASE_PATH.exists()
    }


# 1. Search restaurants
@app.get("/api/restaurants")
def search_restaurants(
    city: str = "",
    cuisine: str = "",
    min_rating: float = Query(default=0, ge=0, le=5),
    open_only: bool = True
):
    connection = get_connection()

    try:
        sql = "SELECT * FROM restaurants WHERE rating >= ?"
        params = [min_rating]

        if city:
            sql += " AND LOWER(city) = LOWER(?)"
            params.append(city)

        if cuisine:
            sql += " AND LOWER(cuisine) LIKE LOWER(?)"
            params.append(f"%{cuisine}%")

        if open_only:
            sql += " AND is_open = 1"

        sql += " ORDER BY rating DESC"

        rows = connection.execute(sql, params).fetchall()

        return {
            "count": len(rows),
            "restaurants": [dict(row) for row in rows]
        }

    finally:
        connection.close()


# 2. Get restaurant details
@app.get("/api/restaurants/{restaurant_id}")
def restaurant_details(restaurant_id: str):
    connection = get_connection()

    try:
        row = connection.execute(
            "SELECT * FROM restaurants WHERE id = ?",
            (restaurant_id,)
        ).fetchone()

        if not row:
            raise HTTPException(404, "Restaurant not found")

        return dict(row)

    finally:
        connection.close()


# 3. Get restaurant menu with filters
@app.get("/api/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    veg_type: str = "",
    jain_only: bool = False,
    max_price: float = Query(default=100000, ge=0),
    exclude_allergens: str = ""
):
    if veg_type and veg_type.lower() not in [
        "veg", "nonveg", "eggetarian"
    ]:
        raise HTTPException(400, "Invalid veg_type")

    connection = get_connection()

    try:
        restaurant = connection.execute(
            "SELECT id, name, city, is_open FROM restaurants WHERE id = ?",
            (restaurant_id,)
        ).fetchone()

        if not restaurant:
            raise HTTPException(404, "Restaurant not found")

        sql = """
            SELECT * FROM dishes
            WHERE restaurant_id = ?
            AND price <= ?
        """

        params = [restaurant_id, max_price]

        if veg_type:
            sql += " AND LOWER(veg_type) = LOWER(?)"
            params.append(veg_type)

        if jain_only:
            sql += " AND jain_friendly = 1"

        sql += " ORDER BY rating DESC"

        rows = connection.execute(sql, params).fetchall()

        # Exclude dishes containing user's allergens
        blocked_allergens = {
            item.strip().lower()
            for item in exclude_allergens.split(",")
            if item.strip()
        }

        menu = []

        for row in rows:
            dish = dict(row)

            try:
                allergens = json.loads(dish["allergens"] or "[]")
            except (ValueError, TypeError):
                allergens = []

            if blocked_allergens.intersection(
                str(item).lower() for item in allergens
            ):
                continue

            dish["allergens"] = allergens
            dish["jain_friendly"] = bool(dish["jain_friendly"])

            menu.append(dish)

        return {
            "restaurant": dict(restaurant),
            "count": len(menu),
            "menu": menu
        }

    finally:
        connection.close()




# 4. Search dishes across restaurants
@app.get("/api/dishes/search")
def search_dishes(
    dish_name: str = "",
    city: str = "",
    veg_type: str = "",
    max_price: float = Query(default=100000, ge=0),
    jain_only: bool = False
):
    connection = get_connection()

    try:
        sql = """
    SELECT
        d.*,
        r.name AS restaurant_name,
        r.city AS restaurant_city,
        r.rating AS restaurant_rating,
        r.is_open AS restaurant_is_open,
        r.cuisine AS restaurant_cuisine
    FROM dishes d
    JOIN restaurants r
        ON d.restaurant_id = r.id
    WHERE d.price <= ?
"""

        params = [max_price]

        if dish_name:
            sql += " AND LOWER(d.name) LIKE LOWER(?)"
            params.append(f"%{dish_name.strip()}%")

        if city:
            sql += " AND LOWER(r.city) = LOWER(?)"
            params.append(city)

        if veg_type:
            sql += " AND LOWER(d.veg_type) = LOWER(?)"
            params.append(veg_type)

        if jain_only:
            sql += " AND d.jain_friendly = 1"

        sql += " ORDER BY d.rating DESC"

        rows = connection.execute(sql, params).fetchall()

        results = []

        for row in rows:
            dish = dict(row)
            dish["allergens"] = json.loads(dish["allergens"] or "[]")
            dish["jain_friendly"] = bool(dish["jain_friendly"])
            results.append(dish)

        return {
            "count": len(results),
            "dishes": results
        }

    finally:
        connection.close()


# ==========================================
# STEP 6: SHOPPING CART API
# ==========================================

import json


# Create the cart table in SQLite
def create_cart_table():
    conn = sqlite3.connect(DATABASE_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            dish_id TEXT NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            UNIQUE(user_id, dish_id)
        )
    """)

    conn.commit()
    conn.close()


create_cart_table()


# Helper function: get a user's cart
def get_cart_data(user_id):
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    rows = conn.execute("""
        SELECT
            d.id AS dish_id,
            d.name AS dish_name,
            d.price,
            d.veg_type,
            d.allergens,
            r.name AS restaurant_name,
            c.quantity
        FROM cart_items c
        JOIN dishes d ON c.dish_id = d.id
        JOIN restaurants r ON d.restaurant_id = r.id
        WHERE c.user_id = ?
        ORDER BY d.name
    """, (user_id,)).fetchall()

    conn.close()

    items = []
    total = 0

    for row in rows:
        item_total = row["price"] * row["quantity"]
        total += item_total

        try:
            allergens = json.loads(row["allergens"] or "[]")
        except (json.JSONDecodeError, TypeError):
            allergens = []

        items.append({
            "dish_id": row["dish_id"],
            "dish_name": row["dish_name"],
            "restaurant_name": row["restaurant_name"],
            "price": row["price"],
            "quantity": row["quantity"],
            "item_total": item_total,
            "veg_type": row["veg_type"],
            "allergens": allergens
        })

    return {
        "user_id": user_id,
        "items": items,
        "item_count": sum(item["quantity"] for item in items),
        "total": total
    }


# API 1: Add a dish to the cart
@app.post("/api/cart/items")
def add_to_cart(
    payload: dict = Body(...),
    user_id: str = Depends(get_current_user)
):
    dish_id = payload.get("dish_id")
    quantity = payload.get("quantity", 1)

    if not isinstance(dish_id, str) or not dish_id.strip():
        raise HTTPException(status_code=400, detail="Valid dish_id is required")

    if type(quantity) is not int or quantity < 1 or quantity > 20:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be between 1 and 20"
        )

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    dish = conn.execute("""
        SELECT d.id, d.veg_type, d.jain_friendly, d.allergens, r.is_open
        FROM dishes d
        JOIN restaurants r ON d.restaurant_id = r.id
        WHERE d.id = ?
    """, (dish_id,)).fetchone()

    if dish is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Dish not found")

    if not dish["is_open"]:
        conn.close()
        raise HTTPException(
            status_code=400,
            detail="Restaurant is closed. Cannot add this dish."
        )

    conn.close()
    check_dish_against_profile(dict(dish), get_user_profile(user_id))
    conn = sqlite3.connect(DATABASE_PATH)

    conn.execute("""
        INSERT INTO cart_items (user_id, dish_id, quantity)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id, dish_id)
        DO UPDATE SET quantity = quantity + excluded.quantity
    """, (user_id, dish_id, quantity))

    conn.execute(
        "DELETE FROM order_confirmations WHERE user_id = ?",
        (user_id,)
    )

    conn.commit()
    conn.close()

    return {
        "message": "Dish added to cart successfully",
        "cart": get_cart_data(user_id)
    }


# API 2: View the cart
@app.get("/api/cart")
def view_cart(
    user_id: str = Depends(get_current_user)
):
    return get_cart_data(user_id)


# API 3: Remove a dish from the cart
@app.delete("/api/cart/items/{dish_id}")
def remove_from_cart(
    dish_id: str,
    user_id: str = Depends(get_current_user)
):
    conn = sqlite3.connect(DATABASE_PATH)

    cursor = conn.execute("""
        DELETE FROM cart_items
        WHERE user_id = ? AND dish_id = ?
    """, (user_id, dish_id))

    conn.execute(
        "DELETE FROM order_confirmations WHERE user_id = ?",
        (user_id,)
    )

    conn.commit()
    conn.close()

    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Dish not found in cart")

    return {
        "message": "Dish removed from cart",
        "cart": get_cart_data(user_id)
    }
# API 4: Start a fresh order without deleting order history.
@app.delete("/api/cart")
def clear_cart(
    user_id: str = Depends(get_current_user)
):
    conn = sqlite3.connect(DATABASE_PATH)
    try:
        conn.execute(
            "DELETE FROM cart_items WHERE user_id = ?",
            (user_id,)
        )
        conn.execute(
            "DELETE FROM order_confirmations WHERE user_id = ?",
            (user_id,)
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to start a new order."
        )
    finally:
        conn.close()

    return {
        "message": "New order started. Your cart is now empty.",
        "items": [],
        "item_count": 0,
        "total": 0
    }


# ==========================================
# STEP 7: ORDER MANAGEMENT SYSTEM
# ==========================================

def create_order_tables():
    conn = sqlite3.connect(DATABASE_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT UNIQUE NOT NULL,
            user_id TEXT NOT NULL,
            restaurant_id TEXT NOT NULL,
            total REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'PLACED',
            confirmation_id TEXT UNIQUE NOT NULL,
            confirmation_expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT NOT NULL,
            dish_id TEXT NOT NULL,
            dish_name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            subtotal REAL NOT NULL
        )
    """)

    conn.commit()
    conn.close()


create_order_tables()

print("Order database tables are ready!")


# ==========================================
# STEP 7.2: PREVIEW ORDER API
# ==========================================

def create_confirmation_table():
    conn = sqlite3.connect(DATABASE_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS order_confirmations (
            confirmation_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            restaurant_id TEXT NOT NULL,
            total REAL NOT NULL,
            items_json TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


create_confirmation_table()


@app.post("/api/orders/preview")
def preview_order(
    user_id: str = Depends(get_current_user)
):
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    try:
        rows = conn.execute("""
            SELECT
                d.id AS dish_id,
                d.name AS dish_name,
                d.price,
                d.veg_type,
                d.jain_friendly,
                d.allergens,
                d.restaurant_id,
                r.name AS restaurant_name,
                r.is_open,
                c.quantity
            FROM cart_items c
            JOIN dishes d ON c.dish_id = d.id
            JOIN restaurants r ON d.restaurant_id = r.id
            WHERE c.user_id = ?
            ORDER BY d.restaurant_id
        """, (user_id,)).fetchall()

        if not rows:
            raise HTTPException(
                status_code=400,
                detail="Your cart is empty. Add dishes before previewing."
            )

        profile = get_user_profile(user_id)

        grouped = {}

        for row in rows:
            check_dish_against_profile(dict(row), profile)

            restaurant_id = row["restaurant_id"]

            if not row["is_open"]:
                raise HTTPException(
                    status_code=400,
                    detail=f'{row["restaurant_name"]} is currently closed.'
                )

            if restaurant_id not in grouped:
                grouped[restaurant_id] = {
                    "restaurant_id": restaurant_id,
                    "restaurant": row["restaurant_name"],
                    "items": [],
                    "total": 0
                }

            subtotal = row["price"] * row["quantity"]

            grouped[restaurant_id]["items"].append({
                "dish_id": row["dish_id"],
                "dish_name": row["dish_name"],
                "price": row["price"],
                "quantity": row["quantity"],
                "subtotal": subtotal
            })

            grouped[restaurant_id]["total"] += subtotal

        # Remove older previews for this user.
        conn.execute(
            "DELETE FROM order_confirmations WHERE user_id = ?",
            (user_id,)
        )

        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(minutes=10)

        previews = []
        confirmation_ids = []
        grand_total = 0

        for group in grouped.values():
            confirmation_id = str(uuid.uuid4())
            group_total = group["total"]
            grand_total += group_total

            conn.execute("""
                INSERT INTO order_confirmations (
                    confirmation_id,
                    user_id,
                    restaurant_id,
                    total,
                    items_json,
                    expires_at,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                confirmation_id,
                user_id,
                group["restaurant_id"],
                group_total,
                json.dumps(group["items"]),
                expires_at.isoformat(),
                now.isoformat()
            ))

            confirmation_ids.append(confirmation_id)

            previews.append({
                "confirmation_id": confirmation_id,
                "restaurant_id": group["restaurant_id"],
                "restaurant": group["restaurant"],
                "items": group["items"],
                "total": group_total
            })

        conn.commit()

        return {
            "message": "Multi-restaurant order preview created. Review before confirming.",
            "confirmation_ids": confirmation_ids,
            "restaurants": previews,
            "restaurant_count": len(previews),
            "total": grand_total,
            "expires_at": expires_at.isoformat(),
            "requires_confirmation": True,
            "high_value_order": grand_total > 2000,
            "confirmation_message": (
                "Your combined total is above Rs. 2,000. Please explicitly confirm."
                if grand_total > 2000
                else "Please review all restaurant orders and confirm."
            )
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
    


# ==========================================
# STEP 7.4 - 7.8: COMPLETE ORDER MANAGEMENT
# ==========================================

# Order status sequence
ORDER_STATUSES = [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED"
]


# ==========================================
# STEP 7.4: PLACE ORDER API
# ==========================================

@app.post("/api/orders/place")
def place_order(
    payload: dict = Body(...),
    user_id: str = Depends(get_current_user)
):
    confirmation_ids = payload.get("confirmation_ids")

    # Backward compatibility with a single confirmation.
    if not confirmation_ids and payload.get("confirmation_id"):
        confirmation_ids = [payload["confirmation_id"]]

    if not confirmation_ids or not isinstance(confirmation_ids, list):
        raise HTTPException(
            status_code=400,
            detail="Valid confirmation IDs are required. Please preview again."
        )

    high_value_confirmed = payload.get("high_value_confirmed", False)

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    try:
        placeholders = ",".join("?" for _ in confirmation_ids)

        confirmations = conn.execute(
            f"""
            SELECT *
            FROM order_confirmations
            WHERE user_id = ?
            AND confirmation_id IN ({placeholders})
            """,
            [user_id] + confirmation_ids
        ).fetchall()

        if len(confirmations) != len(set(confirmation_ids)):
            raise HTTPException(
                status_code=404,
                detail="One or more confirmations are invalid. Please preview again."
            )

        now_dt = datetime.now(timezone.utc)

        for confirmation in confirmations:
            if now_dt >= datetime.fromisoformat(confirmation["expires_at"]):
                raise HTTPException(
                    status_code=400,
                    detail="Order confirmation expired. Please preview again."
                )

        grand_total = sum(float(c["total"]) for c in confirmations)

        if grand_total > 2000 and not high_value_confirmed:
            raise HTTPException(
                status_code=400,
                detail="Combined order exceeds Rs. 2,000. Explicit confirmation is required."
            )

        created_orders = []
        now = now_dt.isoformat()

        for confirmation in confirmations:
            order_id = "ORD-" + uuid.uuid4().hex[:8].upper()
            items = json.loads(confirmation["items_json"])

            conn.execute("""
                INSERT INTO orders (
                    order_id,
                    user_id,
                    restaurant_id,
                    total,
                    status,
                    confirmation_id,
                    confirmation_expires_at,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                order_id,
                user_id,
                confirmation["restaurant_id"],
                confirmation["total"],
                "PLACED",
                confirmation["confirmation_id"],
                confirmation["expires_at"],
                now
            ))

            for item in items:
                conn.execute("""
                    INSERT INTO order_items (
                        order_id,
                        dish_id,
                        dish_name,
                        price,
                        quantity,
                        subtotal
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    order_id,
                    item["dish_id"],
                    item["dish_name"],
                    item["price"],
                    item["quantity"],
                    item["subtotal"]
                ))

            created_orders.append({
                "order_id": order_id,
                "restaurant_id": confirmation["restaurant_id"],
                "total": confirmation["total"],
                "status": "PLACED"
            })

        # Clear cart and confirmations only after every order is created.
        conn.execute(
            "DELETE FROM cart_items WHERE user_id = ?",
            (user_id,)
        )

        conn.execute(
            "DELETE FROM order_confirmations WHERE user_id = ?",
            (user_id,)
        )

        conn.commit()

        return {
            "message": "All restaurant orders placed successfully!",
            "orders": created_orders,
            "order_count": len(created_orders),
            "total": grand_total,
            "status": "PLACED",
            "created_at": now
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as exc:
        conn.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Unable to place order: {str(exc)}"
        )

    finally:
        conn.close()


# ==========================================
# STEP 7.5: TRACK ORDER API
# ==========================================

@app.get("/api/orders/{order_id}")
def track_order(
    order_id: str,
    user_id: str = Depends(get_current_user)
):
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    order = conn.execute("""
        SELECT o.*, r.name AS restaurant_name
        FROM orders o
        JOIN restaurants r
        ON o.restaurant_id = r.id
        WHERE o.order_id = ?
        AND o.user_id = ?
    """, (order_id, user_id)).fetchone()

    if not order:
        conn.close()
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    items = conn.execute("""
        SELECT dish_id, dish_name, price, quantity, subtotal
        FROM order_items
        WHERE order_id = ?
    """, (order_id,)).fetchall()

    conn.close()

    return {
        "order_id": order["order_id"],
        "restaurant": order["restaurant_name"],
        "status": order["status"],
        "total": order["total"],
        "created_at": order["created_at"],
        "items": [dict(item) for item in items]
    }


# ==========================================
# STEP 7.6: CANCEL ORDER API
# ==========================================

@app.post("/api/orders/{order_id}/cancel")
def cancel_order(
    order_id: str,
    user_id: str = Depends(get_current_user)
):
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    order = conn.execute("""
        SELECT *
        FROM orders
        WHERE order_id = ?
        AND user_id = ?
    """, (order_id, user_id)).fetchone()

    if not order:
        conn.close()
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    if order["status"] not in ["PLACED", "ACCEPTED"]:
        conn.close()
        raise HTTPException(
            status_code=400,
            detail="This order can no longer be cancelled."
        )

    conn.execute("""
        UPDATE orders
        SET status = 'CANCELLED'
        WHERE order_id = ?
        AND user_id = ?
    """, (order_id, user_id))

    conn.commit()
    conn.close()

    return {
        "message": "Order cancelled successfully.",
        "order_id": order_id,
        "status": "CANCELLED"
    }


# ==========================================
# STEP 7.7: VIEW MY ORDERS API
# ==========================================

@app.get("/api/orders")
def get_my_orders(
    user_id: str = Depends(get_current_user)
):
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    orders = conn.execute("""
        SELECT
            o.order_id,
            o.restaurant_id,
            r.name AS restaurant_name,
            o.total,
            o.status,
            o.created_at
        FROM orders o
        JOIN restaurants r
        ON o.restaurant_id = r.id
        WHERE o.user_id = ?
        ORDER BY o.id DESC
    """, (user_id,)).fetchall()

    result = []

    for order in orders:
        items = conn.execute("""
            SELECT dish_id, dish_name, price, quantity, subtotal
            FROM order_items
            WHERE order_id = ?
        """, (order["order_id"],)).fetchall()

        order_data = dict(order)
        order_data["items"] = [
            dict(item) for item in items
        ]

        result.append(order_data)

    conn.close()

    return {
        "user_id": user_id,
        "total_orders": len(result),
        "orders": result
    }


# ==========================================
# STEP 7.8: ORDER STATUS SIMULATOR
# ==========================================

@app.post("/api/orders/{order_id}/simulate")
def simulate_order_status(
    order_id: str,
    user_id: str = Depends(get_current_user)
):
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    order = conn.execute("""
        SELECT status
        FROM orders
        WHERE order_id = ?
        AND user_id = ?
    """, (order_id, user_id)).fetchone()

    if not order:
        conn.close()
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    current_status = order["status"]

    if current_status in ["CANCELLED", "DELIVERED"]:
        conn.close()
        return {
            "order_id": order_id,
            "status": current_status,
            "message": "Order has reached its final status."
        }

    current_index = ORDER_STATUSES.index(current_status)
    next_status = ORDER_STATUSES[current_index + 1]

    conn.execute("""
        UPDATE orders
        SET status = ?
        WHERE order_id = ?
        AND user_id = ?
    """, (next_status, order_id, user_id))

    conn.commit()
    conn.close()

    return {
        "message": "Order status updated successfully.",
        "order_id": order_id,
        "previous_status": current_status,
        "current_status": next_status
    }


print("All Order Management APIs are ready!")