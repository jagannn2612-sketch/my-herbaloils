import os
import re
import secrets
from datetime import datetime, timezone
from functools import wraps
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from db import get_next_sequence, init_db, orders_col, products_col, reviews_col

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "my-herbaloils-secret-key-change-in-prod")
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "herbaloils2026")

init_db()


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Unauthorized. Admin login required."}), 401
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper


def clean_doc(doc):
    if not doc:
        return None
    doc = dict(doc)
    doc.pop("_id", None)
    return doc


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error = None
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["is_admin"] = True
            return redirect(url_for("admin_page"))
        error = "Invalid username or password."
    return render_template("admin_login.html", error=error)


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("admin_login"))


@app.route("/admin")
@admin_required
def admin_page():
    return render_template("admin.html")


@app.route("/api/products", methods=["GET"])
def get_products():
    category = request.args.get("category", "").strip()
    search = request.args.get("q", "").strip()

    query = {}
    if category and category.lower() != "all":
        query["category"] = {"$regex": f"^{re.escape(category)}$", "$options": "i"}

    if search:
        regex = {"$regex": re.escape(search), "$options": "i"}
        query["$or"] = [{"name": regex}, {"short_desc": regex}, {"category": regex}]

    rows = products_col.find(query, {"_id": 0}).sort("id", 1)
    return jsonify({"products": list(rows)})


@app.route("/api/products/<int:product_id>/reviews", methods=["GET", "POST"])
def product_reviews(product_id):
    if request.method == "GET":
        rows = list(reviews_col.find({"product_id": product_id}, {"_id": 0}).sort("id", -1))
        return jsonify({"reviews": rows})

    data = request.get_json(silent=True) or {}
    author = (data.get("author") or "").strip()
    comment = (data.get("comment") or "").strip()
    rating = int(data.get("rating", 5))
    if not author or not comment or not (1 <= rating <= 5):
        return jsonify({"error": "Author, comment, and rating (1-5) are required."}), 400

    review_doc = {
        "id": get_next_sequence("review_id"),
        "product_id": product_id,
        "author": author,
        "rating": rating,
        "comment": comment,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }
    reviews_col.insert_one(review_doc)
    review_doc.pop("_id", None)
    return jsonify({"review": review_doc}), 201


@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json(silent=True) or {}
    customer = data.get("customer") or {}
    items = data.get("items") or []
    payment_method = (data.get("payment_method") or "card").strip().lower()

    required_fields = ["name", "email", "phone", "address", "city", "postal_code"]
    missing = [f for f in required_fields if not str(customer.get(f, "")).strip()]
    if missing:
        return jsonify({"error": f"Missing required customer fields: {', '.join(missing)}"}), 400

    if not items:
        return jsonify({"error": "Your cart is empty."}), 400

    if payment_method not in {"card", "upi", "netbanking", "cod"}:
        return jsonify({"error": "Invalid payment method."}), 400

    subtotal = 0.0
    verified_items = []

    for item in items:
        pid = int(item.get("product_id", 0))
        qty = int(item.get("quantity", 0))
        if qty <= 0:
            return jsonify({"error": "Item quantity must be at least 1."}), 400

        product = products_col.find_one({"id": pid})
        if not product:
            return jsonify({"error": f"Product ID {pid} not found."}), 404
        if product["stock"] < qty:
            return jsonify({"error": f"Insufficient stock for {product['name']}."}), 400

        line_total = round(product["price"] * qty, 2)
        subtotal += line_total
        verified_items.append(
            {
                "product_id": product["id"],
                "product_name": product["name"],
                "unit_price": product["price"],
                "quantity": qty,
                "line_total": line_total,
            }
        )

    subtotal = round(subtotal, 2)
    shipping_fee = 0.0 if subtotal >= 50.0 else 4.99
    tax = round(subtotal * 0.05, 2)
    total_amount = round(subtotal + shipping_fee + tax, 2)

    order_id = get_next_sequence("order_id")
    order_number = f"MHO-{datetime.now().strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"

    order_doc = {
        "id": order_id,
        "order_number": order_number,
        "customer_name": customer["name"].strip(),
        "customer_email": customer["email"].strip(),
        "customer_phone": customer["phone"].strip(),
        "shipping_address": customer["address"].strip(),
        "city": customer["city"].strip(),
        "postal_code": customer["postal_code"].strip(),
        "subtotal": subtotal,
        "shipping_fee": shipping_fee,
        "tax": tax,
        "total_amount": total_amount,
        "payment_method": payment_method,
        "payment_status": "pending",
        "transaction_id": None,
        "order_status": "pending",
        "items": verified_items,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }
    orders_col.insert_one(order_doc)

    return jsonify(
        {
            "order_id": order_id,
            "order_number": order_number,
            "subtotal": subtotal,
            "shipping_fee": shipping_fee,
            "tax": tax,
            "total_amount": total_amount,
            "payment_method": payment_method,
        }
    ), 201


