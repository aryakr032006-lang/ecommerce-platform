# TrueChoice DB — Complete Entity-Relationship (ER) Diagram

Complete 3NF relational model covering **TrueChoice Storefront**, **TrueChoice Minutes (10-min delivery)**, multi-angle images, customer reviews, wishlists, coupons, carts, orders, and payments (13 tables total).

```mermaid
erDiagram
    USERS {
        int id PK
        string name
        string email UK
        string password_hash
        string role
        timestamptz created_at
    }
    CATEGORIES {
        int id PK
        string name
        string slug UK
        string store_section
    }
    PRODUCTS {
        int id PK
        string name
        string sku UK
        numeric price
        numeric mrp
        string offer_label
        string unit_label
        int delivery_eta_mins
        int stock
        int category_id FK
    }
    PRODUCT_IMAGES {
        int id PK
        int product_id FK
        string angle_label
        text image_url
        int display_order
    }
    PRODUCT_REVIEWS {
        int id PK
        int product_id FK
        int user_id FK
        int rating
        string title
        text comment
        timestamptz created_at
    }
    WISHLISTS {
        int user_id PK, FK
        int product_id PK, FK
        timestamptz added_at
    }
    COUPONS {
        string code PK
        numeric discount_percent
        numeric min_order_amount
        numeric max_discount
        boolean is_active
    }
    USER_ADDRESSES {
        int id PK
        int user_id FK
        string label
        string street
        string city
        string state
        string postal_code
        string country
        boolean is_default
    }
    ORDERS {
        int id PK
        int user_id FK
        int address_id FK
        string order_type
        string delivery_eta_text
        string coupon_code FK
        numeric discount_amount
        numeric delivery_fee
        numeric total
        timestamptz placed_at
        string status
    }
    ORDER_ITEMS {
        int order_id PK, FK
        int product_id PK, FK
        int quantity
        numeric unit_price
    }
    PAYMENTS {
        int id PK
        int order_id UK, FK
        numeric amount
        string payment_method
        string status
        string provider_ref
        timestamptz paid_at
    }
    CARTS {
        int id PK
        int user_id UK, FK
        timestamptz created_at
        timestamptz updated_at
    }
    CART_ITEMS {
        int cart_id PK, FK
        int product_id PK, FK
        int quantity
    }

    USERS ||--o{ ORDERS : places
    USERS ||--o{ USER_ADDRESSES : has
    USERS ||--o| CARTS : owns
    USERS ||--o{ PRODUCT_REVIEWS : writes
    USERS ||--o{ WISHLISTS : saves
    CATEGORIES ||--o{ PRODUCTS : contains
    PRODUCTS ||--o{ PRODUCT_IMAGES : has_angles
    PRODUCTS ||--o{ PRODUCT_REVIEWS : receives
    PRODUCTS ||--o{ WISHLISTS : wishlisted_in
    PRODUCTS ||--o{ ORDER_ITEMS : ordered_in
    PRODUCTS ||--o{ CART_ITEMS : added_to
    USER_ADDRESSES ||--o{ ORDERS : ships_to
    COUPONS ||--o{ ORDERS : discounted_by
    ORDERS ||--|{ ORDER_ITEMS : contains
    ORDERS ||--o| PAYMENTS : paid_via
    CARTS ||--o{ CART_ITEMS : holds
```

## Key Cardinalities & Integrity Rules

| Relationship | Cardinality | Constraint / Behavior |
| :--- | :---: | :--- |
| `CATEGORIES` → `PRODUCTS` | `1 : N` | `ON DELETE RESTRICT`; `store_section` separates `marketplace` vs `minutes` |
| `PRODUCTS` → `PRODUCT_IMAGES` | `1 : N` | `ON DELETE CASCADE`; `UNIQUE (product_id, angle_label)` |
| `USERS` & `PRODUCTS` → `PRODUCT_REVIEWS` | `M : N` (via entity) | `rating BETWEEN 1 AND 5`; `UNIQUE (product_id, user_id)` |
| `USERS` & `PRODUCTS` → `WISHLISTS` | `M : N` | Composite PK `(user_id, product_id)`, `ON DELETE CASCADE` |
| `USERS` → `USER_ADDRESSES` | `1 : N` | 3NF isolation of shipping addresses from `orders` |
| `USERS` → `CARTS` → `CART_ITEMS` | `1 : 1` / `1 : N` | One persistent cart per user; composite PK `(cart_id, product_id)` |
| `ORDERS` → `ORDER_ITEMS` ← `PRODUCTS` | `M : N` | Composite PK `(order_id, product_id)`; `trg_after_order_item` decrements stock |
| `ORDERS` → `PAYMENTS` | `1 : 1` | `UNIQUE (order_id)`; supports `UPI`, `Card`, `NetBanking`, `COD` |
| `COUPONS` → `ORDERS` | `1 : N` | Optional `coupon_code` FK (`ON DELETE SET NULL`) |
| `ORDERS` (status → `cancelled`) | Trigger | `trg_restore_stock_on_cancel` restores `products.stock` |
