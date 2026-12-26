
import csv
import re
import time
import requests
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"

INPUT_FILE = DATASET_DIR / "dishes.csv"
BASE_OUTPUT = DATASET_DIR / "base_dish_images.csv"
OUTPUT_FILE = DATASET_DIR / "dish_images.csv"

API_URL = "https://api.openverse.org/v1/images/"

# Prefer openly reusable image licences.
LICENSES = "cc0,by,by-sa"

ALIASES = {
    "Aloo Paratha": ["Indian aloo paratha"],
    "Bhel Puri": ["Indian bhel puri chaat"],
    "Butter Chicken": ["Indian butter chicken curry"],
    "Chettinad Chicken": ["South Indian Chettinad chicken curry"],
    "Chicken Kathi Roll": ["Indian chicken kathi roll"],
    "Chilli Paneer": ["Indo Chinese chilli paneer"],
    "Chocolate Brownie": ["chocolate brownie dessert"],
    "Chole Bhature": ["Indian chole bhature"],
    "Crab Masala": ["Indian crab masala curry"],
    "Dabeli": ["Gujarati kutchi dabeli"],
    "Dal Makhani": ["Indian dal makhani"],
    "Egg Biryani": ["Indian egg biryani"],
    "Egg Fried Rice": ["egg fried rice"],
    "Fish Fry": ["Indian fish fry"],
    "Fruit Custard": ["Indian fruit custard dessert"],
    "Grilled Chicken Bowl": ["grilled chicken rice bowl"],
    "Gulab Jamun": ["Indian gulab jamun dessert"],
    "Hyderabadi Chicken Biryani": [
        "Hyderabadi chicken dum biryani"
    ],
    "Idli Sambar": ["South Indian idli sambar"],
    "Jeera Rice": ["Indian jeera rice cumin rice"],
    "Kadai Paneer": ["Indian kadai paneer"],
    "Kung Pao Chicken": ["Kung Pao chicken Chinese food"],
    "Lemon Rice": ["South Indian lemon rice"],
    "Masala Dosa": ["South Indian masala dosa"],
    "Medu Vada": ["South Indian medu vada"],
    "Millet Khichdi": ["Indian millet khichdi"],
    "Mutton Biryani": ["Indian mutton biryani"],
    "Mysore Masala Dosa": ["Mysore masala dosa"],
    "Paneer Biryani": ["Indian paneer biryani"],
    "Paneer Butter Masala": ["Indian paneer butter masala"],
    "Paneer Tikka Salad": ["paneer tikka salad"],
    "Pani Puri": ["Indian pani puri golgappa"],
    "Pav Bhaji": ["Mumbai pav bhaji"],
    "Peanut Chikki": ["Indian peanut chikki"],
    "Prawn Curry": ["Indian prawn curry"],
    "Quinoa Salad": ["quinoa salad food"],
    "Rasmalai": ["Indian rasmalai dessert"],
    "Rava Upma": ["South Indian rava upma"],
    "Rogan Josh": ["Kashmiri rogan josh curry"],
    "Schezwan Fried Rice": ["Schezwan fried rice"],
    "Sprouts Chaat": ["Indian sprouts chaat"],
    "Vada Pav": ["Mumbai vada pav"],
    "Veg Dum Biryani": ["Indian vegetable dum biryani"],
    "Veg Hakka Noodles": ["vegetable Hakka noodles"],
    "Veg Manchurian": ["Indo Chinese vegetable manchurian"],
    "Veg Thali (Coastal)": ["South Indian coastal vegetarian thali"],
}

session = requests.Session()
session.headers.update({
    "User-Agent": "TwiggyGenieFoodCatalogue/1.0 (educational project)"
})


def base_name(name):
    return re.sub(
        r"\s*\((Regular|Large|Special|Combo)\)$",
        "",
        str(name or "").strip(),
        flags=re.IGNORECASE
    ).strip()


def empty_result(dish):
    return {
        "dish_name": dish,
        "image_url": "",
        "source_title": "",
        "source_page": "",
        "creator": "",
        "license": "",
        "attribution": "",
        "match_status": "not_found"
    }


def search_openverse(dish):
    queries = [dish] + ALIASES.get(dish, [])

    for search_query in queries:
        try:
            response = session.get(
                API_URL,
                params={
                    "q": search_query,
                    "page_size": 20,
                    "license": LICENSES
                },
                timeout=30
            )
            response.raise_for_status()

            results = response.json().get("results", [])

            for item in results:
                image_url = item.get("url", "")
                title = item.get("title", "")
                license_code = item.get("license", "").lower()

                if not image_url.startswith("https://"):
                    continue

                if license_code not in ("cc0", "by", "by-sa"):
                    continue

                return {
                    "dish_name": dish,
                    "image_url": image_url,
                    "source_title": title,
                    "source_page": item.get(
                        "foreign_landing_url", ""
                    ),
                    "creator": item.get("creator", ""),
                    "license": (
                        license_code.upper()
                        + " "
                        + str(item.get("license_version", ""))
                    ).strip(),
                    "attribution": item.get("attribution", ""),
                    "match_status": "candidate_review"
                }

            time.sleep(0.4)

        except requests.RequestException as error:
            print(f"Openverse error for {dish}: {error}")
            time.sleep(2)

    return empty_result(dish)


def main():
    with open(
        INPUT_FILE, "r", encoding="utf-8-sig", newline=""
    ) as file:
        dishes = list(csv.DictReader(file))

    unique_dishes = sorted(set(
        base_name(row.get("name", ""))
        for row in dishes
        if row.get("name", "").strip()
    ))

    print("Total menu records:", len(dishes))
    print("Unique base dishes:", len(unique_dishes))

    image_map = {}

    for index, dish in enumerate(unique_dishes, start=1):
        print(f"\nSearching {index}/{len(unique_dishes)}: {dish}")

        result = search_openverse(dish)
        image_map[dish] = result

        print("Status:", result["match_status"])

        if result["source_title"]:
            print("Image:", result["source_title"])
            print("Licence:", result["license"])

    base_fields = [
        "dish_name",
        "image_url",
        "source_title",
        "source_page",
        "creator",
        "license",
        "attribution",
        "match_status"
    ]

    with open(
        BASE_OUTPUT, "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=base_fields)
        writer.writeheader()

        for dish in unique_dishes:
            writer.writerow(image_map[dish])

    output_fields = [
        "dish_id",
        "restaurant_id",
        "dish_name",
        "base_dish_name",
        "image_url",
        "source_title",
        "source_page",
        "creator",
        "license",
        "attribution",
        "match_status"
    ]

    with open(
        OUTPUT_FILE, "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=output_fields)
        writer.writeheader()

        for row in dishes:
            original_name = row.get("name", "").strip()
            base = base_name(original_name)
            result = image_map.get(base, empty_result(base))

            writer.writerow({
                "dish_id": row.get("id", ""),
                "restaurant_id": row.get("restaurant_id", ""),
                "dish_name": original_name,
                "base_dish_name": base,
                "image_url": result["image_url"],
                "source_title": result["source_title"],
                "source_page": result["source_page"],
                "creator": result["creator"],
                "license": result["license"],
                "attribution": result["attribution"],
                "match_status": result["match_status"]
            })

    found = sum(
        1 for result in image_map.values()
        if result["image_url"]
    )

    print("\n========== SUMMARY ==========")
    print("Menu records:", len(dishes))
    print("Unique dishes:", len(unique_dishes))
    print("Images found:", found)
    print("Images not found:", len(unique_dishes) - found)
    print("Base catalogue:", BASE_OUTPUT)
    print("Full catalogue:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
