import os
import re
import secrets
import smtplib
from email.message import EmailMessage
from datetime import datetime, timezone
from functools import wraps
import razorpay
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from db import get_next_sequence, init_db, orders_col, products_col, reviews_col, users_col

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "my-herbaloils-secret-key-change-in-prod")
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "herbaloils2026")

RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "")
razorpay_client = (
    razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
    if RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET
    else None
)

init_db()


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Unauthorized. Super Admin login required."}), 401
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper


def user_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Please sign in to your account."}), 401
            return redirect(url_for("user_account_page"))
        return fn(*args, **kwargs)
    return wrapper


def clean_doc(doc):
    if not doc:
        return None
    doc = dict(doc)
    doc.pop("_id", None)
    return doc


def send_order_confirmation_email(order):
    smtp_host = os.environ.get("SMTP_HOST", "")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER", "")
    smtp_pass = os.environ.get("SMTP_PASS", "")
    to_email = order.get("customer_email")
    if not to_email:
        return
    items_txt = "\n".join(
        f"- {i['product_name']} x {i['quantity']} = ${i['line_total']:.2f}"
        for i in order.get("items", [])
    )
    body = (
        f"Hi {order.get('customer_name')},\n\n"
        f"Thank you for your order with HERBAGLOW!\n"
        f"Order Number: {order.get('order_number')}\n"
        f"Payment Method: {order.get('payment_method', '').upper()} ({order.get('payment_status')})\n"
        f"Total: ${order.get('total_amount', 0):.2f}\n\n"
        f"Items:\n{items_txt}\n\n"
        f"Delivering To: {order.get('shipping_address')}, {order.get('city')} - {order.get('postal_code')}\n"
    )
    if not (smtp_host and smtp_user and smtp_pass):
        print(f"[EMAIL LOG] To: {to_email} | Order: {order.get('order_number')}")
        return
    try:
        msg = EmailMessage()
        msg["Subject"] = f"HERBAGLOW — Order Confirmed ({order.get('order_number')})"
        msg["From"] = smtp_user
        msg["To"] = to_email
        msg.set_content(body)
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
    except Exception as exc:
        print(f"[EMAIL ERROR] {exc}")


# -------------------- Storefront & User Panel Pages --------------------
@app.route("/")
def home():
    return render_template("index.html", razorpay_key_id=RAZORPAY_KEY_ID)


@app.route("/account")
def user_account_page():
    return render_template("account.html")


@app.route("/order-success/<order_number>")
def order_success_page(order_number):
    order = clean_doc(orders_col.find_one({"order_number": order_number}))
    if not order:
        return redirect(url_for("home"))
    return render_template("order_success.html", order=order)


# -------------------- User Auth & Account APIs --------------------
@app.route("/api/auth/register", methods=["POST"])
def register_user():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    password = data.get("password") or ""

    if not name or not email or len(password) < 6:
        return jsonify({"error": "Name, valid email, and password (min 6 chars) are required."}), 400

    if users_col.find_one({"email": email}):
        return jsonify({"error": "An account with this email already exists."}), 409

    user_id = get_next_sequence("user_id")
    user_doc = {
        "id": user_id,
        "name": name,
        "email": email,
        "phone": phone,
        "password_hash": generate_password_hash(password),
        "addresses": [],
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }
    users_col.insert_one(user_doc)

    session["user_id"] = user_id
    session["user_name"] = name
    session["user_email"] = email

    return jsonify({"user": {"id": user_id, "name": name, "email": email, "phone": phone}}), 201


@app.route("/api/auth/login", methods=["POST"])
def login_user():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = users_col.find_one({"email": email})
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password."}), 401

    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    session["user_email"] = user["email"]

    return jsonify(
        {
            "user": {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "phone": user.get("phone", ""),
            }
        }
    )


@app.route("/api/auth/logout", methods=["POST"])
def logout_user():
    session.pop("user_id", None)
    session.pop("user_name", None)
    session.pop("user_email", None)
    return jsonify({"message": "Logged out."})


@app.route("/api/auth/me", methods=["GET"])
def auth_me():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"user": None})
    user = users_col.find_one({"id": uid}, {"_id": 0, "password_hash": 0})
    return jsonify({"user": user})


