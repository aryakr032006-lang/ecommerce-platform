-- TrueChoice DB - E-Commerce Database Management System (INR & Extended Features)
-- Normalized PostgreSQL Schema (3NF), Constraints, Indexes, Functions & Triggers

-- ============================================================================
-- 1. TABLES (3NF)
-- ============================================================================

CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    name          VARCHAR(120) NOT NULL,
    email         VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          VARCHAR(20)  NOT NULL DEFAULT 'customer'
                  CHECK (role IN ('customer', 'admin')),
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS categories (
    id            SERIAL PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    slug          VARCHAR(120) NOT NULL UNIQUE,
    store_section VARCHAR(30)  NOT NULL DEFAULT 'marketplace'
                  CHECK (store_section IN ('marketplace', 'minutes'))
);

CREATE TABLE IF NOT EXISTS products (
    id                SERIAL PRIMARY KEY,
    name              VARCHAR(200)   NOT NULL,
    sku               VARCHAR(64)    NOT NULL UNIQUE,
    price             NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    mrp               NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (mrp >= 0),
    offer_label       VARCHAR(80),
    unit_label        VARCHAR(40),
    delivery_eta_mins INT,
    stock             INT            NOT NULL DEFAULT 0 CHECK (stock >= 0),
    category_id       INT            NOT NULL REFERENCES categories(id) ON DELETE RESTRICT
);

-- Multi-angle product images (1:N relationship preserving 1NF/3NF)
CREATE TABLE IF NOT EXISTS product_images (
    id            SERIAL PRIMARY KEY,
    product_id    INT         NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    angle_label   VARCHAR(60) NOT NULL,
    image_url     TEXT        NOT NULL,
    display_order INT         NOT NULL DEFAULT 1 CHECK (display_order > 0),
    UNIQUE (product_id, angle_label)
);

-- Verified customer ratings & reviews (Flipkart/Amazon style)
CREATE TABLE IF NOT EXISTS product_reviews (
    id         SERIAL PRIMARY KEY,
    product_id INT          NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    user_id    INT          NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    rating     INT          NOT NULL CHECK (rating BETWEEN 1 AND 5),
    title      VARCHAR(140) NOT NULL,
    comment    TEXT,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    UNIQUE (product_id, user_id)
);

-- Customer Wishlist / Save for Later
CREATE TABLE IF NOT EXISTS wishlists (
    user_id    INT         NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    product_id INT         NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    added_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, product_id)
);

-- Promotional Coupons
CREATE TABLE IF NOT EXISTS coupons (
    code             VARCHAR(32)    PRIMARY KEY,
    discount_percent NUMERIC(5, 2)  NOT NULL CHECK (discount_percent > 0 AND discount_percent <= 80),
    min_order_amount NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (min_order_amount >= 0),
    max_discount     NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (max_discount >= 0),
    is_active        BOOLEAN        NOT NULL DEFAULT TRUE
);

-- Separate address table for 3NF (eliminates transitive dependency from orders -> user -> address)
CREATE TABLE IF NOT EXISTS user_addresses (
    id          SERIAL PRIMARY KEY,
    user_id     INT          NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    label       VARCHAR(50),
    street      VARCHAR(255) NOT NULL,
    city        VARCHAR(100) NOT NULL,
    state       VARCHAR(100),
    postal_code VARCHAR(20)  NOT NULL,
    country     VARCHAR(100) NOT NULL,
    is_default  BOOLEAN      NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS orders (
    id                SERIAL PRIMARY KEY,
    user_id           INT            NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    address_id        INT            REFERENCES user_addresses(id) ON DELETE SET NULL,
    order_type        VARCHAR(20)    NOT NULL DEFAULT 'marketplace'
                      CHECK (order_type IN ('marketplace', 'minutes')),
    delivery_eta_text VARCHAR(60)    NOT NULL DEFAULT '2-4 days',
    coupon_code       VARCHAR(32)    REFERENCES coupons(code) ON DELETE SET NULL,
    discount_amount   NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (discount_amount >= 0),
    delivery_fee      NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (delivery_fee >= 0),
    total             NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (total >= 0),
    placed_at         TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    status            VARCHAR(30)    NOT NULL DEFAULT 'pending'
                      CHECK (status IN ('pending', 'paid', 'shipped', 'delivered', 'cancelled'))
);

-- Junction table between orders and products (1NF & 2NF compliant)
CREATE TABLE IF NOT EXISTS order_items (
    order_id   INT            NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id INT            NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    quantity   INT            NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0),
    PRIMARY KEY (order_id, product_id)
);

