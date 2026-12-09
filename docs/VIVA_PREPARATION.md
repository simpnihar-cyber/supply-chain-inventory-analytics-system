# Viva Preparation Notes, 5-Minute Demo Script & Code Walkthrough

---

## Part 1: 35+ Viva Questions & Simple Answers

### Project Objectives & Domain
1. **What is the objective of your project?**
   To build an end-to-end Supply Chain & Inventory Analytics System that manages suppliers, purchase orders, warehouse stock, and shipment deliveries in a Flask web app, cleans data with an ETL pipeline, visualizes KPIs in Power BI, and predicts delivery delays using Machine Learning.
2. **Why is supply chain analytics important for businesses?**
   It helps organizations prevent stockouts, monitor supplier reliability, reduce shipping delays, and control procurement costs using historical data.
3. **What is the difference between supply chain management and inventory management?**
   Supply chain management covers the full flow from suppliers to delivery, whereas inventory management focuses specifically on tracking warehouse stock levels, incoming goods, and outgoing stock.
4. **How does your project prevent negative inventory?**
   Both the SQLite schema (`CHECK (stock_quantity >= 0)`) and the Flask `/inventory/transactions/add` route verify that `OUT` quantity never exceeds `stock_quantity` before updating the database.
5. **How are low-stock alerts generated?**
   Whenever a product's `stock_quantity <= min_stock_level`, SQLite queries flag it on the Admin Dashboard and Inventory page.

### Python & Flask
6. **Why did you choose Python Flask for the backend?**
   Flask is lightweight, easy to understand for beginners, integrates natively with Pandas and Scikit-learn, and gives full control over routes and SQL queries.
7. **What is Jinja2 in Flask?**
   Jinja2 is Flask's built-in HTML templating engine that lets us reuse `base.html` and dynamically render Python variables, loops, and conditions inside HTML pages.
8. **What is the role of `app.py` vs `config.py`?**
   `config.py` stores file paths and configuration constants in one place, while `app.py` defines the Flask web routes, database queries, and form handling logic.
9. **How is user authentication handled?**
   Passwords are stored securely using `generate_password_hash` and verified via `check_password_hash` from Werkzeug, with Flask `session` cookies and a `@login_required` decorator.
10. **How do you export reports to CSV in Flask?**
    The `/reports/export/<report_type>` route queries SQLite, writes rows into an in-memory `io.StringIO` buffer using Python's `csv.writer`, and returns a Flask `Response` with `mimetype="text/csv"` and `Content-Disposition: attachment`.

### SQL & Databases
11. **Why did you use SQLite?**
    SQLite is serverless, stores the entire database in a single file (`supply_chain.db`), requires zero installation, and supports standard SQL and foreign keys.
12. **How many tables are in your database? Name them.**
    Eight tables: `users`, `suppliers`, `products`, `purchase_orders`, `purchase_order_items`, `inventory_transactions`, `shipments`, and `delivery_records`.
13. **What is a Primary Key and a Foreign Key?**
    A Primary Key uniquely identifies each row in a table (e.g., `suppliers.id`), while a Foreign Key links a row to a Primary Key in another table (e.g., `purchase_orders.supplier_id` -> `suppliers.id`).
14. **Why do you enable `PRAGMA foreign_keys = ON;` in SQLite?**
    SQLite disables foreign key enforcement by default on new connections; enabling it ensures referential integrity so invalid links or unsafe deletions are blocked.
15. **Why are `purchase_orders` and `purchase_order_items` separate tables?**
    To follow database normalization (1NF/3NF): one purchase order header can contain multiple product line items without repeating supplier and date columns.

### Dataset & ETL Pipeline
16. **Why did you generate a simulated dataset instead of scraping real company data?**
    Real company supply chain records are confidential; generating 3,500+ logically consistent simulated records (explicitly tagged `SIMULATED_DATA`) provides enough volume for ETL, Power BI, and ML training.