@app.route("/api/user/orders", methods=["GET"])
@user_required
def user_orders():
    uid = session.get("user_id")
    email = session.get("user_email")
    orders = list(
        orders_col.find({"$or": [{"user_id": uid}, {"customer_email": email}]}, {"_id": 0}).sort("id", -1)
    )
    return jsonify({"orders": orders})


@app.route("/api/user/addresses", methods=["POST"])
@user_required
def add_user_address():
    uid = session.get("user_id")
    data = request.get_json(silent=True) or {}
    address = (data.get("address") or "").strip()
    city = (data.get("city") or "").strip()
    postal_code = (data.get("postal_code") or "").strip()
    if not address or not city or not postal_code:
        return jsonify({"error": "Address, city, and postal code are required."}), 400

    addr_obj = {"address": address, "city": city, "postal_code": postal_code}
    users_col.update_one({"id": uid}, {"$push": {"addresses": addr_obj}})
    return jsonify({"address": addr_obj}), 201


# -------------------- Products & Reviews APIs --------------------
@app.route("/api/products", methods=["GET"])
def get_products():
    category = request.args.get("category", "").strip()
    search = request.args.get("q", "").strip()

    query = {}
    if category and category.lower() != "all":
        query["category"] = {"$regex": f"^{re.escape(category)}$", "$options": "i"}

    if search:
        words = [w for w in search.split() if w]
        if words:
            query["$and"] = [
                {
                    "$or": [
                        {"name": {"$regex": re.escape(w), "$options": "i"}},
                        {"short_desc": {"$regex": re.escape(w), "$options": "i"}},
                        {"category": {"$regex": re.escape(w), "$options": "i"}},
                    ]
                }
                for w in words
            ]

    rows = products_col.find(query, {"_id": 0}).sort("id", 1)
    return jsonify({"products": list(rows)})


@app.route("/api/products/<int:product_id>/reviews", methods=["GET", "POST"])
def product_reviews(product_id):
    if request.method == "GET":
        rows = list(reviews_col.find({"product_id": product_id}, {"_id": 0}).sort("id", -1))
        return jsonify({"reviews": rows})

    data = request.get_json(silent=True) or {}
    author = (data.get("author") or session.get("user_name") or "").strip()
    comment = (data.get("comment") or "").strip()
    rating = int(data.get("rating", 5))
    if not author or not comment or not (1 <= rating <= 5):
        return jsonify({"error": "Author, comment, and rating (1-5) are required."}), 400

    review_doc = {
        "id": get_next_sequence("review_id"),
        "product_id": product_id,
        "user_id": session.get("user_id"),
        "author": author,
        "rating": rating,
        "comment": comment,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }
    reviews_col.insert_one(review_doc)
    review_doc.pop("_id", None)
    return jsonify({"review": review_doc}), 201


COUPONS = {
    "HERBAL10": {"type": "percent", "value": 10, "min_subtotal": 0, "label": "10% Off"},
    "WELCOME15": {"type": "percent", "value": 15, "min_subtotal": 30, "label": "15% Off ($30+ orders)"},
    "FREESHIP": {"type": "free_shipping", "value": 0, "min_subtotal": 0, "label": "Free Shipping"},
}


def compute_discount(coupon_code, subtotal, shipping_fee):
    code = (coupon_code or "").strip().upper()
    if not code or code not in COUPONS:
        return None, 0.0, shipping_fee
    c = COUPONS[code]
    if subtotal < c["min_subtotal"]:
        return None, 0.0, shipping_fee
    if c["type"] == "percent":
        discount = round(subtotal * (c["value"] / 100.0), 2)
        return code, discount, shipping_fee
    if c["type"] == "free_shipping":
        return code, 0.0, 0.0
    return None, 0.0, shipping_fee


@app.route("/api/coupons/validate", methods=["POST"])
def validate_coupon():
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip().upper()
    subtotal = float(data.get("subtotal", 0))
    shipping = 0.0 if subtotal >= 50.0 else 4.99
    if code not in COUPONS:
        return jsonify({"error": "Invalid coupon code. Try HERBAL10, WELCOME15, or FREESHIP."}), 400
    c = COUPONS[code]
    if subtotal < c["min_subtotal"]:
        return jsonify({"error": f"{code} requires a minimum order of ${c['min_subtotal']}."}), 400
    applied, discount, new_shipping = compute_discount(code, subtotal, shipping)
    return jsonify({"code": applied, "discount": discount, "shipping_fee": new_shipping, "label": c["label"]})


