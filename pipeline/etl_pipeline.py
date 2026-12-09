"""
Local Python ETL (Extract, Transform, Load) Pipeline.

Extract:
  - Reads records from SQLite operational database (supply_chain.db)
  - Reads raw simulated historical CSV (data/raw/simulated_supply_chain_raw.csv)

Transform:
  - Removes duplicate records
  - Handles missing values (imputation using mode/median)
  - Enforces clean data types and date parsing
  - Calculates delivery delay days, on-time flags, order values, and supplier/inventory metrics
  - Engineers leak-free ML features (planned_lead_days, order_month, stock_coverage_ratio)

Load:
  - Saves master cleaned CSV and Power BI star-schema tables (dim_suppliers, dim_products,
    fact_orders_deliveries, monthly_trends) in data/processed/
"""
import os
import sqlite3
import sys
import numpy as np
import pandas as pd

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from config import Config


def extract_from_sqlite(db_path):
    """Extract live operational purchase order, product, supplier, and delivery records from SQLite."""
    if not os.path.exists(db_path):
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    conn = sqlite3.connect(db_path)
    try:
        suppliers_df = pd.read_sql_query("SELECT * FROM suppliers", conn)
        products_df = pd.read_sql_query("SELECT * FROM products", conn)
        ops_query = """
            SELECT
                'DB-' || po.po_number || '-' || poi.id AS record_id,
                s.supplier_code AS supplier_id,
                s.company_name AS supplier_name,
                p.product_code AS product_id,
                p.category AS product_category,
                poi.quantity AS order_quantity,
                poi.unit_price AS unit_price,
                p.stock_quantity AS warehouse_stock,
                po.order_date AS order_date,
                sh.dispatch_date AS dispatch_date,
                po.expected_delivery_date AS expected_delivery_date,
                dr.actual_delivery_date AS actual_delivery_date,
                sh.shipping_distance_km AS shipping_distance,
                sh.transportation_mode AS transportation_mode,
                sh.weather_condition AS weather_condition,
                s.reliability_score AS supplier_reliability,
                dr.delivery_status AS delivery_status,
                dr.delay_days AS delivery_delay_days,
                'OPERATIONAL_DB' AS data_source
            FROM purchase_orders po
            JOIN suppliers s ON po.supplier_id = s.id
            JOIN purchase_order_items poi ON po.id = poi.purchase_order_id
            JOIN products p ON poi.product_id = p.id
            JOIN shipments sh ON po.id = sh.purchase_order_id
            JOIN delivery_records dr ON sh.id = dr.shipment_id
            WHERE dr.delivery_status IN ('On Time', 'Delayed')
              AND dr.actual_delivery_date IS NOT NULL
        """
        ops_df = pd.read_sql_query(ops_query, conn)
        inv_tx_df = pd.read_sql_query("SELECT * FROM inventory_transactions", conn)
    finally:
        conn.close()

    return ops_df, suppliers_df, products_df, inv_tx_df


def extract_from_raw_csv(csv_path):
    """Extract raw simulated supply chain CSV."""
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Raw dataset not found at {csv_path}. Run data/generate_dataset.py first.")
    return pd.read_csv(csv_path)


