# Power BI Desktop Build Guide

> **Important Transparency Note:** Microsoft Power BI `.pbix` files use a proprietary packaged binary/report format created by Power BI Desktop on Windows. Because `.pbix` files cannot be reliably authored from raw Python scripts without risking file corruption, a `.pbix` file is **not** pre-generated here. Instead, this project provides **all cleaned star-schema CSV datasets, exact data model relationships, tested DAX measures (`dax_measures.txt`), and step-by-step instructions** to assemble the 4-page dashboard in Power BI Desktop in under 15 minutes.

## 1. Load Cleaned CSV Files into Power BI Desktop
1. Open **Microsoft Power BI Desktop**.
2. Click **Get Data** -> **Text/CSV** and import the following files from `data/processed/`:
   - `fact_orders_deliveries.csv`
   - `dim_suppliers.csv`
   - `dim_products.csv`
   - `monthly_trends.csv`
   - `ml_predictions_output.csv`
3. Verify column data types in **Power Query Editor** (e.g., `order_date` as Date, `order_value` as Decimal Number, `delivery_delay_days` as Whole Number), then click **Close & Apply**.

## 2. Configure Data Model Relationships
Open **Model View** and verify/create these relationships:
1. `dim_suppliers[supplier_id]` **(1)** -> `fact_orders_deliveries[supplier_id]` **(*)** (Single cross-filter)
2. `dim_products[product_id]` **(1)** -> `fact_orders_deliveries[product_id]` **(*)** (Single cross-filter)
3. `fact_orders_deliveries[record_id]` **(1)** <-> `ml_predictions_output[record_id]` **(1)** (for test-set ML prediction inspection)

## 3. Add DAX Measures
Open `powerbi/dax_measures.txt` and create each measure under **Modeling -> New Measure** (format percentage measures as `%` with 1 decimal place).

## 4. Build the 4 Report Pages

### Page 1: Supply Chain Overview
- **KPI Cards (Top Row):**
  - `Total Suppliers`
  - `Total Purchase Orders`
  - `Total Purchase Value`
  - `Total Deliveries`
  - `On-Time Delivery %`
  - `Delayed Delivery %`
- **Visuals:**
  - **Clustered Column & Line Chart:** X-axis `order_year_month`, Column Y-axis `Total Purchase Value`, Line Y-axis `Total Purchase Orders`.
  - **Donut Chart:** Legend `delivery_status`, Values `Total Deliveries`.
  - **Slicers:** `product_category`, `transportation_mode`.

### Page 2: Inventory Analytics
- **KPI Cards:** `Total Available Stock`, `Low Stock Product Count`, `Total Stock In`, `Total Stock Out`, `Total Inventory Value`.
- **Visuals:**
  - **Bar Chart:** Axis `dim_products[product_category]`, Value `Total Available Stock`.
  - **Clustered Bar Chart:** Axis `dim_products[product_name]`, Values `Total Stock In` and `Total Stock Out`.
  - **Table (Low-Stock Watchlist):** Columns `product_id`, `product_name`, `stock_quantity`, `min_stock_level`, filtered where `is_low_stock = 1`.
  - **Line Chart (Inventory Demand Trend):** Axis `monthly_trends[order_year_month]`, Value `monthly_trends[total_quantity]`.

### Page 3: Supplier Performance
- **Visuals:**
  - **Table / Matrix:** `supplier_name`, `Total Purchase Orders`, `Total Purchase Value`, `Average Supplier Reliability`, `Average Delivery Delay (Days)`, `On-Time Delivery %`.
  - **Clustered Bar Chart:** Axis `dim_suppliers[supplier_name]`, Value `Total Purchase Orders` (sorted descending).
  - **Scatter Chart:** X-axis `Average Supplier Reliability`, Y-axis `Average Delivery Delay (Days)`, Size `Total Purchase Value`, Legend `supplier_name`.

### Page 4: Delivery & ML Analytics
- **Visuals:**
  - **Stacked Column Chart:** X-axis `order_year_month`, Legend `delivery_status`, Values `Total Deliveries` (Monthly delivery trends: On Time vs Delayed).
  - **Clustered Column Chart:** X-axis `transportation_mode`, Values `Delayed Deliveries` and `Average Delivery Delay (Days)`.
  - **Histogram / Column Chart:** X-axis `delivery_delay_days` (where > 0), Value `Delayed Deliveries` (Delay distribution).
  - **ML Prediction Section (from `ml_predictions_output`):**
    - KPI Cards: `ML Predicted Delayed Count`, `ML High Risk Orders`, `ML Average Delay Probability %`.
    - Table: `record_id`, `product_category`, `transportation_mode`, `weather_condition`, `actual_delivery_status`, `predicted_delivery_status`, `delay_probability_pct`, `risk_level`.