# -------------------- Orders & Razorpay Payment APIs --------------------
@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json(silent=True) or {}
    customer = data.get("customer") or {}
    items = data.get("items") or []
    payment_method = (data.get("payment_method") or "razorpay").strip().lower()

    required_fields = ["name", "email", "phone", "address", "city", "postal_code"]
    missing = [f for f in required_fields if not str(customer.get(f, "")).strip()]
    if missing:
        return jsonify({"error": f"Missing required customer fields: {', '.join(missing)}"}), 400

    if not items:
        return jsonify({"error": "Your cart is empty."}), 400

    if payment_method not in {"razorpay", "card", "upi", "netbanking", "cod"}:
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
    coupon_code, discount, shipping_fee = compute_discount(data.get("coupon_code"), subtotal, shipping_fee)
    taxable = max(0.0, subtotal - discount)
    tax = round(taxable * 0.05, 2)
    total_amount = round(taxable + shipping_fee + tax, 2)

    order_id = get_next_sequence("order_id")
    order_number = f"MHO-{datetime.now().strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"

    order_doc = {
        "id": order_id,
        "order_number": order_number,
        "user_id": session.get("user_id"),
        "customer_name": customer["name"].strip(),
        "customer_email": customer["email"].strip().lower(),
        "customer_phone": customer["phone"].strip(),
        "shipping_address": customer["address"].strip(),
        "city": customer["city"].strip(),
        "postal_code": customer["postal_code"].strip(),
        "subtotal": subtotal,
        "coupon_code": coupon_code,
        "discount": discount,
        "shipping_fee": shipping_fee,
        "tax": tax,
        "total_amount": total_amount,
        "payment_method": payment_method,
        "payment_status": "pending",
        "transaction_id": None,
        "razorpay_order_id": None,
        "razorpay_payment_id": None,
        "order_status": "pending",
        "items": verified_items,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }
    orders_col.insert_one(order_doc)

    # Auto-save delivery address to logged-in user's account if not already saved
    uid = session.get("user_id")
    if uid:
        addr_obj = {
            "address": customer["address"].strip(),
            "city": customer["city"].strip(),
            "postal_code": customer["postal_code"].strip(),
        }
        users_col.update_one(
            {"id": uid, "addresses": {"$ne": addr_obj}},
            {"$push": {"addresses": addr_obj}},
        )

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


@app.route("/api/payments/razorpay/create-order", methods=["POST"])
def razorpay_create_order():
    data = request.get_json(silent=True) or {}
    order_number = (data.get("order_number") or "").strip()
    order = orders_col.find_one({"order_number": order_number})
    if not order:
        return jsonify({"error": "Order not found."}), 404

    amount_paise = int(round(order["total_amount"] * 100))

    if razorpay_client:
        rzp_order = razorpay_client.order.create(
            {
                "amount": amount_paise,
                "currency": "INR",
                "receipt": order_number,
                "payment_capture": 1,
            }
        )
        rzp_order_id = rzp_order["id"]
        mode = "live_razorpay"
    else:
        rzp_order_id = f"order_rzp_{secrets.token_hex(6)}"
        mode = "test_simulation"

    orders_col.update_one(
        {"id": order["id"]},
        {"$set": {"razorpay_order_id": rzp_order_id}},
    )

    return jsonify(
        {
            "razorpay_order_id": rzp_order_id,
            "amount": amount_paise,
            "currency": "INR",
            "key_id": RAZORPAY_KEY_ID or "rzp_test_demo",
            "mode": mode,
            "order_number": order_number,
        }
    )


