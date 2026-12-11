"""SQLAlchemy ORM models for TrueChoice DB (3NF normalized e-commerce schema in INR)."""

from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint, Index

db = SQLAlchemy()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    __table_args__ = (
        CheckConstraint("role IN ('customer', 'admin')", name="ck_users_role"),
        Index("idx_users_email", "email"),
        Index("idx_users_email_created", "email", "created_at"),
    )

    addresses = db.relationship(
        "UserAddress", back_populates="user", cascade="all, delete-orphan"
    )
    orders = db.relationship("Order", back_populates="user")
    reviews = db.relationship(
        "ProductReview", back_populates="user", cascade="all, delete-orphan"
    )
    wishlist_items = db.relationship(
        "Wishlist", back_populates="user", cascade="all, delete-orphan"
    )
    cart = db.relationship(
        "Cart", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r}>"


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(120), nullable=False, unique=True)
    store_section = db.Column(db.String(30), nullable=False, default="marketplace")

    products = db.relationship("Product", back_populates="category")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "store_section": self.store_section,
        }

    def __repr__(self) -> str:
        return f"<Category id={self.id} slug={self.slug!r}>"


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    sku = db.Column(db.String(64), nullable=False, unique=True)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    mrp = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    offer_label = db.Column(db.String(80), nullable=True)
    unit_label = db.Column(db.String(40), nullable=True)
    delivery_eta_mins = db.Column(db.Integer, nullable=True)
    stock = db.Column(db.Integer, nullable=False, default=0)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_products_price_non_negative"),
        CheckConstraint("mrp >= 0", name="ck_products_mrp_non_negative"),
        CheckConstraint("stock >= 0", name="ck_products_stock_non_negative"),
        Index("idx_products_sku", "sku"),
        Index("idx_products_category_id", "category_id"),
    )

    category = db.relationship("Category", back_populates="products")
    images = db.relationship(
        "ProductImage",
        back_populates="product",
        order_by="ProductImage.display_order",
        cascade="all, delete-orphan",
    )
    reviews = db.relationship(
        "ProductReview",
        back_populates="product",
        order_by="ProductReview.created_at.desc()",
        cascade="all, delete-orphan",
    )
    order_items = db.relationship("OrderItem", back_populates="product")
    cart_items = db.relationship(
        "CartItem", back_populates="product", cascade="all, delete-orphan"
    )

    def to_dict(self, include_reviews: bool = False) -> dict:
        price_val = float(self.price)
        mrp_val = float(self.mrp) if self.mrp and float(self.mrp) >= price_val else price_val
        discount_pct = round(((mrp_val - price_val) / mrp_val) * 100) if mrp_val > price_val else 0

        review_count = len(self.reviews) if self.reviews is not None else 0
        avg_rating = (
            round(sum(r.rating for r in self.reviews) / review_count, 1)
            if review_count > 0
            else 0.0
        )

        data = {
            "id": self.id,
            "name": self.name,
            "sku": self.sku,
            "price": price_val,
            "mrp": mrp_val,
            "discount_percent": discount_pct,
            "offer_label": self.offer_label,
            "unit_label": self.unit_label,
            "delivery_eta_mins": self.delivery_eta_mins,
            "stock": self.stock,
            "category_id": self.category_id,
            "category_name": self.category.name if self.category else None,
            "category_slug": self.category.slug if self.category else None,
            "store_section": self.category.store_section if self.category else "marketplace",
            "avg_rating": avg_rating,
            "review_count": review_count,
            "images": [img.to_dict() for img in self.images],
        }
        if include_reviews:
            data["reviews"] = [r.to_dict() for r in self.reviews]
        return data

    def __repr__(self) -> str:
        return f"<Product id={self.id} sku={self.sku!r} stock={self.stock}>"


class ProductImage(db.Model):
    __tablename__ = "product_images"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
    )
    angle_label = db.Column(db.String(60), nullable=False)
    image_url = db.Column(db.Text, nullable=False)
    display_order = db.Column(db.Integer, nullable=False, default=1)

    __table_args__ = (
        CheckConstraint("display_order > 0", name="ck_product_images_display_order"),
        db.UniqueConstraint("product_id", "angle_label", name="uq_product_images_angle"),
        Index("idx_product_images_product_id", "product_id"),
    )

    product = db.relationship("Product", back_populates="images")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "product_id": self.product_id,
            "angle_label": self.angle_label,
            "image_url": self.image_url,
            "display_order": self.display_order,
        }

    def __repr__(self) -> str:
        return f"<ProductImage id={self.id} product_id={self.product_id} angle={self.angle_label!r}>"