def transform_supply_chain_data(raw_df, ops_df):
    """Clean, standardize, deduplicate, impute missing values, and engineer analytical/ML features."""
    combined = pd.concat([raw_df, ops_df], ignore_index=True) if not ops_df.empty else raw_df.copy()
    initial_rows = len(combined)

    # 1. Remove exact duplicate records (by record_id and full row)
    combined = combined.drop_duplicates(subset=["record_id"]).drop_duplicates().copy()
    dedup_rows = len(combined)

    # 2. Handle missing values safely
    weather_mode = combined["weather_condition"].mode().iloc[0] if not combined["weather_condition"].dropna().empty else "Clear"
    combined["weather_condition"] = combined["weather_condition"].fillna(weather_mode).astype(str).str.strip()

    stock_median = float(combined["warehouse_stock"].median()) if not combined["warehouse_stock"].dropna().empty else 100.0
    combined["warehouse_stock"] = pd.to_numeric(combined["warehouse_stock"], errors="coerce").fillna(stock_median)
    combined["warehouse_stock"] = combined["warehouse_stock"].clip(lower=0).astype(int)

    # 3. Enforce numeric & date types
    for col in ["order_quantity", "delivery_delay_days"]:
        combined[col] = pd.to_numeric(combined[col], errors="coerce").fillna(0).astype(int)

    for col in ["unit_price", "shipping_distance", "supplier_reliability"]:
        combined[col] = pd.to_numeric(combined[col], errors="coerce")
        combined[col] = combined[col].fillna(combined[col].median())

    for dt_col in ["order_date", "dispatch_date", "expected_delivery_date", "actual_delivery_date"]:
        combined[dt_col] = pd.to_datetime(combined[dt_col], errors="coerce")

    combined = combined.dropna(subset=["order_date", "dispatch_date", "expected_delivery_date", "actual_delivery_date"]).copy()

    # 4. Recalculate derived supply chain metrics deterministically
    combined["delivery_delay_days"] = (combined["actual_delivery_date"] - combined["expected_delivery_date"]).dt.days.clip(lower=0)
    combined["is_delayed"] = (combined["delivery_delay_days"] > 0).astype(int)
    combined["delivery_status"] = np.where(combined["is_delayed"] == 1, "Delayed", "On Time")
    combined["order_value"] = (combined["order_quantity"] * combined["unit_price"]).round(2)

    # Leak-free features available at order/dispatch time
    combined["planned_lead_days"] = (combined["expected_delivery_date"] - combined["order_date"]).dt.days.clip(lower=1)
    combined["dispatch_lag_days"] = (combined["dispatch_date"] - combined["order_date"]).dt.days.clip(lower=0)
    combined["order_month"] = combined["order_date"].dt.month
    combined["order_year_month"] = combined["order_date"].dt.strftime("%Y-%m")
    combined["stock_to_order_ratio"] = (combined["warehouse_stock"] / combined["order_quantity"].replace(0, 1)).round(3)

    # Format dates back to ISO string for clean CSV exports
    for dt_col in ["order_date", "dispatch_date", "expected_delivery_date", "actual_delivery_date"]:
        combined[dt_col] = combined[dt_col].dt.strftime("%Y-%m-%d")

    stats = {
        "initial_rows": initial_rows,
        "after_dedup_rows": dedup_rows,
        "final_clean_rows": len(combined),
        "duplicates_removed": initial_rows - dedup_rows,
    }
    return combined, stats


