"""Convert the 116-product catalog to Indian Rupees (INR), add MRP, reviews, and coupons."""

from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent.parent
DEMO_JS = ROOT / "static" / "demo_catalog.js"
SEED_SQL = ROOT / "seed_data.sql"

USD_TO_INR = 85.0

COUPONS = [
    ("SAVE10", 10.0, 2000.0, 1500.0, True),
    ("WELCOME15", 15.0, 1000.0, 2000.0, True),
    ("MEGA20", 20.0, 8000.0, 5000.0, True),
]

REVIEW_TEMPLATES = [
    (5, "Value for money!", "Great build quality and fast delivery. Works as expected."),
    (4, "Solid purchase", "Good finish and looks just like the photos from all angles."),
    (5, "Highly recommended", "Exceeded expectations for this price in India. Worth every rupee."),
    (4, "Nice product", "Packaging was secure and quality is very reliable."),
]


def _load_demo_js() -> tuple[list, list]:
    text = DEMO_JS.read_text(encoding="utf-8")
    cat_marker = "window.SHOPCORE_DEMO_CATEGORIES = "
    prod_marker = ";\nwindow.SHOPCORE_DEMO_PRODUCTS = "
    start = text.index(cat_marker) + len(cat_marker)
    mid = text.index(prod_marker)
    end = text.rindex(";")
    categories = json.loads(text[start:mid])
    products = json.loads(text[mid + len(prod_marker) : end])
    return categories, products