class ProductReview(db.Model):
    __tablename__ = "product_reviews"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    rating = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(140), nullable=False)
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    __table_args__ = (
        CheckConstraint("rating BETWEEN 1 AND 5", name="ck_product_reviews_rating"),
        db.UniqueConstraint("product_id", "user_id", name="uq_product_reviews_user_product"),
        Index("idx_product_reviews_product_id", "product_id"),
    )

    product = db.relationship("Product", back_populates="reviews")
    user = db.relationship("User", back_populates="reviews")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "product_id": self.product_id,
            "user_id": self.user_id,
            "user_name": self.user.name if self.user else "Customer",
            "rating": self.rating,
            "title": self.title,
            "comment": self.comment,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Wishlist(db.Model):
    __tablename__ = "wishlists"

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="CASCADE"),
        primary_key=True,
    )
    added_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    user = db.relationship("User", back_populates="wishlist_items")
    product = db.relationship("Product")

    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "product_id": self.product_id,
            "added_at": self.added_at.isoformat() if self.added_at else None,
            "product": self.product.to_dict() if self.product else None,
        }


class Coupon(db.Model):
    __tablename__ = "coupons"

    code = db.Column(db.String(32), primary_key=True)
    discount_percent = db.Column(db.Numeric(5, 2), nullable=False)
    min_order_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    max_discount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint(
            "discount_percent > 0 AND discount_percent <= 80",
            name="ck_coupons_discount_percent",
        ),
        CheckConstraint("min_order_amount >= 0", name="ck_coupons_min_order"),
        CheckConstraint("max_discount >= 0", name="ck_coupons_max_discount"),
    )

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "discount_percent": float(self.discount_percent),
            "min_order_amount": float(self.min_order_amount),
            "max_discount": float(self.max_discount),
            "is_active": self.is_active,
        }


class UserAddress(db.Model):
    __tablename__ = "user_addresses"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    label = db.Column(db.String(50))
    street = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(100))
    postal_code = db.Column(db.String(20), nullable=False)
    country = db.Column(db.String(100), nullable=False)
    is_default = db.Column(db.Boolean, nullable=False, default=False)

    __table_args__ = (Index("idx_user_addresses_user_id", "user_id"),)

    user = db.relationship("User", back_populates="addresses")
    orders = db.relationship("Order", back_populates="address")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "label": self.label,
            "street": self.street,
            "city": self.city,
            "state": self.state,
            "postal_code": self.postal_code,
            "country": self.country,
            "is_default": self.is_default,
        }

    def __repr__(self) -> str:
        return f"<UserAddress id={self.id} user_id={self.user_id} city={self.city!r}>"


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    address_id = db.Column(
        db.Integer,
        db.ForeignKey("user_addresses.id", ondelete="SET NULL"),
        nullable=True,
    )
    order_type = db.Column(db.String(20), nullable=False, default="marketplace")
    delivery_eta_text = db.Column(db.String(60), nullable=False, default="2-4 days")
    coupon_code = db.Column(
        db.String(32),
        db.ForeignKey("coupons.code", ondelete="SET NULL"),
        nullable=True,
    )
    discount_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    delivery_fee = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    total = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    placed_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)
    status = db.Column(db.String(30), nullable=False, default="pending")

    __table_args__ = (
        CheckConstraint("total >= 0", name="ck_orders_total_non_negative"),
        CheckConstraint("discount_amount >= 0", name="ck_orders_discount_non_negative"),
        CheckConstraint("delivery_fee >= 0", name="ck_orders_delivery_non_negative"),
        CheckConstraint(
            "status IN ('pending', 'paid', 'shipped', 'delivered', 'cancelled')",
            name="ck_orders_status",
        ),
        Index("idx_orders_placed_at", "placed_at"),
        Index("idx_orders_user_id", "user_id"),
    )

    user = db.relationship("User", back_populates="orders")
    address = db.relationship("UserAddress", back_populates="orders")
    items = db.relationship(
        "OrderItem", back_populates="order", cascade="all, delete-orphan"
    )
    payment = db.relationship(
        "Payment", back_populates="order", uselist=False, cascade="all, delete-orphan"
    )

    def to_dict(self, include_items: bool = False) -> dict:
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "address_id": self.address_id,
            "order_type": self.order_type,
            "delivery_eta_text": self.delivery_eta_text,
            "coupon_code": self.coupon_code,
            "discount_amount": float(self.discount_amount or 0),
            "delivery_fee": float(self.delivery_fee or 0),
            "total": float(self.total),
            "placed_at": self.placed_at.isoformat() if self.placed_at else None,
            "status": self.status,
        }
        if include_items:
            data["items"] = [item.to_dict() for item in self.items]
            data["payment"] = self.payment.to_dict() if self.payment else None
        return data

    def __repr__(self) -> str:
        return f"<Order id={self.id} user_id={self.user_id} status={self.status!r}>"


