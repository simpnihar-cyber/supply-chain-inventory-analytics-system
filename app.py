"""
Supply Chain & Inventory Analytics System — Flask Web Application.
Provides role-protected web routes for Dashboard, Suppliers, Purchase Orders,
Warehouse Inventory, Dispatch & Delivery Tracking, Reports/CSV Export,
and Machine Learning Delivery Delay Prediction.
"""
import csv
import io
import json
import os
import sqlite3
from datetime import date, datetime
from functools import wraps

from flask import (
    Flask,
    Response,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

from config import Config
from database.init_db import init_database
from ml.predict import load_model_bundle, predict_delivery_delay


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    # Ensure database exists on startup
    init_database(db_path=app.config["DATABASE_PATH"], seed=True, force_reset=False)

    def get_db():
        conn = sqlite3.connect(app.config["DATABASE_PATH"])
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def login_required(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Please sign in to access the system.", "warning")
                return redirect(url_for("login"))
            return view_func(*args, **kwargs)

        return wrapped

    @app.context_processor
    def inject_globals():
        return {
            "current_user": session.get("full_name"),
            "current_role": session.get("role"),
            "today_str": date.today().isoformat(),
        }

    # ------------------------------------------------------------------
    # Authentication Routes
    # ------------------------------------------------------------------
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if "user_id" in session:
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            conn = get_db()
            try:
                user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
            finally:
                conn.close()

            if user and check_password_hash(user["password_hash"], password):
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["full_name"] = user["full_name"]
                session["role"] = user["role"]
                flash(f"Welcome back, {user['full_name']}.", "success")
                return redirect(url_for("dashboard"))

            flash("Invalid username or password.", "danger")

        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been logged out.", "info")
        return redirect(url_for("login"))

    # ------------------------------------------------------------------
    # 1. Admin Dashboard
    # ------------------------------------------------------------------
    @app.route("/")
    @login_required
    def dashboard():
        conn = get_db()
        try:
            kpis = {
                "total_suppliers": conn.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0],
                "total_products": conn.execute("SELECT COUNT(*) FROM products").fetchone()[0],
                "total_orders": conn.execute("SELECT COUNT(*) FROM purchase_orders").fetchone()[0],
                "available_stock": conn.execute("SELECT COALESCE(SUM(stock_quantity), 0) FROM products").fetchone()[0],
                "pending_deliveries": conn.execute(
                    "SELECT COUNT(*) FROM delivery_records WHERE delivery_status = 'Pending'"
                ).fetchone()[0],
                "completed_deliveries": conn.execute(
                    "SELECT COUNT(*) FROM delivery_records WHERE delivery_status IN ('On Time', 'Delayed')"
                ).fetchone()[0],
                "on_time_deliveries": conn.execute(
                    "SELECT COUNT(*) FROM delivery_records WHERE delivery_status = 'On Time'"
                ).fetchone()[0],
                "delayed_deliveries": conn.execute(
                    "SELECT COUNT(*) FROM delivery_records WHERE delivery_status = 'Delayed'"
                ).fetchone()[0],
            }

            low_stock_items = conn.execute(
                """
                SELECT product_code, name, category, stock_quantity, min_stock_level, unit
                FROM products
                WHERE stock_quantity <= min_stock_level
                ORDER BY (min_stock_level - stock_quantity) DESC
                """
            ).fetchall()

            monthly_rows = conn.execute(
                """
                SELECT substr(order_date, 1, 7) AS month,
                       COUNT(*) AS order_count,
                       ROUND(COALESCE(SUM(total_amount), 0), 2) AS total_spend
                FROM purchase_orders
                GROUP BY substr(order_date, 1, 7)
                ORDER BY month ASC
                """
            ).fetchall()

            recent_orders = conn.execute(
                """
                SELECT po.po_number, s.company_name AS supplier_name, po.order_date,
                       po.expected_delivery_date, po.total_amount, po.status
                FROM purchase_orders po
                JOIN suppliers s ON po.supplier_id = s.id
                ORDER BY po.id DESC
                LIMIT 6
                """
            ).fetchall()
        finally:
            conn.close()

        chart_data = {
            "months": [r["month"] for r in monthly_rows],
            "monthly_spend": [float(r["total_spend"]) for r in monthly_rows],
            "monthly_orders": [int(r["order_count"]) for r in monthly_rows],
            "delivery_counts": [
                kpis["on_time_deliveries"],
                kpis["delayed_deliveries"],
                kpis["pending_deliveries"],
            ],
        }

        return render_template(
            "dashboard.html",
            kpis=kpis,
            low_stock_items=low_stock_items,
            recent_orders=recent_orders,
            chart_data=chart_data,
        )

    # ------------------------------------------------------------------
    # 2. Supplier Management
    # ------------------------------------------------------------------
    @app.route("/suppliers")
    @login_required
    def suppliers():
        search = request.args.get("q", "").strip()
        conn = get_db()
        try:
            query = """
                SELECT s.*,
                       COUNT(DISTINCT po.id) AS total_orders,
                       SUM(CASE WHEN dr.delivery_status = 'On Time' THEN 1 ELSE 0 END) AS on_time_count,
                       SUM(CASE WHEN dr.delivery_status = 'Delayed' THEN 1 ELSE 0 END) AS delayed_count,
                       ROUND(COALESCE(AVG(CASE WHEN dr.delivery_status IN ('On Time', 'Delayed') THEN dr.delay_days END), 0), 2) AS avg_delay_days
                FROM suppliers s
                LEFT JOIN purchase_orders po ON s.id = po.supplier_id
                LEFT JOIN shipments sh ON po.id = sh.purchase_order_id
                LEFT JOIN delivery_records dr ON sh.id = dr.shipment_id
            """
            params = []
            if search:
                query += " WHERE s.supplier_code LIKE ? OR s.name LIKE ? OR s.company_name LIKE ? OR s.email LIKE ?"
                like_q = f"%{search}%"
                params.extend([like_q, like_q, like_q, like_q])
            query += " GROUP BY s.id ORDER BY s.id DESC"
            supplier_list = conn.execute(query, params).fetchall()
        finally:
            conn.close()

        return render_template("suppliers.html", suppliers=supplier_list, search=search)

    @app.route("/suppliers/add", methods=["POST"])
    @login_required
    def add_supplier():
        code = request.form.get("supplier_code", "").strip().upper()
        name = request.form.get("name", "").strip()
        company = request.form.get("company_name", "").strip()
        contact = request.form.get("contact_number", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        try:
            reliability = float(request.form.get("reliability_score", 0.85))
        except ValueError:
            reliability = -1

        if not all([code, name, company, contact, email, address]) or not (0.0 <= reliability <= 1.0):
            flash("Please complete all supplier fields and ensure reliability score is between 0.0 and 1.0.", "danger")
            return redirect(url_for("suppliers"))

        conn = get_db()
        try:
            conn.execute(
                """
                INSERT INTO suppliers (supplier_code, name, company_name, contact_number, email, address, reliability_score, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'Active')
                """,
                (code, name, company, contact, email, address, round(reliability, 2)),
            )
            conn.commit()
            flash(f"Supplier {code} ({company}) registered successfully.", "success")
        except sqlite3.IntegrityError:
            flash(f"Supplier code '{code}' already exists.", "danger")
        finally:
            conn.close()

        return redirect(url_for("suppliers"))

    @app.route("/suppliers/<int:supplier_id>/edit", methods=["POST"])
    @login_required
    def edit_supplier(supplier_id):
        name = request.form.get("name", "").strip()
        company = request.form.get("company_name", "").strip()
        contact = request.form.get("contact_number", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        status = request.form.get("status", "Active")
        try:
            reliability = float(request.form.get("reliability_score", 0.85))
        except ValueError:
            reliability = -1

        if not all([name, company, contact, email, address]) or not (0.0 <= reliability <= 1.0):
            flash("Invalid supplier update values.", "danger")
            return redirect(url_for("suppliers"))

        conn = get_db()
        try:
            conn.execute(
                """
                UPDATE suppliers
                SET name = ?, company_name = ?, contact_number = ?, email = ?, address = ?, reliability_score = ?, status = ?
                WHERE id = ?
                """,
                (name, company, contact, email, address, round(reliability, 2), status, supplier_id),
            )
            conn.commit()
            flash("Supplier details updated successfully.", "success")
        finally:
            conn.close()

        return redirect(url_for("suppliers"))

    @app.route("/suppliers/<int:supplier_id>/delete", methods=["POST"])
    @login_required
    def delete_supplier(supplier_id):
        conn = get_db()
        try:
            conn.execute("DELETE FROM suppliers WHERE id = ?", (supplier_id,))
            conn.commit()
            flash("Supplier deleted successfully.", "success")
        except sqlite3.IntegrityError:
            flash("Cannot delete supplier because existing purchase orders reference this supplier.", "danger")
        finally:
            conn.close()

        return redirect(url_for("suppliers"))

    # ------------------------------------------------------------------
    # 3. Purchase Order Management
    # ------------------------------------------------------------------
    @app.route("/purchase-orders")
    @login_required
    def purchase_orders():
        status_filter = request.args.get("status", "").strip()
        conn = get_db()
        try:
            query = """
                SELECT po.*,
                       s.company_name AS supplier_name,
                       s.supplier_code,
                       GROUP_CONCAT(p.name || ' (x' || poi.quantity || ')', ', ') AS items_summary
                FROM purchase_orders po
                JOIN suppliers s ON po.supplier_id = s.id
                LEFT JOIN purchase_order_items poi ON po.id = poi.purchase_order_id
                LEFT JOIN products p ON poi.product_id = p.id
            """
            params = []
            if status_filter:
                query += " WHERE po.status = ?"
                params.append(status_filter)
            query += " GROUP BY po.id ORDER BY po.id DESC"
            orders = conn.execute(query, params).fetchall()

            supplier_opts = conn.execute(
                "SELECT id, supplier_code, company_name FROM suppliers WHERE status = 'Active' ORDER BY company_name"
            ).fetchall()
            product_opts = conn.execute(
                "SELECT id, product_code, name, unit_price, stock_quantity FROM products ORDER BY name"
            ).fetchall()
        finally:
            conn.close()

        return render_template(
            "purchase_orders.html",
            orders=orders,
            suppliers=supplier_opts,
            products=product_opts,
            status_filter=status_filter,
        )

    @app.route("/purchase-orders/add", methods=["POST"])
    @login_required
    def add_purchase_order():
        try:
            supplier_id = int(request.form.get("supplier_id", 0))
            product_id = int(request.form.get("product_id", 0))
            quantity = int(request.form.get("quantity", 0))
            unit_price = float(request.form.get("unit_price", 0))
        except ValueError:
            flash("Invalid numeric values for purchase order.", "danger")
            return redirect(url_for("purchase_orders"))

        order_date = request.form.get("order_date", "").strip()
        expected_date = request.form.get("expected_delivery_date", "").strip()
        notes = request.form.get("notes", "").strip()

        if supplier_id <= 0 or product_id <= 0 or quantity <= 0 or unit_price <= 0 or not order_date or not expected_date:
            flash("Please provide valid supplier, product, positive quantity, positive price, and dates.", "danger")
            return redirect(url_for("purchase_orders"))

        if expected_date < order_date:
            flash("Expected delivery date cannot be earlier than the order date.", "danger")
            return redirect(url_for("purchase_orders"))

        total_amount = round(quantity * unit_price, 2)

        conn = get_db()
        try:
            next_num = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM purchase_orders").fetchone()[0]
            po_number = f"PO-{date.today().year}-{next_num:04d}"

            cur = conn.execute(
                """
                INSERT INTO purchase_orders (po_number, supplier_id, order_date, expected_delivery_date, total_amount, status, notes, created_by)
                VALUES (?, ?, ?, ?, ?, 'Pending', ?, ?)
                """,
                (po_number, supplier_id, order_date, expected_date, total_amount, notes, session.get("user_id")),
            )
            po_id = cur.lastrowid

            conn.execute(
                """
                INSERT INTO purchase_order_items (purchase_order_id, product_id, quantity, unit_price, line_total)
                VALUES (?, ?, ?, ?, ?)
                """,
                (po_id, product_id, quantity, unit_price, total_amount),
            )
            conn.commit()
            flash(f"Purchase Order {po_number} created (Total: INR {total_amount:,.2f}).", "success")
        except sqlite3.IntegrityError as exc:
            flash(f"Could not create purchase order: {exc}", "danger")
        finally:
            conn.close()

        return redirect(url_for("purchase_orders"))

    @app.route("/purchase-orders/<int:po_id>/status", methods=["POST"])
    @login_required
    def update_purchase_order_status(po_id):
        new_status = request.form.get("status", "").strip()
        valid_statuses = {"Pending", "Approved", "Dispatched", "Delivered", "Cancelled"}
        if new_status not in valid_statuses:
            flash("Invalid order status.", "danger")
            return redirect(url_for("purchase_orders"))

        conn = get_db()
        try:
            po = conn.execute("SELECT * FROM purchase_orders WHERE id = ?", (po_id,)).fetchone()
            if not po:
                flash("Purchase order not found.", "danger")
                return redirect(url_for("purchase_orders"))

            conn.execute("UPDATE purchase_orders SET status = ? WHERE id = ?", (new_status, po_id))

            # If marked Delivered directly, ensure stock is credited once
            if new_status == "Delivered":
                already_received = conn.execute(
                    "SELECT COUNT(*) FROM inventory_transactions WHERE reference_type = 'Purchase Order' AND reference_id = ?",
                    (po["po_number"],),
                ).fetchone()[0]
                if already_received == 0:
                    items = conn.execute(
                        "SELECT product_id, quantity FROM purchase_order_items WHERE purchase_order_id = ?",
                        (po_id,),
                    ).fetchall()
                    for item in items:
                        conn.execute(
                            "UPDATE products SET stock_quantity = stock_quantity + ? WHERE id = ?",
                            (item["quantity"], item["product_id"]),
                        )
                        conn.execute(
                            """
                            INSERT INTO inventory_transactions (product_id, transaction_type, quantity, reference_type, reference_id, remarks)
                            VALUES (?, 'IN', ?, 'Purchase Order', ?, 'Stock received from delivered PO')
                            """,
                            (item["product_id"], item["quantity"], po["po_number"]),
                        )

            conn.commit()
            flash(f"Order {po['po_number']} status updated to {new_status}.", "success")
        finally:
            conn.close()

        return redirect(url_for("purchase_orders"))

    # ------------------------------------------------------------------
    # 4. Warehouse & Inventory Management
    # ------------------------------------------------------------------
    @app.route("/inventory")
    @login_required
    def inventory():
        cat_filter = request.args.get("category", "").strip()
        search = request.args.get("q", "").strip()
        conn = get_db()
        try:
            query = "SELECT * FROM products WHERE 1=1"
            params = []
            if cat_filter:
                query += " AND category = ?"
                params.append(cat_filter)
            if search:
                query += " AND (product_code LIKE ? OR name LIKE ? OR category LIKE ?)"
                like_q = f"%{search}%"
                params.extend([like_q, like_q, like_q])
            query += " ORDER BY (stock_quantity <= min_stock_level) DESC, id DESC"
            products = conn.execute(query, params).fetchall()

            categories = [
                r["category"]
                for r in conn.execute("SELECT DISTINCT category FROM products ORDER BY category").fetchall()
            ]
            transactions = conn.execute(
                """
                SELECT it.*, p.product_code, p.name AS product_name
                FROM inventory_transactions it
                JOIN products p ON it.product_id = p.id
                ORDER BY it.id DESC
                LIMIT 20
                """
            ).fetchall()
            low_stock_count = conn.execute(
                "SELECT COUNT(*) FROM products WHERE stock_quantity <= min_stock_level"
            ).fetchone()[0]
        finally:
            conn.close()

        return render_template(
            "inventory.html",
            products=products,
            categories=categories,
            transactions=transactions,
            cat_filter=cat_filter,
            search=search,
            low_stock_count=low_stock_count,
        )

    @app.route("/inventory/products/add", methods=["POST"])
    @login_required
    def add_product():
        code = request.form.get("product_code", "").strip().upper()
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "").strip()
        unit = request.form.get("unit", "Units").strip() or "Units"
        try:
            unit_price = float(request.form.get("unit_price", 0))
            stock_qty = int(request.form.get("stock_quantity", 0))
            min_stock = int(request.form.get("min_stock_level", 20))
        except ValueError:
            flash("Invalid numeric values for product.", "danger")
            return redirect(url_for("inventory"))

        if not all([code, name, category]) or unit_price <= 0 or stock_qty < 0 or min_stock < 0:
            flash("Product price must be positive and stock quantities cannot be negative.", "danger")
            return redirect(url_for("inventory"))

        conn = get_db()
        try:
            cur = conn.execute(
                """
                INSERT INTO products (product_code, name, category, unit_price, stock_quantity, min_stock_level, unit)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (code, name, category, round(unit_price, 2), stock_qty, min_stock, unit),
            )
            prod_id = cur.lastrowid
            if stock_qty > 0:
                conn.execute(
                    """
                    INSERT INTO inventory_transactions (product_id, transaction_type, quantity, reference_type, reference_id, remarks)
                    VALUES (?, 'IN', ?, 'Opening Stock', ?, 'Initial stock on product creation')
                    """,
                    (prod_id, stock_qty, code),
                )
            conn.commit()
            flash(f"Product {code} ({name}) added to inventory.", "success")
        except sqlite3.IntegrityError:
            flash(f"Product code '{code}' already exists.", "danger")
        finally:
            conn.close()

        return redirect(url_for("inventory"))

    @app.route("/inventory/products/<int:product_id>/edit", methods=["POST"])
    @login_required
    def edit_product(product_id):
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "").strip()
        unit = request.form.get("unit", "Units").strip() or "Units"
        try:
            unit_price = float(request.form.get("unit_price", 0))
            min_stock = int(request.form.get("min_stock_level", 20))
        except ValueError:
            flash("Invalid numeric values.", "danger")
            return redirect(url_for("inventory"))

        if not all([name, category]) or unit_price <= 0 or min_stock < 0:
            flash("Please provide valid product name, category, positive price, and non-negative minimum stock.", "danger")
            return redirect(url_for("inventory"))

        conn = get_db()
        try:
            conn.execute(
                """
                UPDATE products
                SET name = ?, category = ?, unit_price = ?, min_stock_level = ?, unit = ?
                WHERE id = ?
                """,
                (name, category, round(unit_price, 2), min_stock, unit, product_id),
            )
            conn.commit()
            flash("Product updated successfully.", "success")
        finally:
            conn.close()

        return redirect(url_for("inventory"))

    @app.route("/inventory/products/<int:product_id>/delete", methods=["POST"])
    @login_required
    def delete_product(product_id):
        conn = get_db()
        try:
            conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
            conn.commit()
            flash("Product removed from catalog.", "success")
        except sqlite3.IntegrityError:
            flash("Cannot remove product because it is linked to existing purchase orders.", "danger")
        finally:
            conn.close()

        return redirect(url_for("inventory"))

    @app.route("/inventory/transactions/add", methods=["POST"])
    @login_required
    def add_inventory_transaction():
        try:
            product_id = int(request.form.get("product_id", 0))
            quantity = int(request.form.get("quantity", 0))
        except ValueError:
            flash("Invalid product or quantity.", "danger")
            return redirect(url_for("inventory"))

        tx_type = request.form.get("transaction_type", "").strip().upper()
        remarks = request.form.get("remarks", "").strip() or "Manual stock adjustment"

        if product_id <= 0 or quantity <= 0 or tx_type not in ("IN", "OUT"):
            flash("Select a product, valid transaction type (IN/OUT), and positive quantity.", "danger")
            return redirect(url_for("inventory"))

        conn = get_db()
        try:
            product = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
            if not product:
                flash("Selected product does not exist.", "danger")
                return redirect(url_for("inventory"))

            if tx_type == "OUT" and quantity > product["stock_quantity"]:
                flash(
                    f"Blocked: Cannot remove {quantity} {product['unit']} of {product['name']}. "
                    f"Only {product['stock_quantity']} available (negative inventory prevented).",
                    "danger",
                )
                return redirect(url_for("inventory"))

            delta = quantity if tx_type == "IN" else -quantity
            conn.execute(
                "UPDATE products SET stock_quantity = stock_quantity + ? WHERE id = ?",
                (delta, product_id),
            )
            conn.execute(
                """
                INSERT INTO inventory_transactions (product_id, transaction_type, quantity, reference_type, reference_id, remarks)
                VALUES (?, ?, ?, 'Manual', '', ?)
                """,
                (product_id, tx_type, quantity, remarks),
            )
            conn.commit()
            flash(f"Recorded {tx_type} stock of {quantity} for {product['name']}.", "success")
        finally:
            conn.close()

        return redirect(url_for("inventory"))

    # ------------------------------------------------------------------
    # 5. Dispatch & Delivery Tracking
    # ------------------------------------------------------------------
    @app.route("/deliveries")
    @login_required
    def deliveries():
        status_filter = request.args.get("status", "").strip()
        conn = get_db()
        try:
            query = """
                SELECT sh.id AS shipment_id, sh.shipment_code, sh.dispatch_date, sh.expected_delivery_date,
                       sh.shipping_distance_km, sh.transportation_mode, sh.weather_condition, sh.status AS shipment_status,
                       po.po_number, s.company_name AS supplier_name,
                       dr.actual_delivery_date, dr.delivery_status, dr.delay_days, dr.remarks
                FROM shipments sh
                JOIN purchase_orders po ON sh.purchase_order_id = po.id
                JOIN suppliers s ON po.supplier_id = s.id
                JOIN delivery_records dr ON sh.id = dr.shipment_id
            """
            params = []
            if status_filter:
                query += " WHERE dr.delivery_status = ?"
                params.append(status_filter)
            query += " ORDER BY sh.id DESC"
            shipments = conn.execute(query, params).fetchall()

            dispatchable_pos = conn.execute(
                """
                SELECT po.id, po.po_number, po.expected_delivery_date, s.company_name
                FROM purchase_orders po
                JOIN suppliers s ON po.supplier_id = s.id
                WHERE po.status IN ('Pending', 'Approved')
                  AND po.id NOT IN (SELECT purchase_order_id FROM shipments)
                ORDER BY po.id DESC
                """
            ).fetchall()
        finally:
            conn.close()

        return render_template(
            "deliveries.html",
            shipments=shipments,
            dispatchable_pos=dispatchable_pos,
            status_filter=status_filter,
        )

    @app.route("/deliveries/dispatch", methods=["POST"])
    @login_required
    def dispatch_shipment():
        try:
            po_id = int(request.form.get("purchase_order_id", 0))
            distance = float(request.form.get("shipping_distance_km", 0))
        except ValueError:
            flash("Invalid purchase order or shipping distance.", "danger")
            return redirect(url_for("deliveries"))

        dispatch_date = request.form.get("dispatch_date", "").strip()
        mode = request.form.get("transportation_mode", "Road").strip()
        weather = request.form.get("weather_condition", "Clear").strip()

        if po_id <= 0 or distance <= 0 or not dispatch_date:
            flash("Please select a purchase order, dispatch date, and positive distance.", "danger")
            return redirect(url_for("deliveries"))

        conn = get_db()
        try:
            po = conn.execute("SELECT * FROM purchase_orders WHERE id = ?", (po_id,)).fetchone()
            if not po:
                flash("Purchase order not found.", "danger")
                return redirect(url_for("deliveries"))

            next_num = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM shipments").fetchone()[0]
            shipment_code = f"SHP-{date.today().year}-{next_num:04d}"

            cur = conn.execute(
                """
                INSERT INTO shipments (shipment_code, purchase_order_id, dispatch_date, expected_delivery_date, shipping_distance_km, transportation_mode, weather_condition, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'In Transit')
                """,
                (shipment_code, po_id, dispatch_date, po["expected_delivery_date"], round(distance, 1), mode, weather),
            )
            ship_id = cur.lastrowid

            conn.execute(
                """
                INSERT INTO delivery_records (shipment_id, actual_delivery_date, delivery_status, delay_days, remarks)
                VALUES (?, NULL, 'Pending', 0, 'Dispatched and in transit')
                """,
                (ship_id,),
            )
            conn.execute("UPDATE purchase_orders SET status = 'Dispatched' WHERE id = ?", (po_id,))
            conn.commit()
            flash(f"Shipment {shipment_code} dispatched for {po['po_number']}.", "success")
        finally:
            conn.close()

        return redirect(url_for("deliveries"))

    @app.route("/deliveries/<int:shipment_id>/complete", methods=["POST"])
    @login_required
    def complete_delivery(shipment_id):
        actual_date_str = request.form.get("actual_delivery_date", "").strip()
        remarks = request.form.get("remarks", "").strip()

        if not actual_date_str:
            flash("Please enter the actual delivery date.", "danger")
            return redirect(url_for("deliveries"))

        conn = get_db()
        try:
            sh = conn.execute(
                """
                SELECT sh.*, po.po_number
                FROM shipments sh
                JOIN purchase_orders po ON sh.purchase_order_id = po.id
                WHERE sh.id = ?
                """,
                (shipment_id,),
            ).fetchone()
            if not sh:
                flash("Shipment record not found.", "danger")
                return redirect(url_for("deliveries"))

            if actual_date_str < sh["dispatch_date"]:
                flash("Actual delivery date cannot be earlier than dispatch date.", "danger")
                return redirect(url_for("deliveries"))

            exp_dt = datetime.strptime(sh["expected_delivery_date"], "%Y-%m-%d").date()
            act_dt = datetime.strptime(actual_date_str, "%Y-%m-%d").date()
            delay_days = max(0, (act_dt - exp_dt).days)
            deliv_status = "Delayed" if delay_days > 0 else "On Time"
            ship_status = "Delayed" if delay_days > 0 else "Delivered"

            conn.execute(
                """
                UPDATE delivery_records
                SET actual_delivery_date = ?, delivery_status = ?, delay_days = ?, remarks = ?, updated_at = datetime('now')
                WHERE shipment_id = ?
                """,
                (actual_date_str, deliv_status, delay_days, remarks or ("Delayed arrival" if delay_days > 0 else "Delivered on time"), shipment_id),
            )
            conn.execute("UPDATE shipments SET status = ? WHERE id = ?", (ship_status, shipment_id))
            conn.execute("UPDATE purchase_orders SET status = 'Delivered' WHERE id = ?", (sh["purchase_order_id"],))

            # Add incoming warehouse stock once for delivered PO items
            already_logged = conn.execute(
                "SELECT COUNT(*) FROM inventory_transactions WHERE reference_type = 'Purchase Order' AND reference_id = ?",
                (sh["po_number"],),
            ).fetchone()[0]
            if already_logged == 0:
                items = conn.execute(
                    "SELECT product_id, quantity FROM purchase_order_items WHERE purchase_order_id = ?",
                    (sh["purchase_order_id"],),
                ).fetchall()
                for item in items:
                    conn.execute(
                        "UPDATE products SET stock_quantity = stock_quantity + ? WHERE id = ?",
                        (item["quantity"], item["product_id"]),
                    )
                    conn.execute(
                        """
                        INSERT INTO inventory_transactions (product_id, transaction_type, quantity, reference_type, reference_id, remarks)
                        VALUES (?, 'IN', ?, 'Purchase Order', ?, ?)
                        """,
                        (item["product_id"], item["quantity"], sh["po_number"], f"Received via {sh['shipment_code']}"),
                    )

            conn.commit()
            flash(f"Delivery recorded for {sh['shipment_code']}: {deliv_status} ({delay_days} day(s) delay).", "success")
        finally:
            conn.close()

        return redirect(url_for("deliveries"))

    # ------------------------------------------------------------------
    # 6. Reports & Analytics + CSV Export
    # ------------------------------------------------------------------
    def fetch_report_datasets(conn):
        supplier_perf = conn.execute(
            """
            SELECT s.supplier_code, s.company_name, s.reliability_score,
                   COUNT(DISTINCT po.id) AS total_orders,
                   ROUND(COALESCE(SUM(po.total_amount), 0), 2) AS total_order_value,
                   SUM(CASE WHEN dr.delivery_status = 'On Time' THEN 1 ELSE 0 END) AS on_time_deliveries,
                   SUM(CASE WHEN dr.delivery_status = 'Delayed' THEN 1 ELSE 0 END) AS delayed_deliveries,
                   ROUND(COALESCE(AVG(CASE WHEN dr.delivery_status IN ('On Time', 'Delayed') THEN dr.delay_days END), 0), 2) AS avg_delay_days
            FROM suppliers s
            LEFT JOIN purchase_orders po ON s.id = po.supplier_id
            LEFT JOIN shipments sh ON po.id = sh.purchase_order_id
            LEFT JOIN delivery_records dr ON sh.id = dr.shipment_id
            GROUP BY s.id
            ORDER BY total_order_value DESC
            """
        ).fetchall()

        inventory_report = conn.execute(
            """
            SELECT product_code, name, category, unit_price, stock_quantity, min_stock_level,
                   ROUND(unit_price * stock_quantity, 2) AS stock_value,
                   CASE WHEN stock_quantity <= min_stock_level THEN 'Low Stock' ELSE 'Healthy' END AS stock_status
            FROM products
            ORDER BY stock_status DESC, category ASC
            """
        ).fetchall()

        po_report = conn.execute(
            """
            SELECT po.po_number, s.company_name AS supplier_name, po.order_date,
                   po.expected_delivery_date, po.total_amount, po.status
            FROM purchase_orders po
            JOIN suppliers s ON po.supplier_id = s.id
            ORDER BY po.order_date DESC
            """
        ).fetchall()

        delay_by_mode = conn.execute(
            """
            SELECT sh.transportation_mode,
                   COUNT(*) AS total_shipments,
                   SUM(CASE WHEN dr.delivery_status = 'Delayed' THEN 1 ELSE 0 END) AS delayed_count,
                   ROUND(COALESCE(AVG(dr.delay_days), 0), 2) AS avg_delay_days
            FROM shipments sh
            JOIN delivery_records dr ON sh.id = dr.shipment_id
            WHERE dr.delivery_status IN ('On Time', 'Delayed')
            GROUP BY sh.transportation_mode
            """
        ).fetchall()

        monthly_trends = conn.execute(
            """
            SELECT substr(po.order_date, 1, 7) AS month,
                   COUNT(DISTINCT po.id) AS total_orders,
                   ROUND(COALESCE(SUM(po.total_amount), 0), 2) AS total_spend,
                   SUM(CASE WHEN dr.delivery_status = 'Delayed' THEN 1 ELSE 0 END) AS delayed_orders
            FROM purchase_orders po
            LEFT JOIN shipments sh ON po.id = sh.purchase_order_id
            LEFT JOIN delivery_records dr ON sh.id = dr.shipment_id
            GROUP BY substr(po.order_date, 1, 7)
            ORDER BY month ASC
            """
        ).fetchall()

        return {
            "suppliers": supplier_perf,
            "inventory": inventory_report,
            "purchase_orders": po_report,
            "deliveries": delay_by_mode,
            "monthly_trends": monthly_trends,
        }

    @app.route("/reports")
    @login_required
    def reports():
        conn = get_db()
        try:
            data = fetch_report_datasets(conn)
        finally:
            conn.close()

        return render_template("reports.html", **data)

    @app.route("/reports/export/<report_type>")
    @login_required
    def export_report_csv(report_type):
        conn = get_db()
        try:
            datasets = fetch_report_datasets(conn)
        finally:
            conn.close()

        if report_type not in datasets:
            flash("Requested report type does not exist.", "danger")
            return redirect(url_for("reports"))

        rows = datasets[report_type]
        output = io.StringIO()
        writer = csv.writer(output)
        if rows:
            headers = rows[0].keys()
            writer.writerow(headers)
            for row in rows:
                writer.writerow([row[h] for h in headers])
        else:
            writer.writerow(["No records found"])

        return Response(
            output.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment; filename={report_type}_report.csv"},
        )

    # ------------------------------------------------------------------
    # 7. Machine Learning Prediction Page
    # ------------------------------------------------------------------
    @app.route("/predict", methods=["GET", "POST"])
    @login_required
    def predict():
        bundle = load_model_bundle()
        metrics = {}
        if os.path.exists(app.config["METRICS_PATH"]):
            with open(app.config["METRICS_PATH"], "r", encoding="utf-8") as f:
                metrics = json.load(f)

        conn = get_db()
        try:
            supplier_opts = conn.execute(
                "SELECT id, supplier_code, company_name, reliability_score FROM suppliers ORDER BY company_name"
            ).fetchall()
        finally:
            conn.close()

        form_data = {
            "supplier_reliability": "0.85",
            "product_category": "Electronics",
            "order_quantity": "40",
            "unit_price": "2500",
            "warehouse_stock": "120",
            "shipping_distance": "450",
            "transportation_mode": "Road",
            "weather_condition": "Clear",
            "planned_lead_days": "5",
            "order_month": str(date.today().month),
        }
        prediction = None

        if request.method == "POST":
            form_data = {k: request.form.get(k, v) for k, v in form_data.items()}
            try:
                prediction = predict_delivery_delay(form_data)
            except Exception as exc:
                flash(f"Prediction failed: {exc}", "danger")

        return render_template(
            "predict.html",
            categories=bundle["categories"]["product_category"],
            modes=bundle["categories"]["transportation_mode"],
            weathers=bundle["categories"]["weather_condition"],
            suppliers=supplier_opts,
            form_data=form_data,
            prediction=prediction,
            metrics=metrics,
        )

    return app


app = create_app()

if __name__ == "__main__":
    debug_mode = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="127.0.0.1", port=5000, debug=debug_mode)
