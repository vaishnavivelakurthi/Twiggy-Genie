import os
from dotenv import load_dotenv
from google import genai
import asyncio
import html
import json
import csv
import re

import httpx
import streamlit as st
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


# =========================================================
# CONFIGURATION
# =========================================================

API_URL = "https://twiggy-genie-hxz4.onrender.com"
MCP_URL = "https://twiggy-genie-mcp-vmpu.onrender.com/mcp"
TIMEOUT = 20.0
IMAGE_HEIGHT = 190

st.set_page_config(
    page_title="Twiggy Genie",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================
# GEMINI AI CONFIGURATION
# =========================================================

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
@st.cache_resource
def get_gemini_client():
    if not GEMINI_API_KEY:
        return None
    return genai.Client(api_key=GEMINI_API_KEY)


def ask_gemini(user_text):
    client = get_gemini_client()

    if client is None:
        raise RuntimeError("Gemini API key not configured in .env")

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=user_text,
    )

    return response.text or ""
# =========================================================
# CSS
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Playfair+Display:wght@700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp { background: #fffaf5; }

.block-container {
    max-width: 1400px;
    padding-top: 1.5rem;
    padding-bottom: 3rem;
}

#MainMenu, footer { visibility: hidden; }

.brand {
    color: #e85d35;
    font-size: 27px;
    font-weight: 800;
}

.brand span { color: #292321; }

.hero {
    background: linear-gradient(110deg, #291c18, #593023, #a64c2d);
    padding: 38px 35px;
    border-radius: 24px;
    color: white;
    margin: 15px 0 25px;
}

.hero h1 {
    color: white;
    font-family: 'Playfair Display', serif;
    font-size: 42px;
    line-height: 1.15;
    margin: 0;
}

.hero p {
    color: #f5ddd2;
    font-size: 15px;
    margin-top: 12px;
}

.section-title {
    font-family: 'Playfair Display', serif;
    font-size: 27px;
    font-weight: 800;
    color: #30221e;
    margin: 15px 0 5px;
}

.price {
    color: #e85d35;
    font-weight: 800;
    font-size: 17px;
}

div[data-testid="stSidebar"] { background: #fff3eb; }

div[data-testid="stSidebar"] .stButton > button {
    width: 100%;
    text-align: left;
    border-radius: 11px;
    border: 1px solid #f0dfd4;
    background: white;
    color: #49362d;
    font-weight: 700;
    min-height: 44px;
    padding-left: 15px;
}

div[data-testid="stSidebar"] .stButton > button:hover {
    background: #ffe9dd;
    border-color: #e85d35;
    color: #b94c2c;
}

div[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: #e85d35;
    color: white;
    border-color: #e85d35;
}

.stButton > button {
    border-radius: 11px;
    font-weight: 700;
    min-height: 40px;
}

.stButton > button[kind="primary"] {
    background: #e85d35;
    border-color: #e85d35;
    color: white;
}

div[data-testid="stChatMessage"] {
    background: white;
    border: 1px solid #f1e8e2;
    border-radius: 14px;
    padding: 12px;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 15px;
    border: 1px solid #f1e5dc;
    background: white;
}

.food-name {
    font-size: 16px;
    font-weight: 800;
    color: #30221e;
    min-height: 48px;
    display: flex;
    align-items: center;
}

.small-note {
    color: #9a877e;
    font-size: 11px;
}

.restaurant-title {
    font-size: 19px;
    font-weight: 800;
    color: #30221e;
}

div[data-testid="stImage"] img {
    border-radius: 10px;
    object-fit: cover;
}

.food-image-frame {
    width: 100%;
    height: 190px;
    min-height: 190px;
    max-height: 190px;
    overflow: hidden;
    border-radius: 12px;
    background: #f6eee7;
}

.food-image-frame img {
    width: 100%;
    height: 190px;
    object-fit: cover;
    object-position: center;
    display: block;
}

.food-image-placeholder {
    width: 100%;
    height: 190px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-direction: column;
    background: #f6eee7;
    border-radius: 12px;
    color: #9b7867;
}

.food-description {
    min-height: 42px;
    color: #8c7770;
    font-size: 13px;
    line-height: 1.5;
}

.food-price {
    min-height: 30px;
    color: #e85d35;
    font-size: 17px;
    font-weight: 800;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# SESSION STATE
# =========================================================

DEFAULTS = {
    "token": "",
    "profile": {},
    "logged_in": False,
    "messages": [],
    "tool_trace": [],
    "preview_id": "",
    "cart_preview_result": None,
    "last_order_id": "",
    "last_restaurant_id": "",
    "last_dish_id": "",
    "last_menu": [],
    "delivery_address_override": "",
    "navigation": "Home",
    "search_query": "",
    "search_results": [],
    "selected_restaurant": "",
    "search_trigger": "",
    "chat_restaurants": [],
    "chat_menu": [],
    "chat_menu_restaurant": "",
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = (
            value.copy() if isinstance(value, (dict, list)) else value
        )


# =========================================================
# FOOD ITEMS AND IMAGES
# =========================================================
def load_food_items():
    try:
        response = api_request(
            "GET",
            "/api/dishes/search?max_price=100000"
        )

        dishes = response.get("dishes", [])

        # Keep one entry for each actual base dish.
        unique_dishes = {}

        for dish in dishes:
            name = dish.get("name", "").strip()

            if not name:
                continue

            # Exclude Combo, Large, Regular and Special variants.
            if any(
                name.lower().endswith(f" ({variant})")
                for variant in ["combo", "large", "regular", "special"]
            ):
                continue

            key = name.lower()

            if key not in unique_dishes:
                unique_dishes[key] = {
                    "name": name,
                    "description": f"Available at Twiggy restaurants. Rating: {float(dish.get('rating') or 0):.1f}/5",
                    "price": f"₹{float(dish.get('price') or 0):.0f} onwards",
                    "image": "",
                    "search": name,
                    "rating": float(dish.get("rating") or 0),
                }
            else:
                current = unique_dishes[key]

                if float(dish.get("price") or 0) < float(
                    current["price"].replace("₹", "").replace(" onwards", "")
                ):
                    current["price"] = (
                        f"₹{float(dish.get('price') or 0):.0f} onwards"
                    )

        return sorted(
            unique_dishes.values(),
            key=lambda item: item["name"].lower()
        )

    except Exception as exc:
        st.warning(f"Could not load menu from database: {exc}")
        return []



LEGACY_FOOD_ITEMS = [
    {
        "name": "Veg Biryani",
        "description": "Aromatic vegetable dum biryani",
        "price": "₹160 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSxSlGLtzPFsjbhXbq03ILpuDe7MeSklzHloZRjuJB7Mg&s=10",
        "search": "veg biryani",
    },
    {
        "name": "Chicken Biryani",
        "description": "Spicy chicken dum biryani",
        "price": "₹220 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTM9PShK8tInUgO91TbaY2LU55tuzuzugkGgwl4eJFaRw&s=10",
        "search": "chicken biryani",
    },
    {
        "name": "Mutton Biryani",
        "description": "Traditional mutton dum biryani",
        "price": "₹280 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRBH-xD7esArcHTlX-vA8TjCJvNaiwZA5M1pfh57n315A&s=10",
        "search": "mutton biryani",
    },
    {
        "name": "Paneer Butter Masala",
        "description": "Creamy paneer curry",
        "price": "₹180 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTC7jn-WhkC61ouZLKHHyWM9DygTN6wUmTjShXQes7cBw&s=10",
        "search": "paneer butter masala",
    },
    {
        "name": "Butter Chicken",
        "description": "Creamy tomato chicken curry",
        "price": "₹240 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRuk8l0G1KyUtUTZOWK-PjZU_lMrYHfR3OZ6j7gJ_FW3A&s=10",
        "search": "butter chicken",
    },
    {
        "name": "Palak Paneer",
        "description": "Paneer cooked in spinach gravy",
        "price": "₹170 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQe7wdYyqCmM5tVW8fjvEBR4vBXxFRg-7HtMjPIbmKH9Q&s=10",
        "search": "palak paneer",
    },
    {
        "name": "Indian Thali",
        "description": "Complete Indian meal",
        "price": "₹150 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSPI4sH2CzGCAvb9R6XNkZ2yGXJiyM4itCS2YGllgCFPA&s=10",
        "search": "thali",
    },
    {
        "name": "Chole Bhature",
        "description": "Spicy chickpeas with fluffy bhature",
        "price": "₹120 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTeADLONIUW85GclyAgxqCShJC8oNnRwccJmqC3ImoVpA&s=10",
        "search": "chole bhature",
    },
    {
        "name": "Masala Dosa",
        "description": "Crispy dosa with potato masala",
        "price": "₹80 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRofcVMhxFwDS1PzCCaYtn6S9v27B4xmvk0FgIScIvnbA&s=10",
        "search": "masala dosa",
    },
    {
        "name": "Plain Dosa",
        "description": "Golden crispy plain dosa",
        "price": "₹60 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRVIPLbDFv_3-ckCt7nh0YxzaIM_XzShema1abZV4VzQA&s=10",
        "search": "plain dosa",
    },
    {
        "name": "Idli Sambar",
        "description": "Soft idlis with hot sambar",
        "price": "₹60 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQtGi345gbXk-6H5gTPc1npiQNrY_X9tz-VXsNNIoNv2Q&s=10",
        "search": "idli sambar",
    },
    {
        "name": "Medu Vada",
        "description": "Crispy South Indian lentil fritters",
        "price": "₹70 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQ0oBFg7AN8Y8evYHjnGXp98l2307r9TES8SSSZtVzHLQ&s=10",
        "search": "medu vada",
    },
    {
        "name": "Pesarattu",
        "description": "Traditional Andhra green gram dosa",
        "price": "₹80 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSiQ9TjBnGWQ497vbpuDEkazUyrcRw_tWFmILY4z3BY7g&s=10",
        "search": "pesarattu",
    },
    {
        "name": "Uttapam",
        "description": "Soft vegetable-topped uttapam",
        "price": "₹90 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTiQ51apnWIp4Wt6Ii2KJ4LoMXoD6ziRJ55BDGKVsGOBw&s=10",
        "search": "uttapam",
    },
    {
        "name": "Veg Fried Rice",
        "description": "Chinese-style vegetable fried rice",
        "price": "₹130 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTKdTz5niu00WiF9Hgl3NYn_mw1cu4_HJyRP_nj5VxB7g&s=10",
        "search": "veg fried rice",
    },
    {
        "name": "Chicken Fried Rice",
        "description": "Fried rice with chicken",
        "price": "₹180 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTNg1oB9ShKLuwIG-jL4BRG1CywzU6x4V7scQFkxoz3AA&s=10",
        "search": "chicken fried rice",
    },
    {
        "name": "Veg Noodles",
        "description": "Hot and delicious vegetable noodles",
        "price": "₹120 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcS_2YFPcUk4nZ68fQfzXSPmuJso0XOmd137kSsziIBMVA&s=10",
        "search": "veg noodles",
    },
    {
        "name": "Chicken Noodles",
        "description": "Stir-fried noodles with chicken",
        "price": "₹170 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQwHwR5eLsr2pNSWS-S98oU8wU7tH796nkY_but3x_0GQ&s=10",
        "search": "chicken noodles",
    },
    {
        "name": "Veg Manchurian",
        "description": "Crispy vegetable balls in sauce",
        "price": "₹140 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcR0dIIktIE7I_rAt7Gj9vNpThBzKFEzSBveXlAmDKLaLA&s=10",
        "search": "veg manchurian",
    },
    {
        "name": "Momos",
        "description": "Steamed vegetable dumplings",
        "price": "₹100 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQQD0sSMCU6xDvFYzVrFrnQ4JTsawesQr5yLcqyniZFJw&s=10",
        "search": "veg momos",
    },
    {
        "name": "Margherita Pizza",
        "description": "Classic cheese and tomato pizza",
        "price": "₹179 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSCgAcImKVWf_rLO7TEjpRL31uOsMgGsPYjVFWdjRB6oQ&s=10",
        "search": "margherita pizza",
    },
    {
        "name": "Farmhouse Pizza",
        "description": "Loaded vegetable pizza",
        "price": "₹229 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRZZR-muQ0fYEe_AgWqELbPtg0QViq-evGd6l_BSTdd_w&s=10",
        "search": "farmhouse pizza",
    },
    {
        "name": "Chicken Pizza",
        "description": "Pizza topped with chicken",
        "price": "₹249 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcR6sxOoYr9N4lhiL6dEMdkW2ZYHS8RGt_WgZbjqan5mUA&s=10",
        "search": "chicken pizza",
    },
    {
        "name": "Veg Burger",
        "description": "Burger with crispy vegetable patty",
        "price": "₹129 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSbLhUflzhuPTsOoVPIMG-DcYf69Aa0Kgdtj6D31yq0Ww&s=10",
        "search": "veg burger",
    },
    {
        "name": "Chicken Burger",
        "description": "Juicy chicken burger",
        "price": "₹169 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQDGsW4DHN1VaURDxLe-maWYBRp8UJxAPpDNIvf06IkRg&s=10",
        "search": "chicken burger",
    },
    {
        "name": "Grilled Sandwich",
        "description": "Fresh grilled vegetable sandwich",
        "price": "₹90 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTUEZXyOi9Jn3KxfoDHvfxddl_oiDvEpHY17kvL85a3Bw&s=10",
        "search": "sandwich",
    },
    {
        "name": "French Fries",
        "description": "Golden crispy potato fries",
        "price": "₹99 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTUp13AUTXwpA_s-X25jVq9LbmEh5qfdq3E5llxZqZQmg&s=10",
        "search": "french fries",
    },
    {
        "name": "Pasta",
        "description": "Creamy Italian-style pasta",
        "price": "₹160 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRw8eQaqwt-On_DNwXk5RtKTJeVWg670cSTKkRQkuBlNw&s=10",
        "search": "pasta",
    },
    {
        "name": "Chicken Wings",
        "description": "Spicy crispy chicken wings",
        "price": "₹190 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSvIUgW62YDPP5MsBppd_fl3o1MG5UTxBdU7m4jNGuxig&s=10",
        "search": "chicken wings",
    },
    {
        "name": "Chicken 65",
        "description": "Spicy South Indian chicken starter",
        "price": "₹180 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQcg4w6kI3XiZy86o6a9UKtwVh53Dj2xiGe59sm7EWhpQ&s=10",
        "search": "chicken 65",
    },
    {
        "name": "Chicken Tikka",
        "description": "Grilled chicken tikka",
        "price": "₹220 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRJ8HoM_dzx2RNO4Qk7Z5Ob8aSEeXvOLFlfDXw39ZKHSA&s=10",
        "search": "chicken tikka",
    },
    {
        "name": "Fish Fry",
        "description": "Crispy spiced fish fry",
        "price": "₹230 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcR_qW9OZ60M28BAyzahjDUwIYa_eosSGRMORYbxwXFAvg&s=10",
        "search": "fish fry",
    },
    {
        "name": "Samosa",
        "description": "Crispy potato-filled samosas",
        "price": "₹30 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTZz8vxBYZhoKxnS67sG7Npw2F2WDB4dGJ9NwU1RiF5KA&s=10",
        "search": "samosa",
    },
    {
        "name": "Pav Bhaji",
        "description": "Mumbai-style buttery pav bhaji",
        "price": "₹110 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcT_sLvr6jcOTu5LkbY1krM9DuXwtyepQ5-lQoWEp8E42A&s=10",
        "search": "pav bhaji",
    },
    {
        "name": "Pani Puri",
        "description": "Crispy puris with tangy water",
        "price": "₹50 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcThSw4FdyMuOkYkcrYxBOMKshkByFQCyttWJWp5xBEujQ&s=10",
        "search": "pani puri",
    },
    {
        "name": "Onion Pakoda",
        "description": "Crispy onion fritters",
        "price": "₹70 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSFdJveaaysvZvMuMNWeir56V4yPFwKE996KwYAaPfLHg&s=10",
        "search": "onion pakoda",
    },
    {
        "name": "Chocolate Cake",
        "description": "Rich chocolate dessert",
        "price": "₹100 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSQZfO3b3MX3dyTPg-KU_BEpRdlgfrr7loiI80ajEL49w&s=10",
        "search": "chocolate cake",
    },
    {
        "name": "Ice Cream",
        "description": "Chilled creamy ice cream",
        "price": "₹70 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRbBVxkgr94zd57Rm7O4_PAN60mJAOkOCZlw1g866MJVw&s=10",
        "search": "ice cream",
    },
    {
        "name": "Gulab Jamun",
        "description": "Soft milk dumplings in sugar syrup",
        "price": "₹60 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQUrJ5KI1M5mYtEof4PK8Zi5vLS-_vYtsBlWXChoO7Bdw&s=10",
        "search": "gulab jamun",
    },
    {
        "name": "Brownie",
        "description": "Warm chocolate brownie",
        "price": "₹90 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTN7iQoh7Ez8MjOzZNPjX5F8mk8hcAiXQNtllt4l3evrg&s=10",
        "search": "chocolate brownie",
    },
        {
        "name": "Rasmalai",
        "description": "Soft cottage cheese dessert",
        "price": "₹100 onwards",
        "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRrbIxqb-fpWLdN66Ztqc64AoIzqA9XWBKZ8new-gn7wA&s=10",
        "search": "rasmalai",
    },
    {
        "name": "Chicken Shawarma",
        "description": "Juicy chicken wrapped with fresh vegetables",
        "price": "₹190 onwards",
        "image": "",
        "search": "chicken shawarma",
    },
    {
        "name": "Veg Spring Rolls",
        "description": "Crispy rolls filled with seasoned vegetables",
        "price": "₹120 onwards",
        "image": "",
        "search": "veg spring rolls",
    },
    {
        "name": "Hyderabadi Haleem",
        "description": "Traditional slow-cooked meat and lentil dish",
        "price": "₹250 onwards",
        "image": "",
        "search": "hyderabadi haleem",
    },
    {
        "name": "Tandoori Chicken",
        "description": "Smoky chicken marinated with Indian spices",
        "price": "₹260 onwards",
        "image": "",
        "search": "tandoori chicken",
    },
    {
        "name": "Kaju Katli",
        "description": "Classic Indian cashew sweet",
        "price": "₹120 onwards",
        "image": "",
        "search": "kaju katli",
    },
    {
        "name": "Fruit Salad",
        "description": "Fresh seasonal fruits served chilled",
        "price": "₹90 onwards",
        "image": "",
        "search": "fruit salad",
    },
  ]


IMAGE_MAP = {item["name"].lower(): item["image"] for item in LEGACY_FOOD_ITEMS}

# =========================================================
# CUSTOM IMAGE URLS FOR THE 46 DATASET DISHES
# Add a direct image URL between the quotes for each dish.
# Leave it empty to use the existing FOOD_ITEMS image fallback.
# =========================================================

FOOD_IMAGE_URLS = {
    'Aloo Paratha': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRHDw8w4h-F13MizYSVJoB7_MZ815-ernNu5b2cK0WUMQ&s',
    'Bhel Puri': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSrN2hS90kYum_3P6BGHPdo6jGGHEAtkpN0F08GijToxA&s=10',
    'Butter Chicken': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRP3mgeFUXMHYVHzvCxLz2Bysg6mx13mpwhHrL59DIGoQ&s=10',
    'Chettinad Chicken': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQD7kC-U5VLc77hDxYgQRSxI0WUnaizNXHa--roAW-OAQ&s=10',
    'Chicken Kathi Roll': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQwQn6yl3O6_nYm5PTYRVHtYM_fwpg4RgSckbx7cFWS-Q&s=10',
    'Chilli Paneer': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQbaOQU25doMeape0urrLoD64UT7ZD3nQYf3zOvG0_azg&s=10',
    'Chocolate Brownie': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTN7iQoh7Ez8MjOzZNPjX5F8mk8hcAiXQNtllt4l3evrg&s=10',
    'Chole Bhature': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTZPlErrjBX89gtQjvEEEo8api8SWrb8vLQXD39i9PZrg&s=10',
    'Crab Masala': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRXr2d3h6W0R8jGmtAVCVfJXw08g3JbbG5kFWCe4PFAfg&s=10',
    'Dabeli': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcS69sfzbfiEJW6vo_yDVNMWMCFKl0VXOl-F5hl_E9rFvQ&s=10',
    'Dal Makhani': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTa9oTEBGrBXoV6JhXQH_aCNNrTfiTHTlid-wC_Inep1w&s=10',
    'Egg Biryani': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSpS1r40qMq40oav-GMBlJbQGRPC3Df9NgRme-wMAv4Fg&s=10',
    'Egg Fried Rice': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSMFNVNWi92wYPwCBbGqazpQuoSkh-Fyb86V_r_YeS7YA&s=10',
    'Fish Fry': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcR_qW9OZ60M28BAyzahjDUwIYa_eosSGRMORYbxwXFAvg&s=10',
    'Fruit Custard': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTBIMvnLAHY_vRywwsCGUkQSi-1fI0nArywuew6DzIXvQ&s=10',
    'Grilled Chicken Bowl': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQ7Nt5mG2CfdElWj0CeMZEL917Kixwj82tbo2QBzcoH3Q&s=10',
    'Gulab Jamun': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQUrJ5KI1M5mYtEof4PK8Zi5vLS-_vYtsBlWXChoO7Bdw&s=10',
    'Hyderabadi Chicken Biryani': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTbkDpgvZ5xb6lt1ZbDP1QA0M8zr7ZhAQ3-HSv1V-vkvQ&s=10',
    'Idli Sambar': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQFxuI3Ghz9SQeC-HuvJ5-TQBSc6ZJkGfM-9iG0h8_QLQ&s=10',
    'Jeera Rice': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSZJUvYhEtzI6bZcpYJGvpFK0YHFJpmTqU-0E6jmHh33w&s=10',
    'Kadai Paneer': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTs4mPzPRqs2pBY39B13rgPHMEU9u0p9qGQCvUS4fDlrQ&s=10',
    'Kung Pao Chicken': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcT-ZibO6PUxuqthUhrLeiWgXgiAv70hY1dO_hT0_7NbyA&s=10',
    'Lemon Rice': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQncQGbYLuZnwV-HAmnHGo-ZyME7ic_b7tyL8DB7NW3Ig&s=10',
    'Masala Dosa': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRofcVMhxFwDS1PzCCaYtn6S9v27B4xmvk0FgIScIvnbA&s=10',
    'Medu Vada': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTJvqTiYLyqOQZD2RBkCYDEPX3QTsyB9lu8K1tQOa1VrA&s=10',
    'Millet Khichdi': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSwkdu7xX5plTMEYxeb-YBzUXD7xSUutbBCYAVlpeTSIA&s=10',
    'Mutton Biryani': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTFV233WEI757qC8mqOGajVXdrQpDYobFYij2n6-wXgKw&s=10',
    'Mysore Masala Dosa': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcR00pcka655VijhVZOF8KaXmye3BNbDg00qAC2F_1JB9Q&s',
    'Paneer Biryani': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQpSCX18a1VQhAC_jRNBz-jqojl4ExGgw5SR73MgCWDvQ&s=10',
    'Paneer Butter Masala': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTlxPsxRjs3mg72ML6jC1mj95OHNmLdor9DyrRVKo8V5g&s=10',
    'Paneer Tikka Salad': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcR_Sq-qRq1_2J4apk-_nTg1BzgH6BQUVY-wmn6tLzhetg&s=10',
    'Pani Puri': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcThSw4FdyMuOkYkcrYxBOMKshkByFQCyttWJWp5xBEujQ&s=10',
    'Pav Bhaji': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTsuxnPW0V7MzefjOcY-iQpAgXk-udKJSvS7eOx2Bwqyw&s=10',
    'Peanut Chikki': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTWttOJk1Fb-dXEA7FgnHyW2URG3wJy1i8Oi-eNeg60eA&s=10',
    'Prawn Curry': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcR8bWiEc8B5MAjYedaRRjIITuQioDCz6uyyMbOEdHAekg&s=10',
    'Quinoa Salad': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQmXilD3deoVF9ZEKiUr_MYaV0DpNULUo6z96y0dUt78g&s=10',
    'Rasmalai': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRrbIxqb-fpWLdN66Ztqc64AoIzqA9XWBKZ8new-gn7wA&s=10',
    'Rava Upma': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQFCis6HfpC1HfUP2wWkmscso7v21DuiX6dQ5YYxIsWYw&s=10',
    'Rogan Josh': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcR0g1BCKLDLetO5IIS1GwRpfVs6r5dmvD-T3_xhgl3RKw&s=10',
    'Schezwan Fried Rice': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRabpV0x1Q0EfRDu2Hb0a7QBUWHvZpewq9aVMxmtSs03A&s=10',
    'Sprouts Chaat': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTAxI2BSWMp-EAxzyppAPx-CFv5W6XjgB_QsLADrf3q9A&s=10',
    'Vada Pav': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTmu1iUIrAsIf8mc7qF9E25pv2SiA0WND1zl51dPorhRQ&s=10',
    'Veg Dum Biryani': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQE0lKfHeqFf5KArqN_FklS-etrJ59AqragT1y9cRohpQ&s=10',
    'Veg Hakka Noodles': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcR6FNpqalK4u1gBNiuBZSgC_ymcmiEcPsA9G1nfUnlZ5Q&s=10',
    'Veg Manchurian': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQOiM-yOgU2AA2hwB0z-tmNe3_fRhoKFRovYw4YaIZF9g&s=10',
    'Veg Thali (Coastal)': 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcT-kyzW50bBmu0rqi5eXy5LNjZNu4b3hYMLb0IXTuXKBA&s=10',
}

DEFAULT_FOOD_IMAGE = (
    "https://images.unsplash.com/photo-1546069901-ba9599a7e63c"
    "?w=800&auto=format&fit=crop&q=85"
)


def normalize_name(name):
    name = str(name or "").lower().strip()
    name = name.replace("_", " ").replace("-", " ")
    return " ".join(name.split())


def get_base_dish_name(name):
    name = normalize_name(name)
    return re.sub(
        r"\s*\((regular|large|special|combo)\)\s*$",
        "",
        name,
        flags=re.IGNORECASE,
    ).strip()


# Map the Home/Menu showcase names to the corresponding dataset dishes.
FOOD_IMAGE_ALIASES = {
    "veg biryani": "veg dum biryani",
    "chicken biryani": "hyderabadi chicken biryani",
    "paneer butter masala": "paneer butter masala",
    "indian thali": "veg thali (coastal)",
    "brownie": "chocolate brownie",
}


def get_food_image(name):
    dish_name = get_base_dish_name(name)
    custom_images = {
        normalize_name(dish): str(url).strip()
        for dish, url in FOOD_IMAGE_URLS.items()
        if isinstance(url, str) and url.strip().startswith(("https://", "http://"))
    }

    lookup_name = FOOD_IMAGE_ALIASES.get(dish_name, dish_name)

    # 1. User-provided exact image URL.
    if custom_images.get(lookup_name):
        return custom_images[lookup_name]

    # 2. Existing curated image map, including the original home-menu images.
    if lookup_name in IMAGE_MAP:
        return IMAGE_MAP[lookup_name]
    if dish_name in IMAGE_MAP:
        return IMAGE_MAP[dish_name]

    # 3. Safe category fallbacks for the existing showcase dishes.
    if "biryani" in lookup_name:
        if "paneer" in lookup_name:
            return IMAGE_MAP.get("paneer biryani", DEFAULT_FOOD_IMAGE)
        if "chicken" in lookup_name or "egg" in lookup_name:
            return IMAGE_MAP.get("chicken biryani", DEFAULT_FOOD_IMAGE)
        if "mutton" in lookup_name:
            return IMAGE_MAP.get("mutton biryani", DEFAULT_FOOD_IMAGE)
        return IMAGE_MAP.get("veg biryani", DEFAULT_FOOD_IMAGE)

    if "chicken wing" in lookup_name:
        return IMAGE_MAP.get("chicken wings", DEFAULT_FOOD_IMAGE)
    if "masala dosa" in lookup_name or "dosa" in lookup_name:
        return IMAGE_MAP.get("masala dosa", DEFAULT_FOOD_IMAGE)
    if "idli" in lookup_name:
        return IMAGE_MAP.get("idli sambar", DEFAULT_FOOD_IMAGE)
    if "paneer" in lookup_name:
        return IMAGE_MAP.get("paneer butter masala", DEFAULT_FOOD_IMAGE)

    # 4. No unrelated dish image: show a neutral fallback.
    return DEFAULT_FOOD_IMAGE


def show_food_image(url, height=IMAGE_HEIGHT):
    safe_url = html.escape(str(url or DEFAULT_FOOD_IMAGE), quote=True)
    safe_fallback = html.escape(DEFAULT_FOOD_IMAGE, quote=True)

    st.markdown(
        f"""
        <div class="food-image-frame">
            <img
                src="{safe_url}"
                alt="Food image"
                loading="lazy"
                onerror="this.onerror=null; this.src='{safe_fallback}';"
            >
        </div>
        """,
        unsafe_allow_html=True,
    )


# =========================================================
# API
# =========================================================

def api_request(method, path, payload=None, token=""):
    headers = {}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = httpx.request(
            method,
            f"{API_URL}{path}",
            json=payload,
            headers=headers,
            timeout=TIMEOUT,
        )

        if response.is_error:
            try:
                detail = response.json()
            except Exception:
                detail = response.text

            raise RuntimeError(
                f"API error {response.status_code}: {detail}"
            )

        if not response.content:
            return {}

        try:
            return response.json()
        except ValueError:
            return {"message": response.text}

    except httpx.RequestError as exc:
        raise RuntimeError(
            "Cannot connect to Commerce API. Check port 8000."
        ) from exc
# =========================================================
# LOAD EXPLORE MENU FROM REAL DATABASE
# =========================================================

def load_food_items():
    try:
        response = api_request(
            "GET",
            "/api/dishes/search?max_price=100000"
        )

        dishes = response.get("dishes", [])
        grouped = {}

        excluded_variants = ("(combo)", "(large)", "(regular)", "(special)")

        for dish in dishes:
            name = str(dish.get("name") or "").strip()

            if not name or name.lower().endswith(excluded_variants):
                continue

            key = name.lower()
            price = float(dish.get("price") or 0)
            rating = float(dish.get("rating") or 0)

            if key not in grouped:
                grouped[key] = {
                    "name": name,
                    "min_price": price,
                    "rating_total": rating,
                    "rating_count": 1,
                }
            else:
                grouped[key]["min_price"] = min(
                    grouped[key]["min_price"], price
                )
                grouped[key]["rating_total"] += rating
                grouped[key]["rating_count"] += 1

        items = []

        for item in grouped.values():
            average_rating = (
                item["rating_total"] / item["rating_count"]
                if item["rating_count"] else 0
            )

            items.append({
                "name": item["name"],
                "description": f"Average rating: {average_rating:.1f}/5",
                "price": f"₹{item['min_price']:.0f} onwards",
                "image": IMAGE_MAP.get(item["name"].lower(), ""),
                "search": item["name"],
                "rating": average_rating,
            })

        return sorted(items, key=lambda x: x["name"].lower())

    except Exception as exc:
        st.warning(f"Could not load menu from database: {exc}")
        return []


FOOD_ITEMS = load_food_items()

# =========================================================
# MCP CONNECTION AND RESULT PARSING
# =========================================================
FOOD_ITEMS = load_food_items()
async def _mcp_call(tool_name, arguments):
    headers = {
        "Authorization": f"Bearer {st.session_state.token}",
        "Accept": "application/json, text/event-stream",
    }

    async with streamablehttp_client(
        MCP_URL,
        headers=headers,
        timeout=30.0,
        sse_read_timeout=60.0,
    ) as streams:

        async with ClientSession(streams[0], streams[1]) as session:
            await session.initialize()
            return await session.call_tool(tool_name, arguments)


def parse_result(result):
    """Convert MCP responses into ordinary Python data."""

    if isinstance(result, (dict, list)):
        return result

    # MCP may return structuredContent instead of text content.
    structured = getattr(result, "structuredContent", None)

    if structured is None:
        structured = getattr(result, "structured_content", None)

    if isinstance(structured, (dict, list)):
        return structured

    # Some MCP servers wrap the actual result in content blocks.
    content = getattr(result, "content", None)

    if content:
        parts = []

        for item in content:
            item_text = getattr(item, "text", None)

            if item_text:
                parts.append(item_text)

        if parts:
            text_result = "\n".join(parts)

            try:
                return json.loads(text_result.strip())
            except (ValueError, TypeError):
                return text_result

    if isinstance(result, str):
        try:
            return json.loads(result.strip())
        except (ValueError, TypeError):
            return result

    return result


def call_tool(tool_name, arguments=None):
    if not st.session_state.token:
        raise RuntimeError("Please log in first.")

    arguments = arguments or {}

    try:
        raw = asyncio.run(_mcp_call(tool_name, arguments))

        if getattr(raw, "isError", False):
            raise RuntimeError(str(parse_result(raw)))

        result = parse_result(raw)

        st.session_state.tool_trace.append({
            "tool": tool_name,
            "arguments": arguments,
            "result": result,
        })

        st.session_state.tool_trace = st.session_state.tool_trace[-30:]

        return result

    except RuntimeError:
        raise

    except Exception as exc:
        raise RuntimeError(
            f"MCP tool '{tool_name}' failed: {exc}"
        ) from exc


# =========================================================
# PROFILE HELPERS
# =========================================================

def get_city():
    profile = st.session_state.get("profile") or {}

    city = (
        profile.get("city")
        or profile.get("location")
        or "Hyderabad"
    )

    city = str(city).strip()
    return city if city else "Hyderabad"


def get_delivery_address():
    override = st.session_state.delivery_address_override

    if override:
        return str(override).strip()

    profile = st.session_state.profile or {}

    return str(
        profile.get("address")
        or profile.get("delivery_address")
        or ""
    ).strip()


def get_profile_filters():
    profile = st.session_state.profile or {}

    diet = str(profile.get("diet", "veg")).lower()
    allergens = profile.get("allergens", [])

    if isinstance(allergens, str):
        allergens = [
            item.strip()
            for item in allergens.split(",")
            if item.strip()
        ]

    if not isinstance(allergens, list):
        allergens = []

    return diet, allergens


def get_budget():
    try:
        return float(
            (st.session_state.profile or {}).get("budget", 500) or 500
        )
    except (TypeError, ValueError):
        return 500.0


def add_message(role, content):
    st.session_state.messages.append({
        "role": role,
        "content": str(content),
    })


# =========================================================
# RESULT HELPERS
# =========================================================

def get_restaurants(result):
    """
    Accept restaurant lists and common MCP/API dictionary formats.
    The MCP search tool may return a direct list or a wrapped list.
    """

    if isinstance(result, list):
        return [
            item for item in result
            if isinstance(item, dict)
        ]

    if isinstance(result, dict):
        for key in ("restaurants", "results", "items"):
            value = result.get(key)

            if isinstance(value, list):
                return [
                    item for item in value
                    if isinstance(item, dict)
                ]

        data = result.get("data")

        if isinstance(data, list):
            return [
                item for item in data
                if isinstance(item, dict)
            ]

        if isinstance(data, dict):
            return get_restaurants(data)

    return []


def get_menu_items(result):
    if isinstance(result, list):
        return [item for item in result if isinstance(item, dict)]

    if isinstance(result, dict):
        for key in ("menu", "items", "dishes", "results"):
            value = result.get(key)

            if isinstance(value, list):
                return [
                    item for item in value
                    if isinstance(item, dict)
                ]

        data = result.get("data")

        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]

        if isinstance(data, dict):
            return get_menu_items(data)

    return []


def result_message(result):
    if isinstance(result, dict):
        return str(
            result.get("message")
            or result.get("detail")
            or result.get("status")
            or "Request completed."
        )

    return str(result)


# =========================================================
# SEARCH AND RESTAURANT MENU
# =========================================================

CUISINE_MAP = {
    "biryani": "biryani",
    "paneer": "north indian",
    "butter chicken": "north indian",
    "north indian": "north indian",
    "thali": "north indian",
    "dosa": "south indian",
    "idli": "south indian",
    "vada": "south indian",
    "south indian": "south indian",
    "pizza": "italian",
    "pasta": "italian",
    "burger": "fast food",
    "sandwich": "fast food",
    "fries": "fast food",
    "noodles": "chinese",
    "momos": "chinese",
    "fried rice": "chinese",
    "manchurian": "chinese",
    "cake": "desserts",
    "ice cream": "desserts",
    "brownie": "desserts",
    "gulab jamun": "desserts",
    "rasmalai": "desserts",
}




def search_restaurants(query, city_override=None):
    query = str(query).strip()

    if not query:
        st.session_state.search_results = []
        st.session_state.search_message = ""
        return []

    city = city_override or get_city()
    diet, allergens = get_profile_filters()

    def extract_dishes(result):
        if isinstance(result, dict):
            dishes = result.get("dishes", [])
            if not dishes and isinstance(result.get("data"), dict):
                dishes = result["data"].get("dishes", [])
            return dishes if isinstance(dishes, list) else []
        return []

    def apply_food_filters(dishes):
        filtered = []

        for dish in dishes:
            if not isinstance(dish, dict):
                continue

            veg_type = str(dish.get("veg_type", "")).lower()
            jain_friendly = bool(dish.get("jain_friendly", False))

            # Respect dietary preferences
            if diet == "veg" and veg_type != "veg":
                continue

            if diet == "eggetarian" and veg_type not in ("veg", "egg"):
                continue

            if diet == "jain" and not jain_friendly:
                continue

            # Respect allergen restrictions
            dish_allergens = dish.get("allergens", [])

            if isinstance(dish_allergens, str):
                try:
                    dish_allergens = json.loads(dish_allergens)
                except (TypeError, ValueError):
                    dish_allergens = [dish_allergens]

            dish_allergens = {
                str(item).strip().lower()
                for item in dish_allergens
            }

            restricted = {
                str(item).strip().lower()
                for item in (allergens or [])
            }

            if dish_allergens.intersection(restricted):
                continue

            filtered.append(dish)

        return filtered

    def group_restaurants(dishes):
        restaurant_map = {}

        for dish in dishes:
            restaurant_id = dish.get("restaurant_id")

            if not restaurant_id:
                continue

            if restaurant_id not in restaurant_map:
                restaurant_map[restaurant_id] = {
                    "id": restaurant_id,
                    "name": dish.get("restaurant_name", "Restaurant"),
                    "city": dish.get("restaurant_city", city),
                    "rating": dish.get("restaurant_rating", 0),
                    "cuisine": dish.get("restaurant_cuisine", ""),
                    "is_open": dish.get("restaurant_is_open", 0),
                    "matching_dishes": [],
                }

            restaurant_map[restaurant_id]["matching_dishes"].append(dish)

        restaurants = list(restaurant_map.values())

        restaurants.sort(
            key=lambda restaurant: max(
                [
                    float(dish.get("rating", 0))
                    for dish in restaurant["matching_dishes"]
                ] or [0]
            ),
            reverse=True,
        )

        return restaurants

    # First search the selected city
    local_result = call_tool(
        "search_dishes",
        {
            "dish_name": query,
            "city": city,
            "max_price": 100000,
            "jain_only": diet == "jain",
        },
    )

    local_dishes = apply_food_filters(extract_dishes(local_result))
    restaurants = group_restaurants(local_dishes)

    if restaurants:
        st.session_state.search_message = (
            f"Found {len(local_dishes)} matching dishes in {city}."
        )

    else:
        # Search all cities if the selected city has no suitable results
        other_result = call_tool(
            "search_dishes",
            {
                "dish_name": query,
                "max_price": 100000,
                "jain_only": diet == "jain",
            },
        )

        other_dishes = apply_food_filters(extract_dishes(other_result))

        other_dishes = [
            dish for dish in other_dishes
            if str(dish.get("restaurant_city", "")).strip().lower()
            != city.strip().lower()
        ]

        restaurants = group_restaurants(other_dishes)

        if restaurants:
            available_cities = sorted({
                str(item.get("city", "")).strip()
                for item in restaurants
                if item.get("city")
            })

            st.session_state.search_message = (
                f"{query} is not available in {city}. "
                f"Showing matching restaurants in: "
                f"{', '.join(available_cities)}."
            )
        else:
            st.session_state.search_message = (
                f"No suitable matches for {query} were found "
                "in the available cities."
            )

    st.session_state.search_query = query
    st.session_state.search_results = restaurants

    return restaurants


def load_restaurant_menu(restaurant_id):
    diet, allergens = get_profile_filters()

    result = call_tool(
        "get_menu",
        {
            "restaurant_id": restaurant_id,
            "veg_type": diet,
            "jain_only": diet == "jain",
            "max_price": get_budget(),
            "exclude_allergens": allergens,
        },
    )

    st.session_state.last_restaurant_id = restaurant_id
    st.session_state.last_menu = get_menu_items(result)

    return result



def open_restaurant_menu(restaurant):
    if isinstance(restaurant, dict):
        restaurant_id = (
            restaurant.get("restaurant_id")
            or restaurant.get("id")
            or restaurant.get("restaurantId")
        )
    else:
        restaurant_id = restaurant

    if not restaurant_id:
        st.error("Restaurant ID is missing.")
        return

    restaurant_id = str(restaurant_id)

    try:
        with st.spinner("Loading restaurant menu..."):
            result = load_restaurant_menu(restaurant_id)
            menu_items = get_menu_items(result)

        st.session_state.last_restaurant_id = restaurant_id
        st.session_state.last_menu = menu_items
        st.session_state.selected_restaurant = restaurant_id

        if st.session_state.navigation == "Genie Chat":
            matching_dishes = []

            for restaurant in st.session_state.chat_restaurants:
                rid = str(
                    restaurant.get("id")
                    or restaurant.get("restaurant_id")
                    or ""
                )

                if rid == restaurant_id:
                    matching_dishes = restaurant.get(
                        "matching_dishes", []
                    )
                    break

            matching_ids = {
                str(dish.get("id") or dish.get("dish_id"))
                for dish in matching_dishes
            }

            filtered_menu = [
                dish for dish in menu_items
                if str(
                    dish.get("id") or dish.get("dish_id")
                ) in matching_ids
            ]

            st.session_state.chat_menu = filtered_menu
            st.session_state.chat_menu_restaurant = restaurant_id

        else:
            st.session_state.navigation = "Search"

        st.rerun()

    except Exception as e:
        st.error(f"Could not load restaurant menu: {e}")


def display_restaurants(restaurants, key_prefix="restaurant"):
    if not restaurants:
        st.info("No matching restaurants found.")
        return

    st.write(f"Found **{len(restaurants)}** restaurants.")

    for start in range(0, len(restaurants), 2):
        cols = st.columns(2, gap="large")

        for offset, restaurant in enumerate(restaurants[start:start + 2]):
            if not isinstance(restaurant, dict):
                continue

            rid = str(
                restaurant.get("id")
                or restaurant.get("restaurant_id")
                or ""
            )

            name = restaurant.get("name", "Restaurant")
            cuisine = restaurant.get("cuisine", "Various cuisines")
            city = restaurant.get("city", get_city())
            rating = restaurant.get("rating", "N/A")
            matching_dishes = restaurant.get("matching_dishes", [])

            with cols[offset]:
                with st.container(border=True):
                    st.markdown(
                        f'<div class="restaurant-title">{html.escape(str(name))}</div>',
                        unsafe_allow_html=True,
                    )

                    st.caption(cuisine)
                    st.write(f"⭐ {rating} · 📍 {city}")

                    status = (
                        "🟢 Open"
                        if restaurant.get("is_open", True)
                        else "🔴 Closed"
                    )
                    st.write(status)

                    # Display matching food item images
                    if matching_dishes:
                        st.markdown("**Matching food items**")

                        for dish in matching_dishes[:3]:
                            dish_name = dish.get(
                                "name",
                                dish.get("dish_name", "Food item")
                            )

                            dish_price = dish.get("price", "N/A")
                            image_url = get_food_image(dish_name)

                            show_food_image(image_url)
                            st.write(f"**{dish_name}** · ₹{dish_price}")

                    if rid and st.button(
                        "View Menu",
                        key=f"{key_prefix}_view_{rid}_{start}_{offset}",
                        use_container_width=True,
                        type="primary",
                    ):
                        open_restaurant_menu(rid)

# =========================================================
# MENU ITEM DISPLAY
# =========================================================

def display_menu_cards(menu_items, key_prefix="dish"):
    if not menu_items:
        st.info("No menu items available.")
        return

    for start in range(0, len(menu_items), 4):
        cols = st.columns(4, gap="medium")

        for offset, dish in enumerate(menu_items[start:start + 4]):
            if not isinstance(dish, dict):
                continue

            dish_id = str(dish.get("id", dish.get("dish_id", "")))

            name = dish.get(
                "name",
                dish.get("dish_name", "Food item")
            )

            price = dish.get(
                "price",
                dish.get("price_inr", dish.get("cost", "N/A"))
            )

            image_url = get_food_image(name)

            with cols[offset]:
                with st.container(border=True):
                    show_food_image(image_url)

                    st.markdown(
                        f'<div class="food-name">{html.escape(str(name))}</div>',
                        unsafe_allow_html=True,
                    )

                    st.markdown(
                        f'<div class="price">₹{html.escape(str(price))}</div>',
                        unsafe_allow_html=True,
                    )

                    if dish_id and st.button(
                        "＋ Add to Cart",
                        key=f"{key_prefix}_add_{dish_id}_{start}_{offset}",
                        use_container_width=True,
                        type="primary",
                    ):
                        try:
                            call_tool(
                                "add_to_cart",
                                {
                                    "dish_id": dish_id,
                                    "quantity": 1,
                                },
                            )

                            st.session_state.last_dish_id = dish_id
                            st.session_state.preview_id = ""
                            st.session_state.cart_preview_result = None

                            st.success(f"{name} added to cart!")

                        except Exception as exc:
                            st.error(str(exc))


# =========================================================
# AUTHENTICATION
# =========================================================

def login_user(email, password):
    data = api_request(
        "POST",
        "/api/auth/login",
        {
            "email": email,
            "password": password,
        },
    )

    st.session_state.token = data.get("access_token", "")
    st.session_state.profile = data.get("profile", {})
    st.session_state.logged_in = bool(st.session_state.token)

    st.session_state.messages = [{
        "role": "assistant",
        "content": "Welcome back! What would you like to eat today?",
    }]


def signup_user(payload):
    data = api_request(
        "POST",
        "/api/auth/signup",
        payload,
    )

    st.session_state.token = data.get("access_token", "")
    st.session_state.profile = data.get("profile", {})
    st.session_state.logged_in = bool(st.session_state.token)

    st.session_state.messages = [{
        "role": "assistant",
        "content": "Welcome to Twiggy Genie! What are you craving?",
    }]


def logout():
    for key, value in DEFAULTS.items():
        st.session_state[key] = (
            value.copy() if isinstance(value, (dict, list)) else value
        )


# =========================================================
# CART AND ORDERS
# =========================================================


# =========================================================
# CART AND ORDERS
# =========================================================

def view_cart():
    return call_tool("view_cart")


def is_high_value_order():
    preview = st.session_state.get("cart_preview_result")

    if not isinstance(preview, dict):
        return False

    try:
        total = float(
            preview.get("total", preview.get("total_amount", 0))
        )
        return total > 2000
    except (TypeError, ValueError):
        return False


def preview_order():
    result = call_tool("preview_order")

    if isinstance(result, dict):
        confirmation_ids = result.get("confirmation_ids", [])

        # Support older single-restaurant preview responses.
        if not confirmation_ids and result.get("confirmation_id"):
            confirmation_ids = [result["confirmation_id"]]

        st.session_state.preview_ids = confirmation_ids
        st.session_state.preview_id = (
            confirmation_ids[0] if confirmation_ids else ""
        )

        st.session_state.cart_preview_result = result
        st.session_state.high_value_confirmation_pending = False
        st.session_state.high_value_confirmation_id = ""

    return result


def place_order(high_value_confirmed=False):

    confirmation_ids = st.session_state.get("preview_ids", [])

    if not confirmation_ids and st.session_state.get("preview_id"):
        confirmation_ids = [st.session_state.preview_id]

    if not confirmation_ids:
        raise RuntimeError("Please preview your order first.")

    if not get_delivery_address():
        raise RuntimeError(
            "Please add your delivery address in the Profile page."
        )

    preview = st.session_state.get("cart_preview_result") or {}
    is_high_value = float(preview.get("total", 0)) > 2000

    if is_high_value and not high_value_confirmed:
        raise RuntimeError(
            "Orders above Rs. 2,000 require additional confirmation."
        )

    if (
        is_high_value
        and st.session_state.get("high_value_confirmation_id")
        != st.session_state.preview_id
    ):
        raise RuntimeError(
            "Please confirm the current high-value order preview again."
        )

    result = call_tool(
        "place_order",
        {
            "confirmation_ids": confirmation_ids,
            "high_value_confirmed": high_value_confirmed
        }
    )

    if isinstance(result, dict) and result.get("orders"):
        st.session_state.last_order_id = result["orders"][0]["order_id"]

        st.session_state.preview_ids = []
        st.session_state.preview_id = ""
        st.session_state.high_value_confirmation_pending = False
        st.session_state.high_value_confirmation_id = ""
        st.session_state.cart_preview_result = None

    return result


# =========================================================
# CHAT HANDLER
# =========================================================
def extract_search_intent(text):
    text = str(text).strip()

    if not text:
        return {
            "search_query": "",
            "clarifying_question": None
        }

    try:
        prompt = f"""
        You are a food ordering assistant.
        Understand the user's food search.
        Extract the food name and price preferences.

        Return ONLY valid JSON:
        {{
            "search_query": "food name or cuisine",
            "clarifying_question": null
        }}

        User request: {text}
        """

        response = ask_gemini(prompt)

        result = json.loads(response)

        return {
            "search_query": result.get("search_query") or text,
            "clarifying_question": result.get("clarifying_question")
        }

    except Exception as e:
        print("Gemini intent error:", e)

        return {
            "search_query": text,
            "clarifying_question": None
        }

def handle_chat(user_text):
    text = user_text.strip()
    low = text.lower()

    if not text:
        return "Please tell me what you would like to eat."

    if low in ("hi", "hello", "hey", "start"):
        return "Hello! 👋 I'm Twiggy Genie. What would you like to eat today?"

    if low == "help":
        return (
            "Here are some things you can ask me:\n\n"
            "- Find biryani, pizza or dosa\n"
            "- Show a restaurant menu using `menu R076`\n"
            "- Add a dish using `add D1879 2`\n"
            "- View your cart using `cart`\n"
            "- Preview your order using `preview`\n"
            "- Track your order using `track`\n"
            "- Cancel your order using `cancel`"
        )

    if low in ("new order", "start new order", "clear cart", "start over"):
        result = call_tool("clear_cart")
        st.session_state.preview_id = ""
        st.session_state.last_menu = []
        st.session_state.cart_preview_result = None
        st.session_state.chat_menu = []
        st.session_state.chat_restaurants = []
        st.session_state.high_value_confirmation_pending = False
        st.session_state.high_value_confirmation_id = ""
        return result_message(result)

    if low in ("cart", "view cart", "show cart"):
        result = view_cart()
        return "Here is your latest cart:\n\n" + json.dumps(
            result, indent=2, ensure_ascii=False
        )

    if low in ("preview", "preview order", "checkout"):
        result = preview_order()
        st.session_state.cart_preview_result = result

        if isinstance(result, dict):
            try:
                total = float(
                    result.get("total", result.get("total_amount", 0))
                )
                if total > 2000:
                    return (
                        "Here is your order preview:\n\n"
                        + json.dumps(result, indent=2, ensure_ascii=False)
                        + "\n\n⚠️ Your order exceeds Rs. 2,000. "
                        "Please review the items and total carefully. "
                        "Reply YES to confirm the order, or NO to cancel."
                    )
            except (TypeError, ValueError):
                pass

        return "Here is your order preview:\n\n" + json.dumps(
            result, indent=2, ensure_ascii=False
        )

    # Cancel a pending high-value confirmation
    if low in ("no", "cancel confirmation"):
        if st.session_state.get("high_value_confirmation_pending", False):
            st.session_state.high_value_confirmation_pending = False
            st.session_state.high_value_confirmation_id = ""
            return (
                "Additional confirmation cancelled. "
                "Your cart has not been changed."
            )

        return "No pending confirmation. Your cart is unchanged."

    # First and second order confirmation
    if low in ("yes", "confirm", "place order", "confirm order"):

        if not st.session_state.get("preview_id"):
            return "Please preview your cart before confirming your order."

        if is_high_value_order():

            if not st.session_state.get(
                "high_value_confirmation_pending", False
            ):
                st.session_state.high_value_confirmation_pending = True
                st.session_state.high_value_confirmation_id = (
                    st.session_state.preview_id
                )

                return (
                    "⚠️ Your order total exceeds Rs. 2,000.\n\n"
                    "Please review the order carefully.\n\n"
                    "Do you explicitly confirm this high-value order? "
                    "Reply YES to proceed or NO to cancel."
                )

            if (
                st.session_state.get("high_value_confirmation_id")
                != st.session_state.preview_id
            ):
                st.session_state.high_value_confirmation_pending = False
                st.session_state.high_value_confirmation_id = ""
                return (
                    "Your order preview has changed. "
                    "Please preview your cart again."
                )

            result = place_order(high_value_confirmed=True)

        else:
            result = place_order(high_value_confirmed=False)

        return "Your order request has been submitted:\n\n" + json.dumps(
            result, indent=2, ensure_ascii=False
        )

    track_match = re.search(r"\btrack\s+(ORD[-\w]+)", text, re.I)

    if track_match:
        result = call_tool("track_order", {"order_id": track_match.group(1)})
        return "Order tracking details:\n\n" + json.dumps(
            result, indent=2, ensure_ascii=False
        )

    if low in ("track", "track order"):
        if not st.session_state.last_order_id:
            return "No recent order is available."
        result = call_tool(
            "track_order",
            {"order_id": st.session_state.last_order_id},
        )
        return "Order tracking details:\n\n" + json.dumps(
            result, indent=2, ensure_ascii=False
        )

    cancel_match = re.search(r"\bcancel\s+(ORD[-\w]+)", text, re.I)

    if cancel_match:
        result = call_tool(
            "cancel_order",
            {"order_id": cancel_match.group(1)},
        )
        return result_message(result)

    if low in ("cancel", "cancel order"):
        if not st.session_state.last_order_id:
            return "No recent order is available to cancel."
        result = call_tool(
            "cancel_order",
            {"order_id": st.session_state.last_order_id},
        )
        return result_message(result)

    menu_match = re.search(r"\bmenu\s+(R\d+)\b", text, re.I)

    if menu_match:
        restaurant_id = menu_match.group(1).upper()
        result = load_restaurant_menu(restaurant_id)
        st.session_state.chat_menu = get_menu_items(result)
        st.session_state.chat_menu_restaurant = restaurant_id
        return (
            f"Here is the menu for restaurant **{restaurant_id}**. "
            "You can add dishes to your cart below."
        )

    add_match = re.search(r"\badd\s+(D\d+)(?:\s+(\d+))?", text, re.I)

    if add_match:
        dish_id = add_match.group(1).upper()
        quantity = int(add_match.group(2) or 1)

        if not 1 <= quantity <= 20:
            return "Choose a quantity between 1 and 20."

        result = call_tool(
            "add_to_cart",
            {"dish_id": dish_id, "quantity": quantity},
        )
        st.session_state.last_dish_id = dish_id
        st.session_state.preview_id = ""
        st.session_state.cart_preview_result = None
        st.session_state.high_value_confirmation_pending = False
        st.session_state.high_value_confirmation_id = ""
        return result_message(result)

    if "make it two" in low or low in ("two", "make that 2"):
        if not st.session_state.last_dish_id:
            return "Please add a dish first."
        result = call_tool(
            "add_to_cart",
            {"dish_id": st.session_state.last_dish_id, "quantity": 2},
        )
        st.session_state.preview_id = ""
        st.session_state.cart_preview_result = None
        st.session_state.high_value_confirmation_pending = False
        st.session_state.high_value_confirmation_id = ""
        return result_message(result)

    
    # Continue with search and food-intent logic.
    intent = extract_search_intent(text)

    if intent.get("clarifying_question"):
        return intent["clarifying_question"]

    search_query = intent.get("search_query") or text

    # Detect a city explicitly mentioned by the user.
    known_cities = [
        "Hyderabad",
        "Bengaluru",
        "Bangalore",
        "Chennai",
        "Mumbai",
        "Delhi",
        "Pune",
        "Kolkata",
    ]

    requested_city = None
    lower_text = text.lower()

    for city_name in known_cities:
        if city_name.lower() in lower_text:
            requested_city = city_name
            break

    if requested_city == "Bangalore":
        requested_city = "Bengaluru"

    search_city = requested_city or get_city()

    # Detect a city explicitly mentioned by the user.
    city_aliases = {
        "Hyderabad": ["hyderabad", "hyd"],
        "Bengaluru": [
            "bengaluru", "benguluru", "bangalore",
            "bengalore", "banglore"
        ],
        "Chennai": ["chennai", "madras"],
        "Mumbai": ["mumbai", "bombay"],
        "Delhi": ["delhi", "new delhi"],
        "Pune": ["pune"],
        "Kolkata": ["kolkata", "calcutta"],
    }

    lower_text = text.lower()
    requested_city = None

    for city_name, aliases in city_aliases.items():
        for alias in aliases:
            if re.search(
                r"(?<!\w)" + re.escape(alias) + r"(?!\w)",
                lower_text
            ):
                requested_city = city_name
                break

        if requested_city:
            break

    search_city = requested_city or get_city()


    restaurants = search_restaurants(
        search_query,
        city_override=search_city,
    )

    st.session_state.chat_restaurants = restaurants
    st.session_state.chat_menu = []
    st.session_state.chat_menu_restaurant = ""

    if not restaurants:
        return (
            f"I couldn't find matching restaurants in {search_city}. "
            "Try another food or cuisine."
        )

    return (
        f"I found **{len(restaurants)} restaurants** in {search_city} "
        f"for your search: **{search_query}**.\n\n"
        "Explore the restaurant cards below and select **View Menu**."
    )



def run_chat_action(user_text):
    add_message("user", user_text)

    try:
        answer = handle_chat(user_text)
    except Exception as exc:
        answer = f"⚠️ {exc}"

    add_message("assistant", answer)


# =========================================================
# LOGIN SCREEN
# =========================================================

if not st.session_state.logged_in:

    st.markdown("""
    <div class="hero">
        <h1>Your cravings.<br>Our Genie.</h1>
        <p>Discover restaurants, explore menus and order your favourites.</p>
    </div>
    """, unsafe_allow_html=True)

    login_tab, signup_tab = st.tabs(["Login", "Create account"])

    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")

            submit = st.form_submit_button(
                "Login",
                type="primary",
                use_container_width=True,
            )

        if submit:
            try:
                login_user(email.strip(), password)
                st.rerun()
            except Exception as exc:
                st.error(str(exc))

    with signup_tab:
        with st.form("signup_form"):
            new_email = st.text_input("Email address")
            new_password = st.text_input(
                "Create password",
                type="password",
            )

            diet = st.selectbox(
                "Food preference",
                ["veg", "jain", "eggetarian", "nonveg"],
            )

            city = st.text_input("City", value="Hyderabad")
            address = st.text_area("Full delivery address")

            allergens = st.text_input(
                "Allergens to avoid",
                placeholder="peanut, tree_nut",
            )

            budget = st.number_input(
                "Default budget (₹)",
                min_value=1,
                max_value=100000,
                value=500,
            )

            submit_signup = st.form_submit_button(
                "Create account",
                type="primary",
                use_container_width=True,
            )

        if submit_signup:
            payload = {
                "email": new_email.strip(),
                "password": new_password,
                "diet": diet,
                "city": city.strip(),
                "address": address.strip(),
                "allergens": [
                    x.strip()
                    for x in allergens.split(",")
                    if x.strip()
                ],
                "budget": int(budget),
            }

            try:
                signup_user(payload)
                st.rerun()
            except Exception as exc:
                st.error(str(exc))

    st.stop()


# =========================================================
# SIDEBAR NAVIGATION
# =========================================================

pages = [
    ("🏠", "Home"),
    ("🍽️", "Menu"),
    ("🔎", "Search"),
    ("🤖", "Genie Chat"),
    ("🛒", "My Cart"),
    ("📦", "My Orders"),
    ("👤", "Profile"),
]

with st.sidebar:
    st.markdown(
        '<div class="brand">🍽️ twiggy<span>genie</span></div>',
        unsafe_allow_html=True,
    )

    st.caption("Good food. Great mood.")
    st.divider()
    st.markdown("### NAVIGATION")

    if st.session_state.navigation not in [
        page for _, page in pages
    ]:
        st.session_state.navigation = "Home"

    for icon, page_name in pages:
        is_active = st.session_state.navigation == page_name

        if st.button(
            f"{icon}  {page_name}",
            key=f"nav_{page_name}",
            type="primary" if is_active else "secondary",
            use_container_width=True,
        ):
            if st.session_state.navigation != page_name:
                st.session_state.navigation = page_name
                st.rerun()

    st.divider()
    st.markdown("### 📍 Delivery city")
    st.write(get_city())

    if st.button("🚪 Logout", use_container_width=True):
        logout()
        st.rerun()


selected_page = st.session_state.navigation


# =========================================================
# HOME PAGE
# =========================================================

if selected_page == "Home":

    city = html.escape(str(get_city()))

    st.html(f"""
    <div style="
        background: linear-gradient(110deg, #291c18, #593023, #a64c2d);
        padding: 42px 38px;
        border-radius: 24px;
        color: white;
        margin: 10px 0 30px;
        min-height: 260px;
        box-shadow: 0 8px 24px rgba(41,28,24,0.12);
    ">
        <div style="
            color: #f18a55;
            font-size: 13px;
            font-weight: 800;
            letter-spacing: 3px;
            margin-bottom: 16px;
        ">
            TWIGGY GENIE
        </div>

        <h1 style="
            color: white;
            font-family: 'Playfair Display', Georgia, serif;
            font-size: 43px;
            line-height: 1.15;
            margin: 0;
        ">
            Good food.<br>Great mood.
        </h1>

        <p style="
            color: #f5ddd2;
            font-size: 16px;
            margin-top: 14px;
            max-width: 480px;
            line-height: 1.6;
        ">
            Discover delicious meals, explore restaurants and let your
            food journey begin.
        </p>

        <div style="
            display: inline-block;
            background: rgba(255,255,255,0.16);
            color: white;
            padding: 9px 15px;
            border-radius: 20px;
            margin-top: 10px;
            font-size: 13px;
        ">
            📍 Delivering in {city}
        </div>
    </div>
    """)

    st.markdown("""
    <h2 style="
        color: #30221e;
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 28px;
        margin-bottom: 5px;
    ">
        What are you craving today?
    </h2>

    <p style="
        color: #9a877e;
        font-size: 14px;
        margin-top: 0;
    ">
        Find your favourite food and discover restaurants near you.
    </p>
    """, unsafe_allow_html=True)

    with st.form("home_search_form"):
        home_query = st.text_input(
            "Search food",
            placeholder="Try biryani, pizza, dosa, paneer...",
            label_visibility="collapsed",
        )

        home_search = st.form_submit_button(
            "🔎 Search restaurants",
            type="primary",
            use_container_width=True,
        )

    if home_search:
        if home_query.strip():
            st.session_state.search_query = home_query.strip()
            st.session_state.search_trigger = home_query.strip()
            st.session_state.navigation = "Search"
            st.rerun()
        else:
            st.warning("Please enter a food or cuisine to search.")

    st.markdown("<div style='height:15px'></div>", unsafe_allow_html=True)

    menu_col, genie_col = st.columns(2, gap="medium")

    with menu_col:
        if st.button(
            "🍽️ Explore Menu",
            type="primary",
            use_container_width=True,
            key="home_explore_menu",
        ):
            st.session_state.navigation = "Menu"
            st.rerun()

    with genie_col:
        if st.button(
            "🤖 Chat with Genie",
            use_container_width=True,
            key="home_chat_genie",
        ):
            st.session_state.navigation = "Genie Chat"
            st.rerun()

    st.markdown("<div style='height:25px'></div>", unsafe_allow_html=True)

    info1, info2, info3 = st.columns(3)

    with info1:
        st.markdown("### 🍛")
        st.markdown("**Explore Food**")
        st.caption("Discover delicious dishes.")

    with info2:
        st.markdown("### 🤖")
        st.markdown("**Ask Genie**")
        st.caption("Find food with your assistant.")

    with info3:
        st.markdown("### 🛵")
        st.markdown("**Easy Ordering**")
        st.caption("Order and track your meals.")


# =========================================================
# SEARCH PAGE
# =========================================================


elif selected_page == "Search":

    st.markdown(
        '<div class="section-title">🔎 Search food and restaurants</div>',
        unsafe_allow_html=True,
    )

    st.caption(
        "Search by actual dish name to find matching restaurants."
    )

    query_default = st.session_state.search_trigger

    if query_default:
        st.session_state.search_query = query_default
        st.session_state.search_trigger = ""

    with st.form("restaurant_search_form"):
        query = st.text_input(
            "What would you like?",
            value=st.session_state.search_query,
            placeholder="Chocolate brownie, biryani, pizza, dosa...",
        )

        search_submit = st.form_submit_button(
            "Search dishes",
            type="primary",
            use_container_width=True,
        )

    if search_submit:
        with st.spinner("Searching actual dishes in your city..."):
            try:
                st.session_state.selected_restaurant = ""
                st.session_state.last_menu = []
                st.session_state.last_restaurant_id = ""

                search_restaurants(query)

            except Exception as exc:
                st.error(f"Search failed: {exc}")

    if st.session_state.get("search_message"):
        if st.session_state.search_results:
            st.success(st.session_state.search_message)
        else:
            st.info(st.session_state.search_message)

    if st.session_state.search_results:

        st.markdown("### 🍽️ Matching dishes and restaurants")

        for restaurant in st.session_state.search_results:

            restaurant_name = restaurant.get("name", "Restaurant")
            restaurant_rating = restaurant.get("rating", "N/A")
            matching_dishes = restaurant.get("matching_dishes", [])

            with st.container(border=True):

                st.markdown(
                    f"### 🍴 {restaurant_name}"
                )

                st.caption(
                    f"📍 {restaurant.get('city', '')}  "
                    f"⭐ {restaurant_rating}"
                )

                for dish in matching_dishes:

                    col1, col2 = st.columns([3, 1])

                    with col1:
                        st.markdown(
                            f"**{dish.get('name', 'Dish')}**"
                        )

                        st.caption(
                            f"Preparation: "
                            f"{dish.get('prep_minutes', 'N/A')} minutes"
                        )

                    with col2:
                        st.markdown(
                            f"**₹{dish.get('price', 0)}**"
                        )

                        st.caption(
                            f"⭐ {dish.get('rating', 'N/A')}"
                        )

                    st.divider()

                if st.button(
                    "Explore restaurant menu",
                    key=f"explore_search_{restaurant.get('id')}",
                    use_container_width=True,
                    type="primary",
                ):
                    st.session_state.selected_restaurant = restaurant.get("id")
                    st.session_state.last_menu = []
                    st.session_state.last_restaurant_id = ""
                    st.rerun()

    if st.session_state.selected_restaurant:

        st.divider()
        rid = st.session_state.selected_restaurant

        st.markdown(f"### 🍴 Restaurant menu — {rid}")

        if st.session_state.last_restaurant_id == rid:

            if st.session_state.last_menu:
                display_menu_cards(
                    st.session_state.last_menu,
                    key_prefix=f"search_{rid}",
                )
            else:
                st.info(
                    "No menu items were returned for this restaurant "
                    "with your current food preferences and budget."
                )

        else:
            if st.button(
                "Load restaurant menu",
                type="primary",
                use_container_width=True,
            ):
                try:
                    with st.spinner("Loading restaurant menu..."):
                        load_restaurant_menu(rid)
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

        if st.button("← Back to restaurant results"):
            st.session_state.selected_restaurant = ""
            st.session_state.last_menu = []
            st.session_state.last_restaurant_id = ""
            st.rerun()



# =========================================================
# MENU PAGE
# =========================================================

elif selected_page == "Menu":

    st.markdown(
        '<div class="section-title">🍽️ Explore Our Menu</div>',
        unsafe_allow_html=True,
    )

    st.caption(
        "Discover your favourite dishes. Prices shown are starting prices."
    )

    for start in range(0, len(FOOD_ITEMS), 4):
        cols = st.columns(4, gap="medium")

        for offset, item in enumerate(FOOD_ITEMS[start:start + 4]):
            with cols[offset]:
                with st.container(border=True):
                    show_food_image(get_food_image(item["name"]), height=IMAGE_HEIGHT)

                    st.markdown(
                        f'<div class="food-name">{html.escape(item["name"])}</div>',
                        unsafe_allow_html=True,
                    )

                    st.markdown(
                        f'<div class="food-description">{html.escape(item["description"])}</div>',
                        unsafe_allow_html=True,
                    )

                    st.markdown(
                        f'<div class="food-price">{html.escape(item["price"])}</div>',
                        unsafe_allow_html=True,
                    )

                    if st.button(
                        "Explore restaurants",
                        key=f"menu_explore_{start}_{offset}",
                        use_container_width=True,
                        type="primary",
                    ):
                        st.session_state.search_query = item["search"]
                        st.session_state.search_trigger = item["search"]
                        st.session_state.navigation = "Search"
                        st.rerun()


# =========================================================
# GENIE CHAT PAGE
# =========================================================

elif selected_page == "Genie Chat":

    st.markdown(
        '<div class="section-title">🤖 Chat with Twiggy Genie</div>',
        unsafe_allow_html=True,
    )

    st.caption(
        "Ask Genie to find food, view menus and manage your orders."
    )

    if not st.session_state.messages:
        st.session_state.messages.append({
            "role": "assistant",
            "content": "Welcome back! 👋 What would you like to eat today?",
        })

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Message Twiggy Genie...")

    if prompt:
        add_message("user", prompt)

        try:
            answer = handle_chat(prompt)
        except Exception as exc:
            answer = f"⚠️ {exc}"

        add_message("assistant", answer)
        st.rerun()

    if st.session_state.chat_restaurants:
        st.divider()
        st.markdown("### 🍴 Restaurants found")

        display_restaurants(
            st.session_state.chat_restaurants,
            key_prefix="chat",
        )

    if st.session_state.chat_menu:
        st.divider()

        st.markdown(
            f"### 🍽️ Menu — {st.session_state.chat_menu_restaurant}"
        )

        display_menu_cards(
            st.session_state.chat_menu,
            key_prefix="chat_menu",
        )

    st.divider()
    st.markdown("### Quick actions")

    quick_cols = st.columns(4)

    quick_actions = [
        ("🍛 Biryani", "biryani"),
        ("🍕 Pizza", "pizza"),
        ("🛒 Cart", "cart"),
        ("📋 Preview", "preview"),
    ]

    for index, (label, command) in enumerate(quick_actions):
        with quick_cols[index]:
            if st.button(label, use_container_width=True):
                run_chat_action(command)
                st.rerun()


# =========================================================
# MY CART PAGE
# =========================================================


elif selected_page == "My Cart":

    st.markdown(
        '<div class="section-title">🛒 My Cart</div>',
        unsafe_allow_html=True,
    )

    st.caption("Review your selected items before checkout.")

    if st.button("Refresh cart", type="primary"):
        st.rerun()

    try:
        cart = view_cart()

        if isinstance(cart, dict):
            items = cart.get("items", cart.get("cart_items", []))
        else:
            items = []

        if items:
            st.markdown("### Your Cart Items")

            for item in items:
                if not isinstance(item, dict):
                    continue

                name = item.get(
                    "name",
                    item.get("dish_name", item.get("dish_id", "Food item")),
                )
                quantity = item.get("quantity", 1)
                price = item.get("price", item.get("price_inr", ""))

                st.markdown(
                    f"**{name}** × {quantity} "
                    + (f"— ₹{price}" if price != "" else "")
                )

            for key in ("subtotal", "total", "total_amount"):
                if key in cart:
                    st.markdown(f"### Cart Total: ₹{cart[key]}")
                    break

        else:
            st.info("Your cart is empty. Explore the menu to add dishes.")

        st.divider()

        if st.button(
            "Preview Order",
            type="primary",
            use_container_width=True,
        ):
            try:
                result = preview_order()
                st.session_state.cart_preview_result = result
                st.rerun()
            except Exception as exc:
                st.error(f"Preview failed: {exc}")

        preview_result = st.session_state.get(
            "cart_preview_result"
        )

        if preview_result:
            st.markdown("### 🧾 Order Preview")

            restaurants = preview_result.get("restaurants", [])

            for restaurant in restaurants:
                st.markdown(
                    f"#### 🍽️ {restaurant.get('restaurant', 'Restaurant')}"
                )

                for item in restaurant.get("items", []):
                    st.write(
                        f"• {item.get('dish_name', 'Dish')} "
                        f"× {item.get('quantity', 1)} "
                        f"— ₹{item.get('subtotal', 0)}"
                    )

                st.write(
                    f"**Restaurant Total: ₹{restaurant.get('total', 0)}**"
                )

                st.divider()

            st.markdown(
                f"### 💰 Combined Total: ₹{preview_result.get('total', 0)}"
            )

            st.caption(
                f"Number of restaurants: "
                f"{preview_result.get('restaurant_count', len(restaurants))}"
            )

            st.info("Please review your order before confirming.")

        if (
            st.session_state.get("preview_ids")
            or st.session_state.get("preview_id")
        ):
            st.warning("Your order preview is ready for confirmation.")

            if st.button(
                "Confirm and Place Order",
                type="primary",
                use_container_width=True,
            ):
                try:
                    result = place_order()

                    if isinstance(result, dict) and result.get("orders"):
                        st.success("All restaurant orders placed successfully!")

                        st.write(
                            f"Restaurants ordered: "
                            f"{result.get('order_count', len(result['orders']))}"
                        )

                        st.write(
                            f"Combined Total: ₹{result.get('total', 0)}"
                        )

                        for order in result["orders"]:
                            st.markdown(
                                f"**Order ID:** `{order.get('order_id')}`"
                            )
                            st.write(
                                f"Restaurant: {order.get('restaurant_name', order.get('restaurant_id', 'N/A'))}"
                            )
                            st.write(
                                f"Status: {order.get('status', 'N/A')}"
                            )
                            st.write(
                                f"Amount: ₹{order.get('total', 0)}"
                            )

                    else:
                        st.error(
                            "The order response did not contain confirmed order details."
                        )
                        st.json(result)

                except Exception as exc:
                    st.error(f"Order placement failed: {exc}")

        if st.button(
            "Start New Order",
            use_container_width=True,
        ):
            try:
                call_tool("clear_cart")

                st.session_state.preview_id = ""
                st.session_state.preview_ids = []
                st.session_state.cart_preview_result = None
                st.session_state.high_value_confirmation_pending = False
                st.session_state.high_value_confirmation_id = ""

                st.success("Your cart has been cleared.")
                st.rerun()

            except Exception as exc:
                st.error(str(exc))

    except Exception as exc:
        st.error(str(exc))

# =========================================================
# MY ORDERS PAGE
# =========================================================

elif selected_page == "My Orders":

    st.markdown(
        '<div class="section-title">📦 My Orders</div>',
        unsafe_allow_html=True,
    )

    st.caption("View, track and cancel your food orders.")

    if st.button("Refresh orders", type="primary"):
        st.rerun()

    try:
        orders_response = api_request(
            "GET",
            "/api/orders",
            token=st.session_state.token,
        )

        orders = (
            orders_response.get("orders", [])
            if isinstance(orders_response, dict)
            else []
        )

        if not orders:
            st.info("You haven't placed any orders yet.")

        else:
            st.success(f"Total orders: {len(orders)}")

            for order in orders:
                order_id = order.get("order_id", "Unknown")
                restaurant = order.get(
                    "restaurant_name", "Restaurant"
                )
                status = order.get("status", "UNKNOWN")
                total = order.get("total", 0)
                created_at = order.get("created_at", "")

                with st.expander(
                    f"{restaurant} | {order_id} | {status}",
                    expanded=True,
                ):
                    st.write(f"**Order ID:** `{order_id}`")
                    st.write(f"**Restaurant:** {restaurant}")
                    st.write(f"**Amount:** ₹{total}")
                    st.write(f"**Status:** {status}")
                    st.write(f"**Ordered on:** {created_at}")

                    st.markdown("**Items**")

                    for item in order.get("items", []):
                        st.write(
                            f"- {item.get('dish_name', item.get('dish_id'))} "
                            f"× {item.get('quantity', 1)} "
                            f"— ₹{item.get('subtotal', 0)}"
                        )

                    col1, col2 = st.columns(2)

                    with col1:
                        if st.button(
                            "Track order",
                            key=f"track_{order_id}",
                            use_container_width=True,
                        ):
                            try:
                                tracking = api_request(
                                    "GET",
                                    f"/api/orders/{order_id}",
                                    token=st.session_state.token,
                                )

                                st.session_state[
                                    f"tracking_{order_id}"
                                ] = tracking

                            except Exception as exc:
                                st.error(f"Tracking failed: {exc}")

                    with col2:
                        if status not in ["CANCELLED", "DELIVERED"]:
                            if st.button(
                                "Cancel order",
                                key=f"cancel_{order_id}",
                                use_container_width=True,
                            ):
                                st.session_state[
                                    f"confirm_cancel_{order_id}"
                                ] = True

                    # Readable tracking details
                    tracking = st.session_state.get(
                        f"tracking_{order_id}"
                    )

                    if tracking:
                        st.markdown("### 📍 Order Tracking")
                        st.success("Tracking details loaded successfully!")

                        st.write(
                            f"**Order ID:** {tracking.get('order_id', order_id)}"
                        )
                        st.write(
                            f"**Restaurant:** {tracking.get('restaurant', 'N/A')}"
                        )
                        st.write(
                            f"**Order Status:** {tracking.get('status', 'UNKNOWN')}"
                        )
                        st.write(
                            f"**Total Amount:** ₹{tracking.get('total', 0)}"
                        )
                        st.write(
                            f"**Ordered At:** {tracking.get('created_at', 'N/A')}"
                        )

                        st.markdown("**Ordered Items**")

                        for item in tracking.get("items", []):
                            st.write(
                                f"- {item.get('dish_name', 'Dish')} "
                                f"× {item.get('quantity', 1)} "
                                f"— ₹{item.get('subtotal', 0)}"
                            )

                    # Cancellation confirmation
                    if st.session_state.get(
                        f"confirm_cancel_{order_id}", False
                    ):
                        st.warning(
                            f"Are you sure you want to cancel {order_id}?"
                        )

                        if st.button(
                            "Yes, cancel this order",
                            key=f"yes_cancel_{order_id}",
                            type="primary",
                        ):
                            try:
                                cancellation = api_request(
                                    "POST",
                                    f"/api/orders/{order_id}/cancel",
                                    token=st.session_state.token,
                                )

                                st.success(
                                    cancellation.get(
                                        "message",
                                        "Cancellation request completed.",
                                    )
                                )

                                st.session_state[
                                    f"confirm_cancel_{order_id}"
                                ] = False

                                st.rerun()

                            except Exception as exc:
                                st.error(
                                    f"Cancellation failed: {exc}"
                                )

                        if st.button(
                            "Keep order",
                            key=f"keep_{order_id}",
                        ):
                            st.session_state[
                                f"confirm_cancel_{order_id}"
                            ] = False

                            st.rerun()

    except Exception as exc:
        st.error(f"Unable to load your orders: {exc}")

# =========================================================
# PROFILE PAGE
# =========================================================

elif selected_page == "Profile":

    st.markdown(
        '<div class="section-title">👤 My Profile</div>',
        unsafe_allow_html=True,
    )

    profile = st.session_state.profile or {}

    st.markdown("### Food preferences")

    st.write("**Email:**", profile.get("email", "Not available"))
    st.write("**Diet:**", profile.get("diet", "Not set"))
    st.write("**Budget:**", f"₹{profile.get('budget', 'Not set')}")
    st.write("**City:**", profile.get("city", "Not set"))

    allergens = profile.get("allergens", [])

    if isinstance(allergens, list):
        allergens_text = ", ".join(allergens)
    else:
        allergens_text = str(allergens or "")

    st.write(
        "**Allergens to avoid:**",
        allergens_text or "None specified",
    )

    st.divider()
    st.markdown("### 📍 Delivery address")

    with st.form("profile_address_form"):
        city = st.text_input(
            "City",
            value=get_city(),
        )

        address = st.text_area(
            "Delivery address",
            value=get_delivery_address(),
            placeholder="House number, street, area, landmark...",
        )

        save_address = st.form_submit_button(
            "Save address for this session",
            type="primary",
        )

    if save_address:
        if not city.strip() or not address.strip():
            st.error("Enter both city and address.")
        else:
            updated = st.session_state.profile.copy()
            updated["city"] = city.strip()

            st.session_state.profile = updated
            st.session_state.delivery_address_override = address.strip()

            st.success("Delivery address updated for this session.")

    st.caption(
        "This editor updates the current session only. "
        "It does not change the saved address in your account database."
    )

    st.divider()

    if st.button("Refresh profile"):
        try:
            refreshed = api_request(
                "GET",
                "/api/profile",
                token=st.session_state.token,
            )

            if isinstance(refreshed, dict) and "profile" in refreshed:
                refreshed = refreshed["profile"]

            st.session_state.profile = refreshed

            st.success("Profile refreshed.")
            st.rerun()

        except Exception as exc:
            st.error(str(exc))


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.markdown("""
<div style="text-align:center;padding:15px;color:#987e72;">
    <b style="color:#e85d35;">🍽️ Twiggy Genie</b><br>
    Your food ordering companion<br>
    <span class="small-note">
        Commerce API · Authenticated MCP · Rule-based Genie
    </span>
</div>
""", unsafe_allow_html=True)
