"""Fetch 100+ real multi-angle products & download actual product photos locally."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit
import json
import shutil
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
IMG_ROOT = ROOT / "static" / "images" / "products"
SEED_SQL = ROOT / "seed_data.sql"
DEMO_JS = ROOT / "static" / "demo_catalog.js"

# Map raw DummyJSON categories into clean storefront categories
CATEGORY_GROUPS = {
    "laptops": ("Laptops & Tablets", "laptops-tablets"),
    "tablets": ("Laptops & Tablets", "laptops-tablets"),
    "smartphones": ("Smartphones", "smartphones"),
    "mobile-accessories": ("Tech Accessories", "tech-accessories"),
    "mens-watches": ("Watches", "watches"),
    "womens-watches": ("Watches", "watches"),
    "mens-shoes": ("Footwear", "footwear"),
    "womens-shoes": ("Footwear", "footwear"),
    "mens-shirts": ("Fashion & Apparel", "fashion-apparel"),
    "tops": ("Fashion & Apparel", "fashion-apparel"),
    "womens-dresses": ("Fashion & Apparel", "fashion-apparel"),
    "womens-bags": ("Bags & Sunglasses", "bags-sunglasses"),
    "sunglasses": ("Bags & Sunglasses", "bags-sunglasses"),
    "womens-jewellery": ("Jewellery", "jewellery"),
    "furniture": ("Home & Furniture", "home-furniture"),
    "home-decoration": ("Home & Furniture", "home-furniture"),
    "kitchen-accessories": ("Kitchen", "kitchen"),
    "sports-accessories": ("Sports & Outdoors", "sports-outdoors"),
    "fragrances": ("Beauty & Fragrances", "beauty-fragrances"),
    "beauty": ("Beauty & Fragrances", "beauty-fragrances"),
    "skin-care": ("Beauty & Fragrances", "beauty-fragrances"),
    "groceries": ("Pantry & Groceries", "pantry-groceries"),
    "motorcycle": ("Automotive & Bikes", "automotive-bikes"),
    "vehicle": ("Automotive & Bikes", "automotive-bikes"),
}

ANGLE_LABELS = ["Front / Main", "Angle 2", "Angle 3", "Angle 4", "Detail View"]


def _safe_url(url: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, quote(parts.path), parts.query, parts.fragment))


def _fetch_bytes(url: str) -> bytes:
    req = urllib.request.Request(_safe_url(url), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read()


def main() -> None:
    print("Fetching real product catalog from DummyJSON...")
    raw = _fetch_bytes("https://dummyjson.com/products?limit=0")
    payload = json.loads(raw.decode("utf-8"))
    all_products = payload["products"]

    # Prefer items with >= 2 real angle photos
    multi_products = [p for p in all_products if len(p.get("images", [])) >= 2]
    print(f"Found {len(multi_products)} real products with multiple angle photos.")

    # Clean out old layout SVG images
    if IMG_ROOT.exists():
        shutil.rmtree(IMG_ROOT)
    IMG_ROOT.mkdir(parents=True, exist_ok=True)

    # Prepare download jobs
    download_jobs = []
    products = []
    categories_seen: dict[str, str] = {}

    for idx, item in enumerate(multi_products, start=1):
        raw_cat = item.get("category", "misc")
        cname, cslug = CATEGORY_GROUPS.get(
            raw_cat, (raw_cat.replace("-", " ").title(), raw_cat)
        )
        categories_seen[cslug] = cname

        sku = (item.get("sku") or f"SHOP-{idx:03d}").strip().upper().replace(" ", "-")
        # Ensure unique SKU
        if any(p["sku"] == sku for p in products):
            sku = f"{sku}-{idx}"

        stock = max(5, int(item.get("stock") or 25))
        price = round(float(item.get("price") or 19.99), 2)
        title = item["title"].strip()

        sku_dir = IMG_ROOT / sku
        sku_dir.mkdir(parents=True, exist_ok=True)

        img_urls = item["images"][:5]
        prod_record = {
            "id": idx,
            "name": title,
            "sku": sku,
            "price": price,
            "stock": stock,
            "category_name": cname,
            "category_slug": cslug,
            "images": [],
        }
        products.append(prod_record)

        for order, img_url in enumerate(img_urls, start=1):
            ext = Path(urlsplit(img_url).path).suffix.lower() or ".webp"
            if ext not in (".webp", ".jpg", ".jpeg", ".png"):
                ext = ".webp"
            filename = f"angle_{order}{ext}"
            dest = sku_dir / filename
            label = ANGLE_LABELS[order - 1] if order - 1 < len(ANGLE_LABELS) else f"Angle {order}"
            download_jobs.append((prod_record, img_url, dest, f"static/images/products/{sku}/{filename}", label, order))

    print(f"Downloading {len(download_jobs)} real product photos...")
    ok_count = 0
    fail_count = 0

    def _worker(job):
        prod_record, url, dest, rel_url, label, order = job
        data = _fetch_bytes(url)
        dest.write_bytes(data)
        return prod_record, rel_url, label, order

    with ThreadPoolExecutor(max_workers=16) as pool:
        futures = {pool.submit(_worker, job): job for job in download_jobs}
        for fut in as_completed(futures):
            job = futures[fut]
            try:
                prod_record, rel_url, label, order = fut.result()
                prod_record["images"].append({
                    "angle_label": label,
                    "image_url": rel_url,
                    "display_order": order,
                })
                ok_count += 1
            except Exception as exc:
                fail_count += 1
                print(f"WARN failed {job[1]}: {exc}")

    # Keep only products that successfully downloaded >= 2 angles (or >= 1) and sort angles
    final_products = []
    for p in products:
        p["images"].sort(key=lambda x: x["display_order"])
        if len(p["images"]) >= 1:
            final_products.append(p)

    # Re-index IDs cleanly and re-number display_order
    for new_id, p in enumerate(final_products, start=1):
        p["id"] = new_id
        for order, img in enumerate(p["images"], start=1):
            img["display_order"] = order
            img["angle_label"] = ANGLE_LABELS[order - 1] if order - 1 < len(ANGLE_LABELS) else f"Angle {order}"

    print(f"Downloaded {ok_count} photos ({fail_count} failed). Final catalog: {len(final_products)} products.")
    assert len(final_products) >= 100, f"Expected >= 100 products, got {len(final_products)}"

    ordered_cats = sorted(categories_seen.items(), key=lambda kv: kv[1])
    cat_id_map = {slug: i + 1 for i, (slug, _) in enumerate(ordered_cats)}
    for p in final_products:
        p["category_id"] = cat_id_map[p["category_slug"]]

    # Build seed_data.sql
    lines = [
        f"-- ShopCore DB - Real Multi-Angle Catalog ({len(final_products)} products, {ok_count} photos)",
        "-- Note: Inserting into order_items automatically triggers decrement_stock().",
        "",
        "BEGIN;",
        "",
        "-- Categories",
        "INSERT INTO categories (name, slug) VALUES",
    ]
    lines.append(
        ",\n".join(
            f"    ('{cname.replace(chr(39), chr(39)*2)}', '{slug}')"
            for slug, cname in ordered_cats
        )
        + "\nON CONFLICT (slug) DO NOTHING;"
    )
    lines.extend([
        "",
        "-- Users",
        "INSERT INTO users (name, email, password_hash, role) VALUES",
        "    ('Alice Johnson', 'alice@example.com', '$2b$12$examplehashalice000000000000000000000000000000000', 'customer'),",
        "    ('Bob Smith', 'bob@example.com', '$2b$12$examplehashbob00000000000000000000000000000000000', 'customer'),",
        "    ('Admin User', 'admin@shopcore.local', '$2b$12$examplehashadmin000000000000000000000000000000000', 'admin')",
        "ON CONFLICT (email) DO NOTHING;",
        "",
        f"-- Products ({len(final_products)} items)",
        "INSERT INTO products (name, sku, price, stock, category_id) VALUES",
    ])
    prod_values = []
    for p in final_products:
        pname = p["name"].replace("'", "''")
        prod_values.append(
            f"    ('{pname}', '{p['sku']}', {p['price']:.2f}, {p['stock']}, "
            f"(SELECT id FROM categories WHERE slug = '{p['category_slug']}'))"
        )
    lines.append(",\n".join(prod_values) + "\nON CONFLICT (sku) DO NOTHING;")

    lines.extend([
        "",
        "-- Multi-angle Product Images",
        "INSERT INTO product_images (product_id, angle_label, image_url, display_order) VALUES",
    ])
    img_values = []
    for p in final_products:
        for img in p["images"]:
            img_values.append(
                f"    ((SELECT id FROM products WHERE sku = '{p['sku']}'), "
                f"'{img['angle_label']}', '{img['image_url']}', {img['display_order']})"
            )
    lines.append(",\n".join(img_values) + "\nON CONFLICT (product_id, angle_label) DO NOTHING;")

    first_sku = final_products[0]["sku"]
    second_sku = final_products[1]["sku"]
    first_price = final_products[0]["price"]
    second_price = final_products[1]["price"]

    lines.extend([
        "",
        "-- User Addresses",
        "INSERT INTO user_addresses (user_id, label, street, city, state, postal_code, country, is_default)",
        "SELECT u.id, 'Home', '123 Maple Street', 'Seattle', 'WA', '98101', 'USA', TRUE",
        "FROM users u",
        "WHERE u.email = 'alice@example.com'",
        "  AND NOT EXISTS (SELECT 1 FROM user_addresses ua WHERE ua.user_id = u.id);",
        "",
        "-- Sample Order",
        "DO $$",
        "DECLARE",
        "    v_user_id    INT;",
        "    v_addr_id    INT;",
        "    v_order_id   INT;",
        "    v_prod1_id   INT;",
        "    v_prod2_id   INT;",
        "    v_subtotal   NUMERIC;",
        "    v_final_tot  NUMERIC;",
        "BEGIN",
        "    SELECT id INTO v_user_id FROM users WHERE email = 'alice@example.com';",
        "    SELECT id INTO v_addr_id FROM user_addresses WHERE user_id = v_user_id LIMIT 1;",
        f"    SELECT id INTO v_prod1_id FROM products WHERE sku = '{first_sku}';",
        f"    SELECT id INTO v_prod2_id FROM products WHERE sku = '{second_sku}';",
        "",
        "    IF v_user_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM orders WHERE user_id = v_user_id) THEN",
        "        INSERT INTO orders (user_id, address_id, total, status)",
        "        VALUES (v_user_id, v_addr_id, 0, 'paid')",
        "        RETURNING id INTO v_order_id;",
        "",
        "        INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES",
        f"            (v_order_id, v_prod1_id, 1, {first_price:.2f}),",
        f"            (v_order_id, v_prod2_id, 2, {second_price:.2f});",
        "",
        "        v_subtotal := calculate_order_total(v_order_id);",
        "        v_final_tot := apply_discount(v_subtotal);",
        "",
        "        UPDATE orders SET total = v_final_tot WHERE id = v_order_id;",
        "",
        "        INSERT INTO payments (order_id, amount, status, provider_ref)",
        "        VALUES (v_order_id, v_final_tot, 'completed', 'PAY-SEED-1001');",
        "    END IF;",
        "END $$;",
        "",
        "COMMIT;",
        "",
    ])
    SEED_SQL.write_text("\n".join(lines), encoding="utf-8")

    demo_categories = [
        {"id": i + 1, "name": cname, "slug": slug} for i, (slug, cname) in enumerate(ordered_cats)
    ]
    DEMO_JS.write_text(
        "window.SHOPCORE_DEMO_CATEGORIES = "
        + json.dumps(demo_categories, indent=2)
        + ";\nwindow.SHOPCORE_DEMO_PRODUCTS = "
        + json.dumps(final_products, indent=2)
        + ";\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
