"""
Automatic SQLite database initialization and seed script.
Creates all tables from schema.sql and inserts realistic sample operational records
so the web application works immediately after setup.
"""
import os
import random
import sqlite3
import sys
from datetime import date, timedelta
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from config import Config


def get_connection(db_path=None):
    """Return a SQLite connection with foreign keys enabled and dict-like rows."""
    path = db_path or Config.DATABASE_PATH
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_database(db_path=None, seed=True, force_reset=False):
    """Create schema and optionally populate initial sample records."""
    path = db_path or Config.DATABASE_PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)

    if force_reset and os.path.exists(path):
        os.remove(path)

    with open(Config.SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    conn = get_connection(path)
    try:
        conn.executescript(schema_sql)
        conn.commit()

        if seed:
            existing_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            if existing_users == 0:
                seed_initial_data(conn)
                conn.commit()
    finally:
        conn.close()


def seed_initial_data(conn):
    """Insert realistic operational seed records across all 8 relational tables."""
    rng = random.Random(42)

    # 1. Users (admin and inventory manager; read credentials from env if set)
    admin_pwd = os.environ.get("ADMIN_PASSWORD", "admin123")
    manager_pwd = os.environ.get("MANAGER_PASSWORD", "manager123")
    users = [
        ("admin", "System Administrator", "admin@supplychain.local", generate_password_hash(admin_pwd), "admin"),
        ("manager", "Warehouse Manager", "manager@supplychain.local", generate_password_hash(manager_pwd), "manager"),
    ]
    conn.executemany(
        "INSERT INTO users (username, full_name, email, password_hash, role) VALUES (?, ?, ?, ?, ?)",
        users,
    )
    admin_id = conn.execute("SELECT id FROM users WHERE username = 'admin'").fetchone()["id"]

    # 2. Suppliers
    suppliers_data = [
        ("SUP-001", "Rajesh Sharma", "Apex Industrial Components Pvt Ltd", "+91-9811011223", "rajesh@apexindustrial.example", "Plot 14, Okhla Phase II, New Delhi", 0.94, "Active"),
        ("SUP-002", "Anita Verma", "BlueLine Logistics & Hardware", "+91-9820455667", "anita@bluelinehw.example", "MIDC Industrial Area, Pune, Maharashtra", 0.89, "Active"),
        ("SUP-003", "Vikram Nair", "Coastal Packaging Solutions", "+91-9845122334", "vikram@coastalpack.example", "Peenya Industrial Estate, Bengaluru", 0.82, "Active"),
        ("SUP-004", "Meera Patel", "Zenith Electricals & Sensors", "+91-9898765432", "meera@zenithsensors.example", "GIDC Vatva, Ahmedabad, Gujarat", 0.91, "Active"),
        ("SUP-005", "Suresh Iyer", "Deccan Fasteners & Metals", "+91-9840998877", "suresh@deccanmetals.example", "Ambattur Industrial Estate, Chennai", 0.74, "Active"),
        ("SUP-006", "Priya Kulkarni", "Metro Polymer Supplies", "+91-9765432109", "priya@metropolymer.example", "Bhosari Industrial Zone, Pune", 0.86, "Active"),
        ("SUP-007", "Arjun Malhotra", "NorthStar Cold Chain Tech", "+91-9818223344", "arjun@northstarcold.example", "Sector 18, Gurugram, Haryana", 0.68, "Active"),
        ("SUP-008", "Kavita Rao", "GreenLeaf Raw Materials", "+91-9886112299", "kavita@greenleafraw.example", "Jeedimetla Industrial Area, Hyderabad", 0.95, "Active"),
    ]
    conn.executemany(
        """
        INSERT INTO suppliers (supplier_code, name, company_name, contact_number, email, address, reliability_score, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        suppliers_data,
    )
    supplier_rows = conn.execute("SELECT id, supplier_code, reliability_score FROM suppliers").fetchall()

    # 3. Products (includes intentional low-stock items to demonstrate alerts)
    products_data = [
        ("PRD-001", "Industrial Servo Motor 2HP", "Electronics", 14500.0, 48, 15, "Units"),
        ("PRD-002", "IoT Temperature Sensor", "Electronics", 1850.0, 12, 25, "Units"),      # Low stock
        ("PRD-003", "PLC Control Board v4", "Electronics", 9200.0, 32, 10, "Units"),
        ("PRD-004", "Corrugated Shipping Box (Large)", "Packaging", 85.0, 620, 200, "Boxes"),
        ("PRD-005", "Heavy-Duty Stretch Wrap Roll", "Packaging", 420.0, 18, 40, "Rolls"),     # Low stock
        ("PRD-006", "Bubble Cushioning Roll 50m", "Packaging", 680.0, 95, 30, "Rolls"),
        ("PRD-007", "Stainless Steel Hex Bolt M12", "Hardware", 18.0, 2400, 500, "Pieces"),
        ("PRD-008", "Hydraulic Pressure Valve", "Hardware", 3400.0, 27, 15, "Units"),
        ("PRD-009", "Ball Bearing SKF-6205", "Hardware", 540.0, 14, 30, "Units"),             # Low stock
        ("PRD-010", "Aluminum Extrusion Bar 2m", "Raw Materials", 1250.0, 140, 40, "Bars"),
        ("PRD-011", "HDPE Polymer Granules 25kg", "Raw Materials", 3100.0, 65, 20, "Bags"),
        ("PRD-012", "Copper Winding Wire 10kg", "Raw Materials", 7800.0, 9, 15, "Coils"),     # Low stock
        ("PRD-013", "Barcode Thermal Printer", "Warehouse Gear", 11200.0, 22, 8, "Units"),
        ("PRD-014", "Handheld RFID Scanner", "Warehouse Gear", 6900.0, 35, 10, "Units"),
        ("PRD-015", "Safety Helmet & Vest Kit", "Safety", 750.0, 85, 25, "Kits"),
    ]
    conn.executemany(
        """
        INSERT INTO products (product_code, name, category, unit_price, stock_quantity, min_stock_level, unit)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        products_data,
    )
    product_rows = conn.execute("SELECT id, unit_price, stock_quantity FROM products").fetchall()

    # Record initial stock IN transactions for audit history
    for prod in product_rows:
        conn.execute(
            """
            INSERT INTO inventory_transactions (product_id, transaction_type, quantity, reference_type, reference_id, remarks)
            VALUES (?, 'IN', ?, 'Opening Stock', 'INIT', 'Initial warehouse stock balance')
            """,
            (prod["id"], prod["stock_quantity"]),
        )

    # 4. Purchase Orders, Order Items, Shipments & Delivery Records across recent 8 months
    base_today = date(2026, 12, 5)
    modes = ["Road", "Rail", "Air", "Sea"]
    weathers = ["Clear", "Rain", "Fog", "Storm"]

    for i in range(1, 37):
        po_num = f"PO-2026-{i:04d}"
        sup = rng.choice(supplier_rows)
        days_ago = rng.randint(2, 220)
        order_dt = base_today - timedelta(days=days_ago)
        planned_lead = rng.randint(4, 12)
        expected_dt = order_dt + timedelta(days=planned_lead)

        # Pick 1 to 2 distinct products per PO
        chosen_products = rng.sample(product_rows, k=rng.randint(1, 2))
        total_amt = 0.0

        # Decide status cleanly based on age of order
        if i <= 26:
            po_status = "Delivered"
        elif i <= 32:
            po_status = "Dispatched"
        elif i <= 34:
            po_status = "Approved"
        else:
            po_status = "Pending"

        cursor = conn.execute(
            """
            INSERT INTO purchase_orders (po_number, supplier_id, order_date, expected_delivery_date, total_amount, status, notes, created_by)
            VALUES (?, ?, ?, ?, 0.0, ?, ?, ?)
            """,
            (po_num, sup["id"], order_dt.isoformat(), expected_dt.isoformat(), po_status, "Routine replenishment order", admin_id),
        )
        po_id = cursor.lastrowid

        for prod in chosen_products:
            qty = rng.randint(10, 60)
            price = prod["unit_price"]
            line_total = round(qty * price, 2)
            total_amt += line_total
            conn.execute(
                """
                INSERT INTO purchase_order_items (purchase_order_id, product_id, quantity, unit_price, line_total)
                VALUES (?, ?, ?, ?, ?)
                """,
                (po_id, prod["id"], qty, price, line_total),
            )

        conn.execute("UPDATE purchase_orders SET total_amount = ? WHERE id = ?", (round(total_amt, 2), po_id))

        # Create shipments for Dispatched and Delivered orders
        if po_status in ("Dispatched", "Delivered"):
            ship_code = f"SHP-2026-{i:04d}"
            dispatch_dt = order_dt + timedelta(days=rng.randint(1, 2))
            distance = round(rng.uniform(80.0, 1450.0), 1)
            mode = rng.choice(modes)
            weather = rng.choices(weathers, weights=[0.55, 0.25, 0.12, 0.08])[0]

            if po_status == "Dispatched":
                conn.execute(
                    """
                    INSERT INTO shipments (shipment_code, purchase_order_id, dispatch_date, expected_delivery_date, shipping_distance_km, transportation_mode, weather_condition, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'In Transit')
                    """,
                    (ship_code, po_id, dispatch_dt.isoformat(), expected_dt.isoformat(), distance, mode, weather),
                )
                ship_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                conn.execute(
                    """
                    INSERT INTO delivery_records (shipment_id, actual_delivery_date, delivery_status, delay_days, remarks)
                    VALUES (?, NULL, 'Pending', 0, 'Shipment currently in transit')
                    """,
                    (ship_id,),
                )
            else:
                # Realistic delay chance influenced by reliability, weather, and distance
                risk = (1.0 - sup["reliability_score"]) * 0.8 + (0.25 if weather in ("Rain", "Storm") else 0.05)
                is_delayed = rng.random() < risk
                delay_days = rng.randint(1, 6) if is_delayed else rng.choice([0, 0, -1])
                actual_dt = expected_dt + timedelta(days=delay_days)
                calc_delay = max(0, (actual_dt - expected_dt).days)
                deliv_status = "Delayed" if calc_delay > 0 else "On Time"
                ship_status = "Delayed" if calc_delay > 0 else "Delivered"

                conn.execute(
                    """
                    INSERT INTO shipments (shipment_code, purchase_order_id, dispatch_date, expected_delivery_date, shipping_distance_km, transportation_mode, weather_condition, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (ship_code, po_id, dispatch_dt.isoformat(), expected_dt.isoformat(), distance, mode, weather, ship_status),
                )
                ship_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                conn.execute(
                    """
                    INSERT INTO delivery_records (shipment_id, actual_delivery_date, delivery_status, delay_days, remarks)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        ship_id,
                        actual_dt.isoformat(),
                        deliv_status,
                        calc_delay,
                        "Weather/transit delay" if calc_delay > 0 else "Delivered within schedule",
                    ),
                )


if __name__ == "__main__":
    init_database(seed=True, force_reset=True)
    print(f"Database initialized successfully at: {Config.DATABASE_PATH}")