-- 1:1 payment record per order (supports UPI, Card, NetBanking, COD)
CREATE TABLE IF NOT EXISTS payments (
    id             SERIAL PRIMARY KEY,
    order_id       INT            NOT NULL UNIQUE REFERENCES orders(id) ON DELETE CASCADE,
    amount         NUMERIC(12, 2) NOT NULL CHECK (amount >= 0),
    payment_method VARCHAR(30)    NOT NULL DEFAULT 'UPI'
                   CHECK (payment_method IN ('UPI', 'Card', 'NetBanking', 'COD')),
    status         VARCHAR(30)    NOT NULL DEFAULT 'pending'
                   CHECK (status IN ('pending', 'completed', 'failed', 'refunded')),
    provider_ref   VARCHAR(120),
    paid_at        TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

-- Persistent shopping cart tables
CREATE TABLE IF NOT EXISTS carts (
    id         SERIAL PRIMARY KEY,
    user_id    INT         NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS cart_items (
    cart_id    INT NOT NULL REFERENCES carts(id) ON DELETE CASCADE,
    product_id INT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    quantity   INT NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (cart_id, product_id)
);

-- Ensure columns exist if upgrading an existing database
ALTER TABLE categories ADD COLUMN IF NOT EXISTS store_section VARCHAR(30) NOT NULL DEFAULT 'marketplace';
ALTER TABLE products ADD COLUMN IF NOT EXISTS mrp NUMERIC(10, 2) NOT NULL DEFAULT 0;
ALTER TABLE products ADD COLUMN IF NOT EXISTS offer_label VARCHAR(80);
ALTER TABLE products ADD COLUMN IF NOT EXISTS unit_label VARCHAR(40);
ALTER TABLE products ADD COLUMN IF NOT EXISTS delivery_eta_mins INT;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS order_type VARCHAR(20) NOT NULL DEFAULT 'marketplace';
ALTER TABLE orders ADD COLUMN IF NOT EXISTS delivery_eta_text VARCHAR(60) NOT NULL DEFAULT '2-4 days';
ALTER TABLE orders ADD COLUMN IF NOT EXISTS coupon_code VARCHAR(32) REFERENCES coupons(code) ON DELETE SET NULL;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS discount_amount NUMERIC(12, 2) NOT NULL DEFAULT 0;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS delivery_fee NUMERIC(10, 2) NOT NULL DEFAULT 0;
ALTER TABLE payments ADD COLUMN IF NOT EXISTS payment_method VARCHAR(30) NOT NULL DEFAULT 'UPI';

-- ============================================================================
-- 2. INDEXES
-- ============================================================================

CREATE INDEX IF NOT EXISTS idx_products_sku ON products(sku);
CREATE INDEX IF NOT EXISTS idx_products_category_id ON products(category_id);
CREATE INDEX IF NOT EXISTS idx_product_images_product_id ON product_images(product_id);
CREATE INDEX IF NOT EXISTS idx_product_reviews_product_id ON product_reviews(product_id);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_email_created ON users(email, created_at);
CREATE INDEX IF NOT EXISTS idx_orders_placed_at ON orders(placed_at);
CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id);
CREATE INDEX IF NOT EXISTS idx_user_addresses_user_id ON user_addresses(user_id);

-- ============================================================================
-- 3. STORED FUNCTIONS
-- ============================================================================

-- Calculates the total (sum of quantity * unit_price) for a given order
CREATE OR REPLACE FUNCTION calculate_order_total(p_order_id INT)
RETURNS NUMERIC AS $$
DECLARE
    v_total NUMERIC;
BEGIN
    SELECT SUM(oi.quantity * oi.unit_price) INTO v_total
    FROM order_items oi
    WHERE oi.order_id = p_order_id;

    RETURN COALESCE(v_total, 0);
END;
$$ LANGUAGE plpgsql;

-- Applies a 10% automatic order discount on orders with subtotal > INR 5,000
CREATE OR REPLACE FUNCTION apply_discount(p_subtotal NUMERIC)
RETURNS NUMERIC AS $$
BEGIN
    IF p_subtotal > 5000 THEN
        RETURN ROUND(p_subtotal * 0.90, 2);
    ELSE
        RETURN p_subtotal;
    END IF;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 4. TRIGGERS
-- ============================================================================

-- Automatically decrements product stock on order_items insert and aborts on insufficient stock
CREATE OR REPLACE FUNCTION decrement_stock()
RETURNS TRIGGER AS $$
DECLARE
    v_current_stock INT;
BEGIN
    SELECT stock INTO v_current_stock
    FROM products
    WHERE id = NEW.product_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Product % not found', NEW.product_id;
    END IF;

    IF v_current_stock < NEW.quantity THEN
        RAISE EXCEPTION 'Insufficient stock for product % (available: %, requested: %)',
            NEW.product_id, v_current_stock, NEW.quantity;
    END IF;

    UPDATE products
    SET stock = stock - NEW.quantity
    WHERE id = NEW.product_id;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_after_order_item ON order_items;
CREATE TRIGGER trg_after_order_item
AFTER INSERT ON order_items
FOR EACH ROW
EXECUTE FUNCTION decrement_stock();

-- Automatically restores product stock when an order transitions to 'cancelled'
CREATE OR REPLACE FUNCTION restore_stock_on_cancel()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.status <> 'cancelled' AND NEW.status = 'cancelled' THEN
        UPDATE products p
        SET stock = p.stock + oi.quantity
        FROM order_items oi
        WHERE oi.order_id = NEW.id
          AND p.id = oi.product_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_restore_stock_on_cancel ON orders;
CREATE TRIGGER trg_restore_stock_on_cancel
AFTER UPDATE OF status ON orders
FOR EACH ROW
EXECUTE FUNCTION restore_stock_on_cancel();