17. **What does ETL stand for?**
    Extract, Transform, Load — extracting raw data from sources, cleaning/transforming it into a reliable structure, and loading it into destination files/tables.
18. **What cleaning steps does your `etl_pipeline.py` perform?**
    It removes duplicate rows, imputes missing `weather_condition` (mode) and `warehouse_stock` (median), converts dates and numbers to proper types, recalculates `delivery_delay_days`, and creates star-schema CSVs.
19. **What is a Star Schema in Power BI?**
    A data modeling pattern with a central Fact table (`fact_orders_deliveries`) holding numeric events connected to surrounding Dimension tables (`dim_suppliers`, `dim_products`).

### Databricks
20. **What is Databricks and why is PySpark used there?**
    Databricks is a cloud data platform built on Apache Spark. PySpark allows distributed data cleaning and ML processing on large datasets that may outgrow single-machine memory.
21. **How is the Databricks notebook structured?**
    It uses PySpark DataFrames for cleaning and EDA, `StringIndexer`/`OneHotEncoder`/`VectorAssembler` for preprocessing, and Spark MLlib's `LogisticRegression` and `RandomForestClassifier`.
22. **Did you run the notebook on a live Databricks cluster?**
    Yes, it was executed in Databricks Free Edition using Serverless compute with a Unity Catalog Volume (`/Volumes/workspace/default/supply_chain_data/`). PySpark Logistic Regression achieved 73.89% accuracy (ROC-AUC 0.7992) and Random Forest achieved 68.05% accuracy (ROC-AUC 0.7662). Meanwhile, the local Flask app uses the separately trained Scikit-learn model (`ml/delivery_delay_model.joblib`).

### Machine Learning & Evaluation
23. **What problem does your ML model solve?**
    Binary classification: predicting whether a shipment will arrive **On Time (0)** or **Delayed (1)** before delivery occurs.
24. **What is data leakage, and how did you prevent it?**
    Data leakage happens when training features contain information only known after the outcome occurs. We excluded `actual_delivery_date` and `delivery_delay_days` from features so the model uses only order/dispatch-time inputs.
25. **Why did you use both Logistic Regression and Random Forest?**
    Logistic Regression provides a simple, interpretable linear baseline, while Random Forest captures non-linear interactions (such as Storm weather combined with long Road distance).
26. **How does Logistic Regression work?**
    It computes a weighted linear sum of input features and passes it through a sigmoid function to output a probability between 0 and 1.
27. **How does Random Forest Classifier work?**
    It builds an ensemble of decision trees on random data samples and feature subsets, then combines their votes to reduce overfitting and improve stability.
28. **Why do we scale numeric features and one-hot encode categorical features?**
    StandardScaler puts numeric features on a uniform scale for Logistic Regression, while OneHotEncoder converts text categories (`Road`, `Air`, `Storm`) into binary numeric columns.
29. **What is `train_test_split` with `stratify=y`?**
    It splits the dataset into 80% training and 20% testing while keeping the same On-Time vs Delayed percentage in both sets.
30. **Explain Accuracy, Precision, Recall, and F1-Score.**
    - **Accuracy:** Overall percentage of correct predictions.
    - **Precision:** Out of orders predicted Delayed, how many were truly Delayed.
    - **Recall:** Out of all truly Delayed orders, how many the model caught.
    - **F1-Score:** Harmonic mean of Precision and Recall, useful when balancing false alarms and missed delays.
31. **What is a Confusion Matrix?**
    A 2x2 table showing True Negatives (correctly predicted On Time), False Positives, False Negatives, and True Positives (correctly predicted Delayed).
32. **Why did you use `class_weight="balanced"`?**
    To prevent the classifier from ignoring the Delayed class and improve Recall and F1-score on delayed orders.
33. **How is the trained model integrated into Flask?**
    `ml/train_model.py` saves the complete Scikit-learn `Pipeline` with `joblib.dump()`, and `ml/predict.py` loads it once via `joblib.load()` to serve predictions in `/predict`.