class OrderItem(db.Model):
    __tablename__ = "order_items"

    order_id = db.Column(
        db.Integer,
        db.ForeignKey("orders.id", ondelete="CASCADE"),
        primary_key=True,
    )
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_order_items_quantity_positive"),
        CheckConstraint("unit_price >= 0", name="ck_order_items_unit_price_non_negative"),
    )

    order = db.relationship("Order", back_populates="items")
    product = db.relationship("Product", back_populates="order_items")

    def to_dict(self) -> dict:
        return {
            "order_id": self.order_id,
            "product_id": self.product_id,
            "product_name": self.product.name if self.product else None,
            "quantity": self.quantity,
            "unit_price": float(self.unit_price),
        }

    def __repr__(self) -> str:
        return (
            f"<OrderItem order_id={self.order_id} product_id={self.product_id} "
            f"qty={self.quantity}>"
        )


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer,
        db.ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    payment_method = db.Column(db.String(30), nullable=False, default="UPI")
    status = db.Column(db.String(30), nullable=False, default="pending")
    provider_ref = db.Column(db.String(120))
    paid_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    __table_args__ = (
        CheckConstraint("amount >= 0", name="ck_payments_amount_non_negative"),
        CheckConstraint(
            "payment_method IN ('UPI', 'Card', 'NetBanking', 'COD')",
            name="ck_payments_method",
        ),
        CheckConstraint(
            "status IN ('pending', 'completed', 'failed', 'refunded')",
            name="ck_payments_status",
        ),
    )

    order = db.relationship("Order", back_populates="payment")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "order_id": self.order_id,
            "amount": float(self.amount),
            "payment_method": self.payment_method,
            "status": self.status,
            "provider_ref": self.provider_ref,
            "paid_at": self.paid_at.isoformat() if self.paid_at else None,
        }

    def __repr__(self) -> str:
        return f"<Payment id={self.id} order_id={self.order_id} status={self.status!r}>"


class Cart(db.Model):
    __tablename__ = "carts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    user = db.relationship("User", back_populates="cart")
    items = db.relationship(
        "CartItem", back_populates="cart", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "items": [item.to_dict() for item in self.items],
        }

    def __repr__(self) -> str:
        return f"<Cart id={self.id} user_id={self.user_id}>"


class CartItem(db.Model):
    __tablename__ = "cart_items"

    cart_id = db.Column(
        db.Integer,
        db.ForeignKey("carts.id", ondelete="CASCADE"),
        primary_key=True,
    )
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="CASCADE"),
        primary_key=True,
    )
    quantity = db.Column(db.Integer, nullable=False)

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_cart_items_quantity_positive"),
    )

    cart = db.relationship("Cart", back_populates="items")
    product = db.relationship("Product", back_populates="cart_items")

    def to_dict(self) -> dict:
        return {
            "cart_id": self.cart_id,
            "product_id": self.product_id,
            "product_name": self.product.name if self.product else None,
            "unit_price": float(self.product.price) if self.product else None,
            "unit_label": self.product.unit_label if self.product else None,
            "store_section": (
                self.product.category.store_section
                if self.product and self.product.category
                else "marketplace"
            ),
            "stock": self.product.stock if self.product else None,
            "quantity": self.quantity,
        }

    def __repr__(self) -> str:
        return (
            f"<CartItem cart_id={self.cart_id} product_id={self.product_id} "
            f"qty={self.quantity}>"
        )