def build_powerbi_tables(clean_df, suppliers_db_df, products_db_df, inv_tx_df):
    """Create Power BI star-schema tables with unique dimension keys (1-to-Many safe)."""
    # 1. Supplier Dimension (unique supplier_id for Power BI 1:* relationship)
    sup_perf = (
        clean_df.groupby("supplier_id", as_index=False)
        .agg(
            supplier_name=("supplier_name", "first"),
            total_orders=("record_id", "count"),
            total_purchase_value=("order_value", "sum"),
            avg_reliability=("supplier_reliability", "mean"),
            delayed_orders=("is_delayed", "sum"),
            avg_delay_days=("delivery_delay_days", "mean"),
        )
    )
    if not suppliers_db_df.empty:
        db_names = suppliers_db_df.set_index("supplier_code")["company_name"].to_dict()
        sup_perf["supplier_name"] = sup_perf["supplier_id"].map(db_names).fillna(sup_perf["supplier_name"])

    sup_perf["on_time_orders"] = sup_perf["total_orders"] - sup_perf["delayed_orders"]
    sup_perf["on_time_rate_pct"] = ((sup_perf["on_time_orders"] / sup_perf["total_orders"]) * 100).round(2)
    sup_perf["avg_reliability"] = sup_perf["avg_reliability"].round(3)
    sup_perf["avg_delay_days"] = sup_perf["avg_delay_days"].round(2)
    sup_perf["total_purchase_value"] = sup_perf["total_purchase_value"].round(2)

    # 2. Product Dimension (include all DB products + any simulated product IDs so zero blanks in Power BI)
    sim_products = (
        clean_df.groupby("product_id", as_index=False)
        .agg(
            product_category=("product_category", "first"),
            unit_price=("unit_price", "mean"),
            stock_quantity=("warehouse_stock", "last"),
        )
    )
    sim_products["unit_price"] = sim_products["unit_price"].round(2)
    sim_products["product_name"] = sim_products["product_id"] + " (" + sim_products["product_category"] + ")"
    sim_products["min_stock_level"] = 25
    sim_products["unit"] = "Units"
    sim_products["total_stock_in"] = sim_products["stock_quantity"]
    sim_products["total_stock_out"] = 0

    if not products_db_df.empty:
        db_prods = products_db_df[
            ["product_code", "name", "category", "unit_price", "stock_quantity", "min_stock_level", "unit"]
        ].rename(columns={"product_code": "product_id", "name": "product_name", "category": "product_category"})
        if not inv_tx_df.empty:
            tx_summary = inv_tx_df.merge(
                products_db_df[["id", "product_code"]], left_on="product_id", right_on="id", how="left"
            )
            in_qty = tx_summary[tx_summary["transaction_type"] == "IN"].groupby("product_code")["quantity"].sum()
            out_qty = tx_summary[tx_summary["transaction_type"] == "OUT"].groupby("product_code")["quantity"].sum()
            db_prods["total_stock_in"] = db_prods["product_id"].map(in_qty).fillna(0).astype(int)
            db_prods["total_stock_out"] = db_prods["product_id"].map(out_qty).fillna(0).astype(int)
        else:
            db_prods["total_stock_in"] = db_prods["stock_quantity"]
            db_prods["total_stock_out"] = 0

        extra_prods = sim_products[~sim_products["product_id"].isin(db_prods["product_id"])]
        dim_products = pd.concat([db_prods, extra_prods[db_prods.columns]], ignore_index=True)
    else:
        dim_products = sim_products[
            ["product_id", "product_name", "product_category", "unit_price", "stock_quantity", "min_stock_level", "unit", "total_stock_in", "total_stock_out"]
        ].copy()

    dim_products = dim_products.drop_duplicates(subset=["product_id"]).sort_values("product_id").reset_index(drop=True)
    dim_products["is_low_stock"] = (dim_products["stock_quantity"] <= dim_products["min_stock_level"]).astype(int)

    # 3. Fact Orders & Deliveries
    fact_cols = [
        "record_id", "supplier_id", "product_id", "product_category",
        "order_quantity", "unit_price", "order_value", "warehouse_stock",
        "order_date", "dispatch_date", "expected_delivery_date", "actual_delivery_date",
        "order_year_month", "planned_lead_days", "shipping_distance",
        "transportation_mode", "weather_condition", "supplier_reliability",
        "delivery_status", "is_delayed", "delivery_delay_days", "data_source",
    ]
    fact_orders = clean_df[fact_cols].copy()

    # 4. Monthly Trends
    monthly = (
        clean_df.groupby("order_year_month", as_index=False)
        .agg(
            total_orders=("record_id", "count"),
            total_quantity=("order_quantity", "sum"),
            total_purchase_value=("order_value", "sum"),
            delayed_deliveries=("is_delayed", "sum"),
            avg_delay_days=("delivery_delay_days", "mean"),
        )
        .sort_values("order_year_month")
    )
    monthly["on_time_deliveries"] = monthly["total_orders"] - monthly["delayed_deliveries"]
    monthly["on_time_rate_pct"] = ((monthly["on_time_deliveries"] / monthly["total_orders"]) * 100).round(2)
    monthly["total_purchase_value"] = monthly["total_purchase_value"].round(2)
    monthly["avg_delay_days"] = monthly["avg_delay_days"].round(2)

    return sup_perf, dim_products, fact_orders, monthly


def run_etl_pipeline():
    """Execute full Extract -> Transform -> Load pipeline and return summary metrics."""
    os.makedirs(Config.PROCESSED_DIR, exist_ok=True)

    raw_df = extract_from_raw_csv(Config.RAW_DATASET_PATH)
    ops_df, suppliers_db_df, products_db_df, inv_tx_df = extract_from_sqlite(Config.DATABASE_PATH)

    clean_df, stats = transform_supply_chain_data(raw_df, ops_df)
    dim_suppliers, dim_products, fact_orders, monthly_trends = build_powerbi_tables(
        clean_df, suppliers_db_df, products_db_df, inv_tx_df
    )

    clean_df.to_csv(Config.CLEANED_DATASET_PATH, index=False)
    dim_suppliers.to_csv(os.path.join(Config.PROCESSED_DIR, "dim_suppliers.csv"), index=False)
    dim_products.to_csv(os.path.join(Config.PROCESSED_DIR, "dim_products.csv"), index=False)
    fact_orders.to_csv(os.path.join(Config.PROCESSED_DIR, "fact_orders_deliveries.csv"), index=False)
    monthly_trends.to_csv(os.path.join(Config.PROCESSED_DIR, "monthly_trends.csv"), index=False)

    return stats


if __name__ == "__main__":
    summary = run_etl_pipeline()
    print("ETL Pipeline completed successfully:")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    print(f"Cleaned & Power BI CSVs saved to: {Config.PROCESSED_DIR}")
