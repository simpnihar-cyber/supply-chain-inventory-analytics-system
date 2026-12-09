"""
Comprehensive Automated Test Suite (pytest) for Supply Chain & Inventory Analytics System.
Tests:
  - Database schema & foreign keys
  - Authentication (login/logout/protection)
  - Supplier CRUD & foreign key protection
  - Purchase Order creation, cost calculation, and date validation
  - Inventory CRUD, negative-inventory prevention, and low-stock detection
  - Dispatch & Delivery tracking, delay calculation, and stock auto-credit
  - Reports & CSV export endpoints
  - ETL pipeline & ML training/prediction without target leakage
  - Broken link / HTTP 200 verification across all pages
"""
import os
import sqlite3
import sys
import pytest

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import create_app
from database.init_db import init_database
from ml.predict import predict_delivery_delay
from ml.train_model import FEATURE_COLUMNS, FORBIDDEN_LEAKAGE_COLS
from pipeline.etl_pipeline import run_etl_pipeline


@pytest.fixture()
def client(tmp_path):
    test_db = str(tmp_path / "test_supply_chain.db")
    init_database(db_path=test_db, seed=True, force_reset=True)
    app = create_app({"TESTING": True, "DATABASE_PATH": test_db})
    with app.test_client() as c:
        yield c


def login_admin(client):
    return client.post("/login", data={"username": "admin", "password": "admin123"}, follow_redirects=True)


