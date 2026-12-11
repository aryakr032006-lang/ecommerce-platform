"""Apply Christmas & New Year 2027 festive offers, item discounts, and holiday coupons."""

from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent.parent
DEMO_JS = ROOT / "static" / "demo_catalog.js"
SEED_SQL = ROOT / "seed_data.sql"

COUPONS = [
    ("XMAS25", 25.0, 3000.0, 4000.0, True),
    ("NEWYEAR27", 20.0, 5000.0, 5000.0, True),
    ("SANTA15", 15.0, 1000.0, 1500.0, True),
    ("SAVE10", 10.0, 2000.0, 1500.0, True),
    ("WELCOME15", 15.0, 1000.0, 2000.0, True),
    ("MEGA20", 20.0, 8000.0, 5000.0, True),
]

FESTIVE_TIERS = [
    ("Christmas Special", 0.20),
    ("New Year '27 Flash", 0.25),
    ("Santa's Gift Pick", 0.15),
    ("Year-End Clearance", 0.30),
    ("Holiday Bonus Deal", 0.18),
]


def _load_demo_js() -> tuple[list, list]:
    text = DEMO_JS.read_text(encoding="utf-8")
    cat_marker = "window.TRUECHOICE_DEMO_CATEGORIES = "
    prod_marker = ";\nwindow.TRUECHOICE_DEMO_PRODUCTS = "
    coup_marker = ";\nwindow.TRUECHOICE_DEMO_COUPONS = "
    start = text.index(cat_marker) + len(cat_marker)
    mid1 = text.index(prod_marker)
    mid2 = text.index(coup_marker)
    categories = json.loads(text[start:mid1])
    products = json.loads(text[mid1 + len(prod_marker) : mid2])
    return categories, products


def main() -> None:
    categories, products = _load_demo_js()
    updated_products = []
    seed_reviews = []
    offer_count = 0

    for idx, p in enumerate(products, start=1):
        mrp = float(p["mrp"])
        # Derive base pre-festive selling price cleanly from MRP if re-run
        base_price = float(p["price"])
        if p.get("offer_label"):
            # Avoid compounding discounts if script is re-run
            price = base_price
            offer_label = p["offer_label"]
        elif idx % 4 != 0:
            # ~75% of catalog (87 items) gets a dedicated Christmas / New Year offer!
            offer_label, extra_cut = FESTIVE_TIERS[(idx - 1) % len(FESTIVE_TIERS)]
            price = float(max(99, round(base_price * (1.0 - extra_cut))))
        else:
            offer_label = None
            price = base_price

        if offer_label:
            offer_count += 1

        discount_pct = round(((mrp - price) / mrp) * 100) if mrp > price else 0
        for r in p.get("reviews", []):
            seed_reviews.append((p["sku"], r["user_email"], r["rating"], r["title"], r["comment"]))

        updated_products.append({
            **p,
            "price": price,
            "mrp": mrp,
            "discount_percent": discount_pct,
            "offer_label": offer_label,
        })

    # Rebuild seed_data.sql
    lines = [
        f"-- TrueChoice DB - Christmas & New Year 2027 Festive INR Catalog ({len(updated_products)} products)",
        "BEGIN;",
        "",
        "-- Categories",
        "INSERT INTO categories (name, slug) VALUES",
        ",\n".join(
            f"    ('{c['name'].replace(chr(39), chr(39)*2)}', '{c['slug']}')"
            for c in categories
        )
        + "\nON CONFLICT (slug) DO NOTHING;",
        "",
        "-- Users",
        "INSERT INTO users (name, email, password_hash, role) VALUES",
        "    ('Alice Johnson', 'alice@example.com', '$2b$12$examplehashalice000000000000000000000000000000000', 'customer'),",
        "    ('Bob Smith', 'bob@example.com', '$2b$12$examplehashbob00000000000000000000000000000000000', 'customer'),",
        "    ('Admin User', 'admin@truechoice.local', '$2b$12$examplehashadmin000000000000000000000000000000000', 'admin')",
        "ON CONFLICT (email) DO NOTHING;",
        "",
        "-- Festive & Standard Coupons",
        "INSERT INTO coupons (code, discount_percent, min_order_amount, max_discount, is_active) VALUES",
        ",\n".join(
            f"    ('{code}', {pct:.2f}, {min_amt:.2f}, {max_disc:.2f}, {'TRUE' if active else 'FALSE'})"
            for code, pct, min_amt, max_disc, active in COUPONS
        )
        + "\nON CONFLICT (code) DO NOTHING;",
        "",
        f"-- Products ({len(updated_products)} items in INR with Festive Offers)",
        "INSERT INTO products (name, sku, price, mrp, offer_label, stock, category_id) VALUES",
    ]

    prod_values = []
    for p in updated_products:
        pname = p["name"].replace("'", "''")
        olabel = f"'{p['offer_label'].replace(chr(39), chr(39)*2)}'" if p["offer_label"] else "NULL"
        prod_values.append(
            f"    ('{pname}', '{p['sku']}', {p['price']:.2f}, {p['mrp']:.2f}, {olabel}, {p['stock']}, "
            f"(SELECT id FROM categories WHERE slug = '{p['category_slug']}'))"
        )
    lines.append(",\n".join(prod_values) + "\nON CONFLICT (sku) DO NOTHING;")

    lines.extend([
        "",
        "-- Multi-angle Product Images",
        "INSERT INTO product_images (product_id, angle_label, image_url, display_order) VALUES",
    ])
    img_values = []
    for p in updated_products:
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

    first_sku = updated_products[0]["sku"]
    second_sku = updated_products[1]["sku"]
    first_price = updated_products[0]["price"]
    second_price = updated_products[1]["price"]

    lines.extend([
        "",
        "-- User Addresses",
        "INSERT INTO user_addresses (user_id, label, street, city, state, postal_code, country, is_default)",
        "SELECT u.id, 'Home', '12 MG Road, Indiranagar', 'Bengaluru', 'Karnataka', '560038', 'India', TRUE",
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
        "window.TRUECHOICE_DEMO_CATEGORIES = "
        + json.dumps(categories, indent=2)
        + ";\nwindow.TRUECHOICE_DEMO_PRODUCTS = "
        + json.dumps(updated_products, indent=2)
        + ";\nwindow.TRUECHOICE_DEMO_COUPONS = "
        + json.dumps(demo_coupons, indent=2)
        + ";\n",
        encoding="utf-8",
    )
    print(f"Applied festive offers to {offer_count}/{len(updated_products)} products with {len(COUPONS)} coupons.")


if __name__ == "__main__":
    main()