@app.route("/api/payments/confirm", methods=["POST"])
def confirm_payment():
    data = request.get_json(silent=True) or {}
    order_number = (data.get("order_number") or "").strip()
    payment_method = (data.get("payment_method") or "card").strip().lower()
    payment_details = data.get("payment_details") or {}

    if not order_number:
        return jsonify({"error": "Order number is required."}), 400

    order = orders_col.find_one({"order_number": order_number})
    if not order:
        return jsonify({"error": "Order not found."}), 404

    if order.get("payment_status") == "paid":
        return jsonify({"error": "Order is already paid."}), 400

    if payment_method == "card":
        card_num = "".join(ch for ch in str(payment_details.get("card_number", "")) if ch.isdigit())
        expiry = str(payment_details.get("expiry", "")).strip()
        cvv = str(payment_details.get("cvv", "")).strip()
        if len(card_num) < 12 or len(expiry) < 4 or len(cvv) < 3:
            return jsonify({"error": "Please enter valid card details."}), 400
    elif payment_method == "upi":
        upi_id = str(payment_details.get("upi_id", "")).strip()
        if "@" not in upi_id:
            return jsonify({"error": "Please enter a valid UPI ID (e.g., name@upi)."}), 400
    elif payment_method == "netbanking":
        bank = str(payment_details.get("bank", "")).strip()
        if not bank:
            return jsonify({"error": "Please select a bank for NetBanking."}), 400

    for item in order.get("items", []):
        products_col.update_one(
            {"id": item["product_id"], "stock": {"$gte": item["quantity"]}},
            {"$inc": {"stock": -item["quantity"]}},
        )

    if payment_method == "cod":
        payment_status = "pending_cod"
        transaction_id = f"COD-{secrets.token_hex(4).upper()}"
    else:
        payment_status = "paid"
        transaction_id = f"PAY-{secrets.token_hex(5).upper()}"

    orders_col.update_one(
        {"id": order["id"]},
        {
            "$set": {
                "payment_status": payment_status,
                "transaction_id": transaction_id,
                "order_status": "processing",
            }
        },
    )
    updated = clean_doc(orders_col.find_one({"id": order["id"]}))
    return jsonify({"order": updated, "message": "Payment confirmed!"})


@app.route("/api/orders/<order_number>", methods=["GET"])
def get_order_by_number(order_number):
    order = clean_doc(orders_col.find_one({"order_number": order_number}))
    if not order:
        return jsonify({"error": "Order not found."}), 404
    return jsonify({"order": order})


@app.route("/api/admin/orders", methods=["GET"])
@admin_required
def admin_list_orders():
    status_filter = request.args.get("status", "").strip().lower()
    query = {}
    if status_filter and status_filter != "all":
        query["order_status"] = status_filter

    orders = list(orders_col.find(query, {"_id": 0}).sort("id", -1))

    all_orders = list(orders_col.find({}, {"_id": 0, "payment_status": 1, "total_amount": 1, "order_status": 1}))
    stats = {
        "total_orders": len(all_orders),
        "online_revenue": sum(o["total_amount"] for o in all_orders if o.get("payment_status") == "paid"),
        "total_revenue": sum(o["total_amount"] for o in all_orders),
        "active_orders": sum(1 for o in all_orders if o.get("order_status") in ("pending", "processing")),
    }

    return jsonify({"orders": orders, "stats": stats})


@app.route("/api/admin/orders/<int:order_id>", methods=["PATCH"])
@admin_required
def admin_update_order(order_id):
    data = request.get_json(silent=True) or {}
    new_status = (data.get("order_status") or "").strip().lower()
    if new_status not in {"pending", "processing", "shipped", "delivered", "cancelled"}:
        return jsonify({"error": "Invalid order status."}), 400

    res = orders_col.update_one({"id": order_id}, {"$set": {"order_status": new_status}})
    if res.matched_count == 0:
        return jsonify({"error": "Order not found."}), 404

    updated = clean_doc(orders_col.find_one({"id": order_id}))
    return jsonify({"order": updated})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