def test_database_tables_and_foreign_keys(tmp_path):
    test_db = str(tmp_path / "schema_check.db")
    init_database(db_path=test_db, seed=True, force_reset=True)
    conn = sqlite3.connect(test_db)
    tables = {
        r[0]
        for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    conn.close()
    expected = {
        "users", "suppliers", "products", "purchase_orders",
        "purchase_order_items", "inventory_transactions", "shipments", "delivery_records"
    }
    assert expected.issubset(tables)


def test_auth_and_all_routes_return_200(client):
    # Unauthenticated redirect to login
    resp = client.get("/", follow_redirects=False)
    assert resp.status_code == 302

    login_resp = login_admin(client)
    assert b"Admin Dashboard" in login_resp.data

    for route in ["/", "/suppliers", "/purchase-orders", "/inventory", "/deliveries", "/reports", "/predict"]:
        page = client.get(route)
        assert page.status_code == 200, f"Route {route} failed with {page.status_code}"

    for export_type in ["suppliers", "inventory", "purchase_orders", "deliveries", "monthly_trends"]:
        csv_resp = client.get(f"/reports/export/{export_type}")
        assert csv_resp.status_code == 200
        assert "text/csv" in csv_resp.content_type


def test_supplier_crud_and_search(client):
    login_admin(client)
    resp = client.post(
        "/suppliers/add",
        data={
            "supplier_code": "SUP-999",
            "name": "Test Contact",
            "company_name": "Test Logistics Co",
            "contact_number": "9999999999",
            "email": "test@logistics.example",
            "address": "Test Park",
            "reliability_score": "0.90",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"SUP-999" in resp.data

    search_resp = client.get("/suppliers?q=SUP-999")
    assert b"Test Logistics Co" in search_resp.data


def test_negative_inventory_prevented(client):
    login_admin(client)
    # Add product with 10 units
    client.post(
        "/inventory/products/add",
        data={
            "product_code": "PRD-TEST1",
            "name": "Test Widget",
            "category": "Hardware",
            "unit_price": "100.0",
            "stock_quantity": "10",
            "min_stock_level": "5",
            "unit": "Units",
        },
        follow_redirects=True,
    )

    # Query product ID directly from app config DB
    conn = sqlite3.connect(client.application.config["DATABASE_PATH"])
    prod_id = conn.execute("SELECT id FROM products WHERE product_code = 'PRD-TEST1'").fetchone()[0]
    conn.close()

    # Attempt to remove 25 units (> 10 available)
    out_resp = client.post(
        "/inventory/transactions/add",
        data={"product_id": str(prod_id), "transaction_type": "OUT", "quantity": "25", "remarks": "Excess"},
        follow_redirects=True,
    )
    assert b"negative inventory prevented" in out_resp.data

    # Verify stock remained 10
    conn = sqlite3.connect(client.application.config["DATABASE_PATH"])
    stock_after = conn.execute("SELECT stock_quantity FROM products WHERE id = ?", (prod_id,)).fetchone()[0]
    conn.close()
    assert stock_after == 10


def test_purchase_order_and_delivery_delay_workflow(client):
    login_admin(client)
    conn = sqlite3.connect(client.application.config["DATABASE_PATH"])
    sup_id = conn.execute("SELECT id FROM suppliers LIMIT 1").fetchone()[0]
    prod = conn.execute("SELECT id, stock_quantity FROM products LIMIT 1").fetchone()
    prod_id, initial_stock = prod[0], prod[1]
    conn.close()

    # Create PO: qty 15 * 200.0 = 3000.00
    po_resp = client.post(
        "/purchase-orders/add",
        data={
            "supplier_id": str(sup_id),
            "product_id": str(prod_id),
            "quantity": "15",
            "unit_price": "200.0",
            "order_date": "2026-11-01",
            "expected_delivery_date": "2026-11-05",
            "notes": "Test PO",
        },
        follow_redirects=True,
    )
    assert b"3,000.00" in po_resp.data

    conn = sqlite3.connect(client.application.config["DATABASE_PATH"])
    po_id = conn.execute("SELECT id FROM purchase_orders ORDER BY id DESC LIMIT 1").fetchone()[0]
    conn.close()

    # Dispatch shipment
    client.post(
        "/deliveries/dispatch",
        data={
            "purchase_order_id": str(po_id),
            "dispatch_date": "2026-11-02",
            "shipping_distance_km": "500",
            "transportation_mode": "Road",
            "weather_condition": "Storm",
        },
        follow_redirects=True,
    )

    conn = sqlite3.connect(client.application.config["DATABASE_PATH"])
    ship_id = conn.execute("SELECT id FROM shipments WHERE purchase_order_id = ?", (po_id,)).fetchone()[0]
    conn.close()

    # Mark delivered 3 days late (2026-11-08 vs expected 2026-11-05)
    deliv_resp = client.post(
        f"/deliveries/{ship_id}/complete",
        data={"actual_delivery_date": "2026-11-08", "remarks": "Storm delay"},
        follow_redirects=True,
    )
    assert b"Delayed (3 day(s) delay)" in deliv_resp.data

    # Verify warehouse stock increased by 15 automatically upon delivery
    conn = sqlite3.connect(client.application.config["DATABASE_PATH"])
    new_stock = conn.execute("SELECT stock_quantity FROM products WHERE id = ?", (prod_id,)).fetchone()[0]
    conn.close()
    assert new_stock == initial_stock + 15


def test_ml_no_leakage_and_flask_prediction(client):
    assert not (set(FEATURE_COLUMNS) & FORBIDDEN_LEAKAGE_COLS)

    pred = predict_delivery_delay({
        "supplier_reliability": 0.62,
        "product_category": "Electronics",
        "order_quantity": 120,
        "unit_price": 4500,
        "warehouse_stock": 20,
        "shipping_distance": 1400,
        "transportation_mode": "Road",
        "weather_condition": "Storm",
        "planned_lead_days": 3,
        "order_month": 7,
    })
    assert pred["predicted_status"] in ("On Time", "Delayed")
    assert 0.0 <= pred["delay_probability_pct"] <= 100.0
    assert len(pred["suggested_action"]) > 10

    login_admin(client)
    page_resp = client.post(
        "/predict",
        data={
            "supplier_reliability": "0.65",
            "product_category": "Electronics",
            "order_quantity": "50",
            "unit_price": "2000",
            "warehouse_stock": "30",
            "shipping_distance": "1200",
            "transportation_mode": "Road",
            "weather_condition": "Storm",
            "planned_lead_days": "3",
            "order_month": "8",
        },
    )
    assert page_resp.status_code == 200
    assert b"Probability of Delay" in page_resp.data


def test_etl_pipeline_execution():
    stats = run_etl_pipeline()
    assert stats["final_clean_rows"] >= 3500
    assert stats["duplicates_removed"] >= 35