### Power BI & Limitations
34. **What are DAX measures in Power BI?**
    DAX (Data Analysis Expressions) formulas compute dynamic aggregations like `On-Time Delivery % = DIVIDE([On Time Deliveries], [Total Deliveries], 0)` that update automatically when filters/slicers change.
35. **What are the main limitations of this project?**
    It uses a single-user/local SQLite database rather than a multi-server cloud DB, relies on simulated historical records for ML training, and requires Power BI Desktop on Windows to open/save the `.pbix` report manually.

---

## Part 2: 5-Minute Project Demonstration Script

- **0:00 – 0:45 (Introduction & Problem Statement):**
  "Good morning/afternoon respected examiners. My project is the **Supply Chain & Inventory Analytics System**. Businesses often suffer from stockouts, untracked purchase orders, and unexpected supplier delays. This system integrates operational tracking, automated ETL data cleaning, Power BI analytics, and Machine Learning delay prediction into one cohesive workflow."
- **0:45 – 1:45 (Login & Admin Dashboard):**
  Sign in (`admin` / `admin123`), point out the 8 KPI cards (Suppliers, Products, Purchase Orders, Available Stock, Pending/Completed/Delayed Deliveries, Low-Stock Alerts), and show the Chart.js Monthly Purchase Trends and Delivery Performance charts.
- **1:45 – 2:45 (Core Modules Walkthrough):**
  - Open **Suppliers**: demonstrate search and supplier performance metrics (On-Time vs Delayed counts).
  - Open **Purchase Orders**: select a product to show automatic total cost calculation, and mention order status tracking.
  - Open **Warehouse & Stock**: point out Low-Stock badges and test trying an `OUT` transaction larger than available stock to demonstrate negative-inventory prevention.
  - Open **Dispatch & Delivery**: show shipment IDs, transport modes, weather, and automatic delay calculation when marking an order delivered.
- **2:45 – 3:45 (Reports & Machine Learning Prediction):**
  - Open **Reports & Exports**: show tables and click one CSV export button.
  - Open **Delay Prediction (ML)**: select a low-reliability supplier with `Storm` weather and `Road` transport for a high distance; submit and show the Predicted Status (`Delayed`), Delay Probability %, and Suggested Action, plus the Logistic Regression vs Random Forest comparison table.
- **3:45 – 5:00 (Data Pipeline, Databricks & Power BI):**
  Briefly show VS Code project folders: `database/schema.sql`, `pipeline/etl_pipeline.py`, `databricks/supply_chain_databricks_etl_ml.ipynb`, and `powerbi/POWERBI_BUILD_GUIDE.md` + `data/processed/` CSVs. Summarize key takeaways and conclude.

---

## Part 3: Important Code Modules Explained

1. **`database/schema.sql` & `database/init_db.py`**: Defines the 8 normalized tables with `CHECK` and `FOREIGN KEY` constraints and automatically seeds initial records if the database is empty.
2. **`data/generate_dataset.py`**: Generates 3,500+ simulated records with realistic causal patterns (supplier reliability, weather, mode, distance, lead days) plus intentional duplicates/missing values for ETL demonstration.
3. **`pipeline/etl_pipeline.py`**: Extracts both SQLite operational records and the raw CSV, cleans duplicates and missing values, computes delay metrics, and exports Power BI dimension/fact CSVs.
4. **`ml/train_model.py` & `ml/predict.py`**: Builds a leak-free Scikit-learn `ColumnTransformer` + classifier pipeline, compares Logistic Regression and Random Forest on an 80/20 stratified split, saves evaluation plots and `.joblib`, and exposes `predict_delivery_delay()` to Flask.
5. **`app.py`**: Connects Jinja2 Bootstrap templates to SQLite transactions, enforces negative-inventory and date validation rules, streams CSV exports, and renders ML predictions.