@app.route("/api/payments/razorpay/verify", methods=["POST"])
def razorpay_verify_payment():
    data = request.get_json(silent=True) or {}
    order_number = (data.get("order_number") or "").strip()
    rzp_order_id = (data.get("razorpay_order_id") or "").strip()
    rzp_payment_id = (data.get("razorpay_payment_id") or "").strip()
    rzp_signature = (data.get("razorpay_signature") or "").strip()

    order = orders_col.find_one({"order_number": order_number})
    if not order:
        return jsonify({"error": "Order not found."}), 404

    if razorpay_client:
        try:
            razorpay_client.utility.verify_payment_signature(
                {
                    "razorpay_order_id": rzp_order_id,
                    "razorpay_payment_id": rzp_payment_id,
                    "razorpay_signature": rzp_signature,
                }
            )
        except Exception:
            return jsonify({"error": "Razorpay signature verification failed."}), 400
    else:
        if not rzp_payment_id:
            rzp_payment_id = f"pay_rzp_{secrets.token_hex(6)}"

    for item in order.get("items", []):
        products_col.update_one(
            {"id": item["product_id"], "stock": {"$gte": item["quantity"]}},
            {"$inc": {"stock": -item["quantity"]}},
        )

    orders_col.update_one(
        {"id": order["id"]},
        {
            "$set": {
                "payment_method": "razorpay",
                "payment_status": "paid",
                "transaction_id": rzp_payment_id,
                "razorpay_order_id": rzp_order_id or order.get("razorpay_order_id"),
                "razorpay_payment_id": rzp_payment_id,
                "order_status": "processing",
            }
        },
    )

    updated = clean_doc(orders_col.find_one({"id": order["id"]}))
    send_order_confirmation_email(updated)
    return jsonify({"order": updated, "message": "Razorpay payment verified!"})


@app.route("/api/payments/confirm", methods=["POST"])
def confirm_payment():
    data = request.get_json(silent=True) or {}
    order_number = (data.get("order_number") or "").strip()
    payment_method = (data.get("payment_method") or "cod").strip().lower()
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
    send_order_confirmation_email(updated)
    return jsonify({"order": updated, "message": "Payment confirmed!"})


@app.route("/api/orders/<order_number>", methods=["GET"])
def get_order_by_number(order_number):
    order = clean_doc(orders_col.find_one({"order_number": order_number}))
    if not order:
        return jsonify({"error": "Order not found."}), 404
    return jsonify({"order": order})


# -------------------- Super Admin Panel Routes --------------------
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
        "registered_users": users_col.count_documents({}),
        "low_stock_count": products_col.count_documents({"stock": {"$lte": 10}}),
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


@app.route("/api/admin/products", methods=["POST"])
@admin_required
def admin_create_product():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    category = (data.get("category") or "Wellness").strip()
    volume = (data.get("volume") or "50 ml").strip()
    price = float(data.get("price", 0))
    stock = int(data.get("stock", 25))
    short_desc = (data.get("short_desc") or "").strip()
    image_url = (data.get("image_url") or "https://images.unsplash.com/photo-1608571423902-eed4a5ad8108?auto=format&fit=crop&w=800&q=80").strip()
    badge = (data.get("badge") or "New").strip()

    if not name or price <= 0:
        return jsonify({"error": "Product name and positive price are required."}), 400

    pid = get_next_sequence("product_id")
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") + f"-{pid}"
    doc = {
        "id": pid,
        "name": name,
        "slug": slug,
        "category": category,
        "volume": volume,
        "price": round(price, 2),
        "original_price": round(price * 1.15, 2),
        "stock": stock,
        "badge": badge,
        "image_url": image_url,
        "short_desc": short_desc or f"Pure {name} crafted by HERBAGLOW.",
        "benefits": "100% Pure|Cold-Pressed|Lab Tested",
    }
    products_col.insert_one(doc)
    doc.pop("_id", None)
    return jsonify({"product": doc}), 201


@app.route("/api/admin/products/<int:product_id>", methods=["PATCH", "DELETE"])
@admin_required
def admin_manage_product(product_id):
    if request.method == "DELETE":
        res = products_col.delete_one({"id": product_id})
        if res.deleted_count == 0:
            return jsonify({"error": "Product not found."}), 404
        return jsonify({"deleted": True})

    data = request.get_json(silent=True) or {}
    updates = {}
    if "price" in data:
        updates["price"] = round(float(data["price"]), 2)
    if "stock" in data:
        updates["stock"] = int(data["stock"])
    if "badge" in data:
        updates["badge"] = str(data["badge"]).strip()

    if not updates:
        return jsonify({"error": "No valid fields to update."}), 400

    res = products_col.update_one({"id": product_id}, {"$set": updates})
    if res.matched_count == 0:
        return jsonify({"error": "Product not found."}), 404

    updated = clean_doc(products_col.find_one({"id": product_id}))
    return jsonify({"product": updated})


@app.route("/api/admin/users", methods=["GET"])
@admin_required
def admin_list_users():
    users = list(users_col.find({}, {"_id": 0, "password_hash": 0}).sort("id", -1))
    return jsonify({"users": users})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
