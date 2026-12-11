"""Download real daily-use grocery & kitchen photos and seed TrueChoice Minutes (10-min delivery)."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit
import json
import shutil
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
IMG_ROOT = ROOT / "static" / "images" / "minutes"
MINUTES_SQL = ROOT / "minutes_seed.sql"
DEMO_MINUTES_JS = ROOT / "static" / "demo_minutes.js"

MINUTES_CATEGORIES = [
    ("Fresh Vegetables", "min-vegetables"),
    ("Fresh Fruits", "min-fruits"),
    ("Dairy, Eggs & Staples", "min-dairy-staples"),
    ("Beverages & Treats", "min-beverages-treats"),
    ("Daily Kitchen & Utensils", "min-kitchen-utensils"),
    ("Household & Pet Care", "min-household-pet"),
]

# Curated mapping from DummyJSON title -> (category_slug, display_name, unit_label, price_inr, mrp_inr, offer_label)
CURATED_ITEMS = {
    # Fresh Vegetables
    "Cucumber": ("min-vegetables", "Fresh Green Cucumber", "500 g", 29.0, 40.0, "Farm Fresh • 10 Min"),
    "Green Bell Pepper": ("min-vegetables", "Green Capsicum (Bell Pepper)", "250 g", 44.0, 60.0, "Fresh Harvest"),
    "Green Chili Pepper": ("min-vegetables", "Fresh Green Chillies", "100 g", 19.0, 28.0, None),
    "Potatoes": ("min-vegetables", "Fresh Farm Potatoes", "1 kg", 36.0, 48.0, "Daily Saver"),
    "Red Onions": ("min-vegetables", "Nashik Red Onions", "1 kg", 48.0, 65.0, "Best Seller"),
    "Lemon": ("min-vegetables", "Juicy Yellow Lemons", "6 pcs", 28.0, 40.0, None),

    # Fresh Fruits
    "Apple": ("min-fruits", "Crisp Red Apples", "4 pcs (500 g)", 149.0, 195.0, "Winter Fresh"),
    "Kiwi": ("min-fruits", "Imported Green Kiwi", "3 pcs", 119.0, 155.0, "Immunity Boost"),
    "Mulberry": ("min-fruits", "Fresh Mulberries Pack", "200 g", 139.0, 180.0, "Seasonal Pick"),
    "Strawberry": ("min-fruits", "Sweet Strawberries Box", "250 g", 159.0, 220.0, "Xmas Berry Deal"),

    # Dairy, Eggs & Staples
    "Eggs": ("min-dairy-staples", "Farm Fresh White Eggs", "6 pcs", 54.0, 68.0, "Morning Essential"),
    "Milk": ("min-dairy-staples", "Fresh Toned Milk", "1 L", 66.0, 72.0, None),
    "Rice": ("min-dairy-staples", "Royal Basmati Rice", "1 kg", 115.0, 150.0, "Festive Biryani Pick"),
    "Cooking Oil": ("min-dairy-staples", "Refined Sunflower Cooking Oil", "1 L", 165.0, 210.0, "Pantry Saver"),
    "Honey Jar": ("min-dairy-staples", "Pure Forest Honey", "500 g", 249.0, 320.0, "Winter Wellness"),
    "Protein Powder": ("min-dairy-staples", "Whey Protein Daily Jar", "500 g", 899.0, 1199.0, "New Year Fitness"),

    # Beverages & Treats
    "Nescafe Coffee": ("min-beverages-treats", "Instant Classic Coffee Jar", "100 g", 265.0, 315.0, "Winter Warmth"),
    "Juice": ("min-beverages-treats", "Cold-Pressed Fruit Juice", "1 L", 110.0, 140.0, None),
    "Soft Drinks": ("min-beverages-treats", "Chilled Party Soft Drink", "750 ml", 45.0, 50.0, "Party Pack"),
    "Water": ("min-beverages-treats", "Natural Mineral Water", "1 L", 20.0, 25.0, None),
    "Ice Cream": ("min-beverages-treats", "Creamy Vanilla & Berry Tub", "500 ml", 215.0, 275.0, "Holiday Dessert"),

    # Daily Kitchen & Utensils
    "Bamboo Spatula": ("min-kitchen-utensils", "Eco Bamboo Cooking Spatula", "1 pc", 99.0, 149.0, None),
    "Black Aluminium Cup": ("min-kitchen-utensils", "Matte Insulated Kitchen Mug", "350 ml", 199.0, 299.0, "33% OFF"),
    "Black Whisk": ("min-kitchen-utensils", "Stainless Balloon Whisk", "1 pc", 129.0, 179.0, None),
    "Boxed Blender": ("min-kitchen-utensils", "Compact Countertop Blender", "1 unit", 1899.0, 2699.0, "Christmas Kitchen Deal"),
    "Carbon Steel Wok": ("min-kitchen-utensils", "Non-Stick Carbon Steel Kadai", "28 cm", 799.0, 1199.0, "Top Kitchen Pick"),
    "Chopping Board": ("min-kitchen-utensils", "Heavy-Duty Chopping Board", "1 pc", 299.0, 449.0, "33% OFF"),
    "Citrus Squeezer Yellow": ("min-kitchen-utensils", "Manual Lemon & Citrus Squeezer", "1 pc", 149.0, 219.0, None),
    "Egg Slicer": ("min-kitchen-utensils", "Precision Wire Egg Slicer", "1 pc", 119.0, 169.0, None),
    "Fine Mesh Strainer": ("min-kitchen-utensils", "Fine Mesh Tea & Soup Strainer", "1 pc", 139.0, 199.0, None),
    "Fork": ("min-kitchen-utensils", "Stainless Dinner Fork Set", "4 pcs", 179.0, 249.0, None),
    "Glass": ("min-kitchen-utensils", "Crystal Clear Drinking Glass", "2 pcs", 229.0, 299.0, "Party Essential"),
    "Grater Black": ("min-kitchen-utensils", "4-Side Steel Box Grater", "1 pc", 189.0, 269.0, None),
    "Hand Blender": ("min-kitchen-utensils", "Electric Hand Immersion Blender", "1 unit", 1199.0, 1699.0, "Festive Cooking"),
    "Ice Cube Tray": ("min-kitchen-utensils", "Silicone Easy-Release Ice Tray", "1 pc", 99.0, 149.0, None),
    "Kitchen Sieve": ("min-kitchen-utensils", "Stainless Flour & Atta Sieve", "1 pc", 169.0, 239.0, None),
    "Knife": ("min-kitchen-utensils", "Sharp Chef Kitchen Knife", "1 pc", 249.0, 349.0, "Chef's Choice"),
    "Lunch Box": ("min-kitchen-utensils", "Leak-Proof 3-Compartment Tiffin", "1 pc", 349.0, 499.0, "Office & School"),
    "Mug Tree Stand": ("min-kitchen-utensils", "Wooden 6-Hook Mug Holder", "1 pc", 399.0, 549.0, None),
    "Pan": ("min-kitchen-utensils", "Non-Stick Everyday Fry Pan", "24 cm", 649.0, 949.0, "32% OFF"),
    "Plate": ("min-kitchen-utensils", "Ceramic Everyday Dinner Plate", "2 pcs", 299.0, 399.0, None),
    "Red Tongs": ("min-kitchen-utensils", "Silicone Tip Kitchen Tongs", "1 pc", 149.0, 199.0, None),
    "Silver Pot With Glass Cap": ("min-kitchen-utensils", "Steel Curry Saucepan with Lid", "2 L", 749.0, 1099.0, "Holiday Cookware"),
    "Slotted Turner": ("min-kitchen-utensils", "Slotted Dosa & Flipper Turner", "1 pc", 129.0, 189.0, None),
    "Spice Rack": ("min-kitchen-utensils", "Revolving 12-Jar Masala Rack", "1 set", 599.0, 899.0, "Kitchen Makeover"),
    "Spoon": ("min-kitchen-utensils", "Stainless Table Spoon Set", "6 pcs", 189.0, 249.0, None),
    "Tray": ("min-kitchen-utensils", "Guest Serving Tray", "1 pc", 249.0, 349.0, None),
    "Wooden Rolling Pin": ("min-kitchen-utensils", "Solid Wood Roti Belan", "1 pc", 159.0, 229.0, None),
    "Yellow Peeler": ("min-kitchen-utensils", "Quick Vegetable & Fruit Peeler", "1 pc", 79.0, 119.0, None),

    # Household & Pet Care
    "Tissue Paper Box": ("min-household-pet", "Soft Facial Tissue Box", "100 pulls", 75.0, 99.0, "Daily Essential"),
    "Cat Food": ("min-household-pet", "Ocean Fish Cat Food Pack", "400 g", 185.0, 225.0, None),
    "Dog Food": ("min-household-pet", "Chicken & Rice Dog Meal", "1 kg", 299.0, 360.0, None),
}


def _safe_url(url: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, quote(parts.path), parts.query, parts.fragment))


def _fetch_bytes(url: str) -> bytes:
    req = urllib.request.Request(_safe_url(url), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read()


def main() -> None:
    print("Fetching grocery & kitchen catalog metadata from DummyJSON...")
    raw = _fetch_bytes("https://dummyjson.com/products?limit=0")
    all_products = json.loads(raw.decode("utf-8"))["products"]

    if IMG_ROOT.exists():
        shutil.rmtree(IMG_ROOT)
    IMG_ROOT.mkdir(parents=True, exist_ok=True)

    minutes_products = []
    download_jobs = []

    idx = 0
    for item in all_products:
        title = item.get("title", "").strip()
        if title not in CURATED_ITEMS:
            continue
        idx += 1
        cslug, display_name, unit_label, price_inr, mrp_inr, offer_label = CURATED_ITEMS[title]
        sku = f"MIN-{idx:03d}"
        stock = max(25, int(item.get("stock") or 60))
        rating = round(float(item.get("rating") or 4.5), 1)
        discount_pct = round(((mrp_inr - price_inr) / mrp_inr) * 100) if mrp_inr > price_inr else 0

        sku_dir = IMG_ROOT / sku
        sku_dir.mkdir(parents=True, exist_ok=True)

        cname = dict((s, n) for n, s in MINUTES_CATEGORIES)[cslug]
        prod_record = {
            "sku": sku,
            "name": display_name,
            "price": price_inr,
            "mrp": mrp_inr,
            "discount_percent": discount_pct,
            "offer_label": offer_label,
            "unit_label": unit_label,
            "delivery_eta_mins": 10,
            "stock": stock,
            "category_name": cname,
            "category_slug": cslug,
            "store_section": "minutes",
            "avg_rating": rating,
            "review_count": 1,
            "images": [],
        }
        minutes_products.append(prod_record)

        for order, img_url in enumerate(item.get("images", [])[:4], start=1):
            ext = Path(urlsplit(img_url).path).suffix.lower() or ".webp"
            if ext not in (".webp", ".jpg", ".jpeg", ".png"):
                ext = ".webp"
            filename = f"angle_{order}{ext}"
            dest = sku_dir / filename
            label = "Front / Main" if order == 1 else f"Angle {order}"
            download_jobs.append((prod_record, img_url, dest, f"static/images/minutes/{sku}/{filename}", label, order))

    print(f"Downloading {len(download_jobs)} Minutes product photos...")
    ok_count = 0

    def _worker(job):
        prod_record, url, dest, rel_url, label, order = job
        dest.write_bytes(_fetch_bytes(url))
        return prod_record, rel_url, label, order

    with ThreadPoolExecutor(max_workers=16) as pool:
        futures = [pool.submit(_worker, job) for job in download_jobs]
        for fut in as_completed(futures):
            try:
                prod_record, rel_url, label, order = fut.result()
                prod_record["images"].append({
                    "angle_label": label,
                    "image_url": rel_url,
                    "display_order": order,
                })
                ok_count += 1
            except Exception as exc:
                print(f"WARN photo failed: {exc}")

    for p in minutes_products:
        p["images"].sort(key=lambda x: x["display_order"])

    # Build minutes_seed.sql
    lines = [
        f"-- TrueChoice Minutes (10-Min Hyperlocal Daily Essentials: {len(minutes_products)} products, {ok_count} photos)",
        "BEGIN;",
        "",
        "INSERT INTO categories (name, slug, store_section) VALUES",
        ",\n".join(
            f"    ('{cname.replace(chr(39), chr(39)*2)}', '{slug}', 'minutes')"
            for cname, slug in MINUTES_CATEGORIES
        )
        + "\nON CONFLICT (slug) DO UPDATE SET store_section = 'minutes';",
        "",
        "INSERT INTO products (name, sku, price, mrp, offer_label, unit_label, delivery_eta_mins, stock, category_id) VALUES",
    ]
    prod_vals = []
    for p in minutes_products:
        pname = p["name"].replace("'", "''")
        olabel = f"'{p['offer_label'].replace(chr(39), chr(39)*2)}'" if p["offer_label"] else "NULL"
        ulabel = f"'{p['unit_label']}'"
        prod_vals.append(
            f"    ('{pname}', '{p['sku']}', {p['price']:.2f}, {p['mrp']:.2f}, {olabel}, {ulabel}, 10, {p['stock']}, "
            f"(SELECT id FROM categories WHERE slug = '{p['category_slug']}'))"
        )
    lines.append(",\n".join(prod_vals) + "\nON CONFLICT (sku) DO UPDATE SET price = EXCLUDED.price, mrp = EXCLUDED.mrp, offer_label = EXCLUDED.offer_label, unit_label = EXCLUDED.unit_label, delivery_eta_mins = 10;")

    lines.extend([
        "",
        "INSERT INTO product_images (product_id, angle_label, image_url, display_order) VALUES",
    ])
    img_vals = []
    for p in minutes_products:
        for img in p["images"]:
            img_vals.append(
                f"    ((SELECT id FROM products WHERE sku = '{p['sku']}'), '{img['angle_label']}', '{img['image_url']}', {img['display_order']})"
            )
    lines.append(",\n".join(img_vals) + "\nON CONFLICT (product_id, angle_label) DO NOTHING;")

    lines.extend([
        "",
        "INSERT INTO product_reviews (product_id, user_id, rating, title, comment) VALUES",
    ])
    rev_vals = []
    for p in minutes_products:
        rev_vals.append(
            f"    ((SELECT id FROM products WHERE sku = '{p['sku']}'), "
            f"(SELECT id FROM users WHERE email = 'alice@example.com'), 5, 'Super fast 10-min delivery!', "
            f"'Delivered fresh within 10 minutes in clean packaging.')"
        )
    lines.append(",\n".join(rev_vals) + "\nON CONFLICT (product_id, user_id) DO NOTHING;")
    lines.extend(["", "COMMIT;", ""])

    MINUTES_SQL.write_text("\n".join(lines), encoding="utf-8")

    demo_cats = [
        {"id": 100 + i, "name": cname, "slug": slug, "store_section": "minutes"}
        for i, (cname, slug) in enumerate(MINUTES_CATEGORIES, start=1)
    ]
    for i, p in enumerate(minutes_products, start=1001):
        p["id"] = i
        p["category_id"] = 101

    DEMO_MINUTES_JS.write_text(
        "window.TRUECHOICE_MINUTES_CATEGORIES = "
        + json.dumps(demo_cats, indent=2)
        + ";\nwindow.TRUECHOICE_MINUTES_PRODUCTS = "
        + json.dumps(minutes_products, indent=2)
        + ";\n",
        encoding="utf-8",
    )
    print(f"Generated {len(minutes_products)} Minutes products with {ok_count} real photos.")


if __name__ == "__main__":
    main()