def main() -> None:
    categories, products = _load_demo_js()

    # Convert USD -> INR cleanly (or skip if already converted > 20000 for cheap items? Check marker!)
    # Our previous run stored USD prices (e.g. Calvin Klein CK One = 49.99).
    converted_products = []
    seed_reviews = []

    for idx, p in enumerate(products, start=1):
        # Convert price to clean INR integer (e.g., $49.99 * 85 -> ₹4,249)
        raw_inr = round(float(p["price"]) * USD_TO_INR)
        price_inr = float(max(99, raw_inr))
        markup = 1.15 + ((idx % 4) * 0.05)  # 15% to 30% higher MRP
        mrp_inr = float(round((price_inr * markup) / 10) * 10 - 1)
        if mrp_inr <= price_inr:
            mrp_inr = price_inr + 100.0

        discount_pct = round(((mrp_inr - price_inr) / mrp_inr) * 100)

        # Create 1-2 seeded reviews per product (Alice & Bob)
        r1 = REVIEW_TEMPLATES[idx % len(REVIEW_TEMPLATES)]
        r2 = REVIEW_TEMPLATES[(idx + 1) % len(REVIEW_TEMPLATES)]
        prod_reviews = [
            {
                "user_email": "alice@example.com",
                "user_name": "Alice Johnson",
                "rating": r1[0],
                "title": r1[1],
                "comment": r1[2],
            }
        ]
        if idx % 2 == 0:
            prod_reviews.append({
                "user_email": "bob@example.com",
                "user_name": "Bob Smith",
                "rating": r2[0],
                "title": r2[1],
                "comment": r2[2],
            })

        avg_rating = round(sum(r["rating"] for r in prod_reviews) / len(prod_reviews), 1)
        for r in prod_reviews:
            seed_reviews.append((p["sku"], r["user_email"], r["rating"], r["title"], r["comment"]))

        p_new = {
            **p,
            "price": price_inr,
            "mrp": mrp_inr,
            "discount_percent": discount_pct,
            "avg_rating": avg_rating,
            "review_count": len(prod_reviews),
            "reviews": prod_reviews,
        }
        converted_products.append(p_new)

    # Rebuild seed_data.sql in INR
    lines = [
        f"-- ShopCore DB - INR Catalog ({len(converted_products)} products, multi-angle photos, reviews, coupons)",
        "BEGIN;",
        "",
        "-- Categories",
        "INSERT INTO categories (name, slug) VALUES",
    ]
    lines.append(
        ",\n".join(
            f"    ('{c['name'].replace(chr(39), chr(39)*2)}', '{c['slug']}')"
            for c in categories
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
        "-- Coupons",
        "INSERT INTO coupons (code, discount_percent, min_order_amount, max_discount, is_active) VALUES",
        ",\n".join(
            f"    ('{code}', {pct:.2f}, {min_amt:.2f}, {max_disc:.2f}, {'TRUE' if active else 'FALSE'})"
            for code, pct, min_amt, max_disc, active in COUPONS
        )
        + "\nON CONFLICT (code) DO NOTHING;",
        "",
        f"-- Products ({len(converted_products)} items in INR)",
        "INSERT INTO products (name, sku, price, mrp, stock, category_id) VALUES",
    ])

    prod_values = []
    for p in converted_products:
        pname = p["name"].replace("'", "''")
        prod_values.append(
            f"    ('{pname}', '{p['sku']}', {p['price']:.2f}, {p['mrp']:.2f}, {p['stock']}, "
            f"(SELECT id FROM categories WHERE slug = '{p['category_slug']}'))"
        )
    lines.append(",\n".join(prod_values) + "\nON CONFLICT (sku) DO NOTHING;")

    lines.extend([
        "",
        "-- Multi-angle Product Images",
        "INSERT INTO product_images (product_id, angle_label, image_url, display_order) VALUES",
    ])
    img_values = []
    for p in converted_products:
        for img in p["images"]:
            img_values.append(
                f"    ((SELECT id FROM products WHERE sku = '{p['sku']}'), "
                f"'{img['angle_label']}', '{img['image_url']}', {img['display_order']})"
            )
    lines.append(",\n".join(img_values) + "\nON CONFLICT (product_id, angle_label) DO NOTHING;")

    lines.extend([
        "",
        "-- Verified Product Reviews",
        "INSERT INTO product_reviews (product_id, user_id, rating, title, comment) VALUES",
    ])
    rev_values = []
    for sku, email, rating, title, comment in seed_reviews:
        t = title.replace("'", "''")
        c = comment.replace("'", "''")
        rev_values.append(
            f"    ((SELECT id FROM products WHERE sku = '{sku}'), "
            f"(SELECT id FROM users WHERE email = '{email}'), {rating}, '{t}', '{c}')"
        )
    lines.append(",\n".join(rev_values) + "\nON CONFLICT (product_id, user_id) DO NOTHING;")

    first_sku = converted_products[0]["sku"]
    second_sku = converted_products[1]["sku"]
    first_price = converted_products[0]["price"]
    second_price = converted_products[1]["price"]

    lines.extend([
        "",
        "-- User Addresses (Indian shipping address)",
        "INSERT INTO user_addresses (user_id, label, street, city, state, postal_code, country, is_default)",
        "SELECT u.id, 'Home', '12 MG Road, Indiranagar', 'Bengaluru', 'Karnataka', '560038', 'India', TRUE",
        "FROM users u",
        "WHERE u.email = 'alice@example.com'",
        "  AND NOT EXISTS (SELECT 1 FROM user_addresses ua WHERE ua.user_id = u.id);",
        "",
        "-- Sample Order in INR",
        "DO $$",
        "DECLARE",
        "    v_user_id    INT;",
        "    v_addr_id    INT;",
        "    v_order_id   INT;",
        "    v_prod1_id   INT;",
        "    v_prod2_id   INT;",
        "    v_subtotal   NUMERIC;",
        "    v_final_tot  NUMERIC;",
        "    v_discount   NUMERIC;",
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
        "        v_discount := v_subtotal - v_final_tot;",
        "",
        "        UPDATE orders SET total = v_final_tot, discount_amount = v_discount WHERE id = v_order_id;",
        "",
        "        INSERT INTO payments (order_id, amount, payment_method, status, provider_ref)",
        "        VALUES (v_order_id, v_final_tot, 'UPI', 'completed', 'UPI-SEED-1001');",
        "    END IF;",
        "END $$;",
        "",
        "COMMIT;",
        "",
    ])

    SEED_SQL.write_text("\n".join(lines), encoding="utf-8")

    demo_coupons = [
        {
            "code": code,
            "discount_percent": pct,
            "min_order_amount": min_amt,
            "max_discount": max_disc,
            "is_active": active,
        }
        for code, pct, min_amt, max_disc, active in COUPONS
    ]
    DEMO_JS.write_text(
        "window.SHOPCORE_DEMO_CATEGORIES = "
        + json.dumps(categories, indent=2)
        + ";\nwindow.SHOPCORE_DEMO_PRODUCTS = "
        + json.dumps(converted_products, indent=2)
        + ";\nwindow.SHOPCORE_DEMO_COUPONS = "
        + json.dumps(demo_coupons, indent=2)
        + ";\n",
        encoding="utf-8",
    )
    print(f"Converted {len(converted_products)} products to INR with {len(seed_reviews)} reviews and {len(COUPONS)} coupons.")


if __name__ == "__main__":
    main()
