"""Flask application exposing TrueChoice DB REST API endpoints and ACID checkout."""

import os
from decimal import Decimal
import bcrypt
from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import joinedload

from models import (
    Cart,
    CartItem,
    Category,
    Coupon,
    Order,
    OrderItem,
    Payment,
    Product,
    ProductReview,
    User,
    UserAddress,
    Wishlist,
    db,
)

load_dotenv()


def create_app() -> Flask:
    app = Flask(__name__)
    db_url = os.getenv(
        "DATABASE_URL", "postgresql://dbuser:dbpassword@localhost/truechoice_db"
    )
    if db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-me-in-production")

    db.init_app(app)

    # ------------------------------------------------------------------
    # Website Storefront
    # ------------------------------------------------------------------
    @app.get("/")
    def index():
        return send_from_directory(os.path.dirname(os.path.abspath(__file__)), "index.html")

    # ------------------------------------------------------------------
    # Categories
    # ------------------------------------------------------------------
    @app.get("/categories")
    def list_categories():
        section = request.args.get("section")
        query = Category.query
        if section in ("marketplace", "minutes"):
            query = query.filter(Category.store_section == section)
        categories = query.order_by(Category.id).all()
        return jsonify([c.to_dict() for c in categories]), 200

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------
    @app.get("/users")
    def list_users():
        users = User.query.order_by(User.id).all()
        return jsonify([u.to_dict() for u in users]), 200

    @app.get("/users/<int:user_id>")
    def get_user(user_id: int):
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({"error": "User not found"}), 404
        return jsonify(user.to_dict()), 200

    @app.post("/users")
    def create_user():
        data = request.get_json(silent=True) or {}
        name = (data.get("name") or "").strip()
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""
        role = data.get("role", "customer")

        if not name or not email or not password:
            return jsonify({"error": "name, email, and password are required"}), 400
        if role not in ("customer", "admin"):
            return jsonify({"error": "role must be 'customer' or 'admin'"}), 400

        pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        user = User(name=name, email=email, password_hash=pw_hash, role=role)
        try:
            db.session.add(user)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return jsonify({"error": "Email already registered"}), 409
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify({"error": "Failed to create user"}), 500

        return jsonify(user.to_dict()), 201

    @app.get("/users/<int:user_id>/orders")
    def list_user_orders(user_id: int):
        if not db.session.get(User, user_id):
            return jsonify({"error": "User not found"}), 404
        orders = (
            Order.query.filter_by(user_id=user_id)
            .order_by(Order.placed_at.desc())
            .all()
        )
        return jsonify([o.to_dict(include_items=True) for o in orders]), 200

    # ------------------------------------------------------------------
    # Products & Categories
    # ------------------------------------------------------------------
    @app.get("/products")
    def list_products():
        category_param = request.args.get("category")
        section_param = request.args.get("section")
        query = Product.query.options(
            joinedload(Product.category),
            joinedload(Product.images),
            joinedload(Product.reviews).joinedload(ProductReview.user),
        )
        if section_param in ("marketplace", "minutes"):
            query = query.join(Category).filter(Category.store_section == section_param)
        if category_param is not None:
            if category_param.isdigit():
                query = query.filter(Product.category_id == int(category_param))
            else:
                if section_param not in ("marketplace", "minutes"):
                    query = query.join(Category)
                query = query.filter(Category.slug == category_param)
        products = query.order_by(Product.id).all()
        return jsonify([p.to_dict() for p in products]), 200

    @app.get("/products/<int:product_id>")
    def get_product(product_id: int):
        product = (
            Product.query.options(
                joinedload(Product.category),
                joinedload(Product.images),
                joinedload(Product.reviews).joinedload(ProductReview.user),
            )
            .filter(Product.id == product_id)
            .first()
        )
        if not product:
            return jsonify({"error": "Product not found"}), 404
        return jsonify(product.to_dict(include_reviews=True)), 200

    @app.post("/products/<int:product_id>/reviews")
    def add_product_review(product_id: int):
        if not db.session.get(Product, product_id):
            return jsonify({"error": "Product not found"}), 404
        data = request.get_json(silent=True) or {}
        user_id = data.get("user_id")
        rating = data.get("rating")
        title = (data.get("title") or "").strip()
        comment = (data.get("comment") or "").strip()

        if not isinstance(user_id, int) or not db.session.get(User, user_id):
            return jsonify({"error": "Valid user_id is required"}), 400
        if not isinstance(rating, int) or not (1 <= rating <= 5):
            return jsonify({"error": "rating must be an integer between 1 and 5"}), 400
        if not title:
            return jsonify({"error": "Review title is required"}), 400

        try:
            review = ProductReview.query.filter_by(
                product_id=product_id, user_id=user_id
            ).first()
            if review:
                review.rating = rating
                review.title = title
                review.comment = comment
            else:
                review = ProductReview(
                    product_id=product_id,
                    user_id=user_id,
                    rating=rating,
                    title=title,
                    comment=comment,
                )
                db.session.add(review)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify({"error": "Failed to save review"}), 500

        return jsonify(review.to_dict()), 201

    # ------------------------------------------------------------------
    # Wishlist & Coupons
    # ------------------------------------------------------------------
    @app.get("/users/<int:user_id>/wishlist")
    def get_wishlist(user_id: int):
        if not db.session.get(User, user_id):
            return jsonify({"error": "User not found"}), 404
        items = (
            Wishlist.query.options(
                joinedload(Wishlist.product).joinedload(Product.images),
                joinedload(Wishlist.product).joinedload(Product.category),
                joinedload(Wishlist.product).joinedload(Product.reviews),
            )
            .filter_by(user_id=user_id)
            .order_by(Wishlist.added_at.desc())
            .all()
        )
        return jsonify([w.to_dict() for w in items]), 200

    @app.post("/users/<int:user_id>/wishlist")
    def add_to_wishlist(user_id: int):
        if not db.session.get(User, user_id):
            return jsonify({"error": "User not found"}), 404
        data = request.get_json(silent=True) or {}
        product_id = data.get("product_id")
        if not isinstance(product_id, int) or not db.session.get(Product, product_id):
            return jsonify({"error": "Valid product_id is required"}), 400

        existing = Wishlist.query.filter_by(user_id=user_id, product_id=product_id).first()
        if not existing:
            try:
                db.session.add(Wishlist(user_id=user_id, product_id=product_id))
                db.session.commit()
            except SQLAlchemyError:
                db.session.rollback()
                return jsonify({"error": "Failed to update wishlist"}), 500
        return jsonify({"user_id": user_id, "product_id": product_id}), 201

    @app.delete("/users/<int:user_id>/wishlist/<int:product_id>")
    def remove_from_wishlist(user_id: int, product_id: int):
        item = Wishlist.query.filter_by(user_id=user_id, product_id=product_id).first()
        if not item:
            return jsonify({"error": "Item not in wishlist"}), 404
        try:
            db.session.delete(item)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify({"error": "Failed to remove from wishlist"}), 500
        return jsonify({"removed": product_id}), 200

    @app.get("/coupons")
    def list_coupons():
        coupons = Coupon.query.filter_by(is_active=True).order_by(Coupon.code).all()
        return jsonify([c.to_dict() for c in coupons]), 200

    # ------------------------------------------------------------------
    # Shopping Cart (optional)
    # ------------------------------------------------------------------
    @app.get("/users/<int:user_id>/addresses")
    def list_user_addresses(user_id: int):
        if not db.session.get(User, user_id):
            return jsonify({"error": "User not found"}), 404
        addresses = UserAddress.query.filter_by(user_id=user_id).order_by(UserAddress.id).all()
        return jsonify([a.to_dict() for a in addresses]), 200

    @app.post("/users/<int:user_id>/addresses")
    def create_user_address(user_id: int):
        if not db.session.get(User, user_id):
            return jsonify({"error": "User not found"}), 404
        data = request.get_json(silent=True) or {}
        street = (data.get("street") or "").strip()
        city = (data.get("city") or "").strip()
        postal_code = (data.get("postal_code") or "").strip()
        country = (data.get("country") or "").strip()
        if not street or not city or not postal_code or not country:
            return jsonify({"error": "street, city, postal_code, and country are required"}), 400

        address = UserAddress(
            user_id=user_id,
            label=(data.get("label") or "Home").strip(),
            street=street,
            city=city,
            state=(data.get("state") or "").strip() or None,
            postal_code=postal_code,
            country=country,
            is_default=bool(data.get("is_default", False)),
        )
        try:
            db.session.add(address)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify({"error": "Failed to add address"}), 500
        return jsonify(address.to_dict()), 201

    @app.get("/cart/<int:user_id>")
    def get_cart(user_id: int):
        if not db.session.get(User, user_id):
            return jsonify({"error": "User not found"}), 404
        cart = Cart.query.filter_by(user_id=user_id).first()
        if not cart:
            return jsonify({"id": None, "user_id": user_id, "items": []}), 200
        return jsonify(cart.to_dict()), 200

    @app.delete("/cart/<int:user_id>/items/<int:product_id>")
    def remove_from_cart(user_id: int, product_id: int):
        cart = Cart.query.filter_by(user_id=user_id).first()
        if not cart:
            return jsonify({"error": "Cart not found"}), 404
        item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()
        if not item:
            return jsonify({"error": "Item not in cart"}), 404
        try:
            db.session.delete(item)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify({"error": "Failed to remove cart item"}), 500
        return jsonify(cart.to_dict()), 200

    @app.post("/cart")
    def add_to_cart():
        data = request.get_json(silent=True) or {}
        user_id = data.get("user_id")
        product_id = data.get("product_id")
        quantity = data.get("quantity", 1)

        if not isinstance(user_id, int) or not isinstance(product_id, int):
            return jsonify({"error": "Valid integer user_id and product_id are required"}), 400
        if not isinstance(quantity, int) or quantity <= 0:
            return jsonify({"error": "quantity must be a positive integer"}), 400

        if not db.session.get(User, user_id):
            return jsonify({"error": "User not found"}), 404
        if not db.session.get(Product, product_id):
            return jsonify({"error": "Product not found"}), 404

        try:
            cart = Cart.query.filter_by(user_id=user_id).first()
            if not cart:
                cart = Cart(user_id=user_id)
                db.session.add(cart)
                db.session.flush()

            item = CartItem.query.filter_by(
                cart_id=cart.id, product_id=product_id
            ).first()
            if item:
                item.quantity += quantity
            else:
                item = CartItem(cart_id=cart.id, product_id=product_id, quantity=quantity)
                db.session.add(item)

            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify({"error": "Failed to update cart"}), 500

        return jsonify(cart.to_dict()), 200

    @app.patch("/cart")
    def update_cart_quantity():
        data = request.get_json(silent=True) or {}
        user_id = data.get("user_id")
        product_id = data.get("product_id")
        delta = data.get("delta")

        if not isinstance(user_id, int) or not isinstance(product_id, int) or not isinstance(delta, int):
            return jsonify({"error": "Integer user_id, product_id, and delta are required"}), 400

        cart = Cart.query.filter_by(user_id=user_id).first()
        if not cart:
            return jsonify({"error": "Cart not found"}), 404
        item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()
        if not item:
            return jsonify({"error": "Item not in cart"}), 404

        try:
            new_qty = item.quantity + delta
            if new_qty <= 0:
                db.session.delete(item)
            else:
                item.quantity = new_qty
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify({"error": "Failed to update cart quantity"}), 500

        return jsonify(cart.to_dict()), 200

    # ------------------------------------------------------------------
    # Orders (ACID Checkout Transaction)
    # ------------------------------------------------------------------
    @app.post("/orders")
    def create_order():
        """Create an order atomically with row-level locks (SELECT ... FOR UPDATE)."""
        data = request.get_json(silent=True) or {}
        user_id = data.get("user_id")
        address_id = data.get("address_id")
        raw_items = data.get("items") or []
        payment_ref = data.get("payment_ref")
        payment_method = (data.get("payment_method") or "UPI").strip()
        coupon_code = (data.get("coupon_code") or "").strip().upper() or None
        order_type = (data.get("order_type") or "marketplace").strip()
        clear_cart = bool(data.get("clear_cart", False))

        if order_type not in ("marketplace", "minutes"):
            return jsonify({"error": "Invalid order_type"}), 400
        if payment_method not in ("UPI", "Card", "NetBanking", "COD"):
            return jsonify({"error": "Invalid payment_method"}), 400

        if not isinstance(user_id, int) or not raw_items:
            return jsonify({"error": "user_id and non-empty items list are required"}), 400

        # Merge duplicate product entries and sort by product_id to prevent deadlocks
        qty_by_product: dict[int, int] = {}
        for entry in raw_items:
            pid = entry.get("product_id") if isinstance(entry, dict) else None
            qty = entry.get("quantity") if isinstance(entry, dict) else None
            if not isinstance(pid, int) or not isinstance(qty, int) or qty <= 0:
                return jsonify({"error": "Each item requires positive integer product_id and quantity"}), 400
            qty_by_product[pid] = qty_by_product.get(pid, 0) + qty

        sorted_pids = sorted(qty_by_product)

        try:
            with db.session.begin():
                user = db.session.get(User, user_id)
                if not user:
                    return jsonify({"error": "User not found"}), 404

                if address_id is not None:
                    addr = db.session.get(UserAddress, address_id)
                    if not addr or addr.user_id != user_id:
                        return jsonify({"error": "Invalid address_id for user"}), 400

                # Lock all requested product rows in deterministic ID order
                products = (
                    db.session.query(Product)
                    .filter(Product.id.in_(sorted_pids))
                    .order_by(Product.id)
                    .with_for_update()
                    .all()
                )
                product_map = {p.id: p for p in products}

                if len(product_map) != len(sorted_pids):
                    missing = [pid for pid in sorted_pids if pid not in product_map]
                    return jsonify({"error": f"Products not found: {missing}"}), 404

                subtotal = Decimal("0.00")
                for pid in sorted_pids:
                    product = product_map[pid]
                    qty = qty_by_product[pid]
                    if product.stock < qty:
                        raise ValueError(f"Insufficient stock for product {pid}")
                    subtotal += Decimal(str(product.price)) * qty

                is_cod = payment_method == "COD"
                eta_text = "Arriving in 10 mins" if order_type == "minutes" else "2-4 days"
                order = Order(
                    user_id=user_id,
                    address_id=address_id,
                    order_type=order_type,
                    delivery_eta_text=eta_text,
                    total=Decimal("0.00"),
                    status="pending" if is_cod else ("paid" if payment_ref else "pending"),
                )
                db.session.add(order)
                db.session.flush()

                is_postgres = db.engine.dialect.name == "postgresql"
                for pid in sorted_pids:
                    product = product_map[pid]
                    qty = qty_by_product[pid]
                    db.session.add(
                        OrderItem(
                            order_id=order.id,
                            product_id=pid,
                            quantity=qty,
                            unit_price=product.price,
                        )
                    )
                    # On PostgreSQL, trg_after_order_item handles decrement_stock().
                    if not is_postgres:
                        product.stock -= qty

                db.session.flush()

                if is_postgres:
                    after_auto = Decimal(
                        str(
                            db.session.execute(
                                text("SELECT apply_discount(calculate_order_total(:oid))"),
                                {"oid": order.id},
                            ).scalar_one()
                        )
                    )
                else:
                    after_auto = (
                        (subtotal * Decimal("0.90")).quantize(Decimal("0.01"))
                        if subtotal > Decimal("5000")
                        else subtotal
                    )

                auto_discount = (subtotal - after_auto).quantize(Decimal("0.01"))
                coupon_discount = Decimal("0.00")
                applied_coupon = None

                if coupon_code:
                    coupon = db.session.get(Coupon, coupon_code)
                    if not coupon or not coupon.is_active:
                        raise ValueError(f"Invalid or inactive coupon: {coupon_code}")
                    if subtotal < Decimal(str(coupon.min_order_amount)):
                        raise ValueError(
                            f"Coupon {coupon_code} requires minimum order of INR {coupon.min_order_amount}"
                        )
                    raw_c_disc = (after_auto * Decimal(str(coupon.discount_percent)) / Decimal("100")).quantize(
                        Decimal("0.01")
                    )
                    max_d = Decimal(str(coupon.max_discount or 0))
                    coupon_discount = min(raw_c_disc, max_d) if max_d > 0 else raw_c_disc
                    applied_coupon = coupon.code

                if order_type == "minutes":
                    delivery_fee = Decimal("0.00") if subtotal >= Decimal("199") else Decimal("25.00")
                else:
                    delivery_fee = Decimal("0.00") if subtotal >= Decimal("499") else Decimal("49.00")
                total_discount = (auto_discount + coupon_discount).quantize(Decimal("0.01"))
                final_total = max(Decimal("0.00"), (subtotal - total_discount + delivery_fee)).quantize(
                    Decimal("0.01")
                )

                order.coupon_code = applied_coupon
                order.discount_amount = total_discount
                order.delivery_fee = delivery_fee
                order.total = final_total

                db.session.add(
                    Payment(
                        order_id=order.id,
                        amount=order.total,
                        payment_method=payment_method,
                        status="pending" if is_cod else ("completed" if payment_ref else "pending"),
                        provider_ref=str(payment_ref) if payment_ref else ("COD-PAY-ON-DELIVERY" if is_cod else None),
                    )
                )

                if clear_cart:
                    cart = Cart.query.filter_by(user_id=user_id).first()
                    if cart:
                        CartItem.query.filter(
                            CartItem.cart_id == cart.id,
                            CartItem.product_id.in_(sorted_pids),
                        ).delete(synchronize_session=False)

            return jsonify(order.to_dict(include_items=True)), 201

        except ValueError as exc:
            db.session.rollback()
            return jsonify({"error": str(exc)}), 400
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify({"error": "Checkout failed due to a database error"}), 500

    @app.get("/orders/<int:order_id>")
    def get_order(order_id: int):
        order = db.session.get(Order, order_id)
        if not order:
            return jsonify({"error": "Order not found"}), 404
        return jsonify(order.to_dict(include_items=True)), 200

    @app.post("/orders/<int:order_id>/cancel")
    def cancel_order(order_id: int):
        order = db.session.get(Order, order_id)
        if not order:
            return jsonify({"error": "Order not found"}), 404
        if order.status == "cancelled":
            return jsonify(order.to_dict(include_items=True)), 200
        try:
            # On PostgreSQL, trg_restore_stock_on_cancel restores product stock automatically
            order.status = "cancelled"
            if db.engine.dialect.name != "postgresql":
                for item in order.items:
                    if item.product:
                        item.product.stock += item.quantity
            if order.payment and order.payment.status == "completed":
                order.payment.status = "refunded"
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify({"error": "Failed to cancel order"}), 500
        return jsonify(order.to_dict(include_items=True)), 200

    @app.delete("/orders/<int:order_id>")
    def delete_order(order_id: int):
        order = db.session.get(Order, order_id)
        if not order:
            return jsonify({"error": "Order not found"}), 404
        try:
            db.session.delete(order)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify({"error": "Failed to delete order"}), 500
        return jsonify({"deleted": order_id}), 200

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
