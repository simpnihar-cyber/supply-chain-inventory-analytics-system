# Supply Chain & Inventory Analytics System

A complete **BCA (AI & ML) Second-Year Academic Project** combining a **Python Flask + SQLite** operational web application, **Python ETL Pipeline**, **Databricks PySpark Notebook**, **Scikit-learn Delivery Delay Prediction Model**, and **Microsoft Power BI** analytical datasets and build instructions.

**GitHub Repository:** `https://github.com/simpnihar-cyber/supply-chain-inventory-analytics-system`

---

## Key Features

1. **Admin Dashboard**: Live KPIs (suppliers, products, purchase orders, available warehouse stock, pending/completed/delayed deliveries, low-stock alerts) and interactive Chart.js visualizations.
2. **Supplier Management**: Register, search, edit, delete suppliers, and track supplier delivery reliability and average delay.
3. **Purchase Order Management**: Create POs with automatic total cost calculation, track statuses (`Pending`, `Approved`, `Dispatched`, `Delivered`, `Cancelled`), and automatically credit warehouse stock upon delivery.
4. **Warehouse & Inventory Management**: Add/edit/remove products, manage categories, record `IN`/`OUT` stock movements, monitor low-stock alerts, and **block negative inventory**.
5. **Dispatch & Delivery Tracking**: Auto-generate shipment IDs (`SHP-YYYY-XXXX`), track dispatch/expected/actual dates, calculate `delay_days`, and classify `On Time` vs `Delayed`.
6. **Reports & Analytics**: Supplier performance, inventory valuation, PO summary, delivery delay breakdown, monthly trends, and **CSV exports**.
7. **Machine Learning Delivery Delay Prediction**: Compares **Logistic Regression** and **Random Forest Classifier** (trained without target leakage) and serves real-time delay status, probability, and recommended actions inside the web app.

---

## One-Click Windows Setup (Recommended for Beginners)

See [FRIEND_SETUP_GUIDE.md](FRIEND_SETUP_GUIDE.md) for full beginner instructions.

1. Install **Python 3.10+** (check **"Add Python to PATH"**).
2. Double-click **`SETUP.bat`** once (creates `.venv`, installs dependencies, initializes SQLite DB, generates simulated data, runs ETL, and trains the ML model).
3. Double-click **`START_PROJECT.bat`** anytime to launch the Flask server and open `http://127.0.0.1:5000` in your browser.
4. Double-click **`RETRAIN_MODEL.bat`** whenever you want to regenerate simulated data and retrain the ML models.

---

## Manual Setup & Execution (PowerShell / VS Code)

### 1. Create Virtual Environment & Install Dependencies
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment (Optional)
Copy `.env.example` to `.env` and customize `SECRET_KEY`, `ADMIN_PASSWORD`, and `MANAGER_PASSWORD` before initializing the database. (Do not commit `.env` to GitHub.)

### 3. Initialize Database, Generate Data, Run ETL & Train ML
```powershell
python database/init_db.py
python data/generate_dataset.py
python pipeline/etl_pipeline.py
python ml/train_model.py
```

### 4. Run Flask Web Application
```powershell
python app.py
```
Open **http://127.0.0.1:5000** in your browser.

### 5. Run Automated Tests
```powershell
pytest -v
```

---

## Folder Structure

```text
supply-chain-analytics-system/
├── app.py                              # Flask web application
├── config.py                           # Configuration paths & runtime secret key
├── SETUP.bat                           # One-click Windows environment & model setup
├── START_PROJECT.bat                   # One-click Windows app launcher
├── RETRAIN_MODEL.bat                   # One-click dataset + ETL + ML retrain script
├── FRIEND_SETUP_GUIDE.md               # Beginner-friendly Windows setup guide
├── .env.example                        # Sample environment variables (no secrets)
├── requirements.txt                    # Python dependencies
├── .gitignore
├── README.md
├── database/
│   ├── schema.sql                      # 8-table SQLite relational schema
│   ├── er_diagram.md                   # ER diagram & relationships
│   └── init_db.py                      # Automatic DB creation & seed script
├── data/
│   ├── generate_dataset.py             # Simulated dataset generator (3,500+ records)
│   ├── raw/                            # Raw simulated CSV
│   └── processed/                      # Clean ETL & Power BI star-schema CSVs
├── pipeline/
│   └── etl_pipeline.py                 # Local Python ETL pipeline
├── databricks/
│   ├── supply_chain_databricks_etl_ml.py
│   ├── supply_chain_databricks_etl_ml.ipynb
│   └── DATABRICKS_GUIDE.md
├── ml/
│   ├── train_model.py                  # Trains & evaluates LR vs RF
│   ├── predict.py                      # Inference helper for Flask
│   ├── delivery_delay_model.joblib     # Saved trained model bundle
│   ├── model_metrics.json              # Genuine test-set metrics
│   └── charts/                         # Evaluation plots
├── powerbi/
│   ├── POWERBI_BUILD_GUIDE.md
│   └── dax_measures.txt
├── templates/                          # Bootstrap 5 Jinja2 HTML templates
├── static/                             # CSS & JavaScript
├── docs/
│   ├── generate_diagrams.py
│   ├── generate_report.py
│   ├── Supply_Chain_Project_Report.docx
│   ├── Supply_Chain_Project_Report.pdf
│   ├── screenshots/                    # Genuine captured web UI screenshots
│   ├── diagrams/                       # System architecture, DFD & ER diagrams
│   ├── VIVA_PREPARATION.md
│   └── GITHUB_UPLOAD_GUIDE.md
└── tests/
    └── test_app.py                     # Automated pytest suite
```

---

## Troubleshooting Guide

| Issue | Likely Cause | Fix |
|---|---|---|
| `python is not recognized` | Python not added to Windows PATH | Reinstall Python with **"Add Python to PATH"** checked |
| `ModuleNotFoundError: No module named 'flask'` | Dependencies not installed in active Python/venv | Run `SETUP.bat` or `pip install -r requirements.txt` |
| `Trained model not found` | ML training script hasn't run yet | Run `RETRAIN_MODEL.bat` or `python ml/train_model.py` |
| `Cannot delete supplier/product` flash error | Foreign key constraint protects referenced purchase orders | Expected safety behavior; mark supplier `Inactive` instead |
| `Blocked: Cannot remove X units` flash error | Outgoing stock exceeds available warehouse stock | Expected negative-inventory protection; enter quantity `<=` stock |
| Port 5000 already in use | Another process is running on port 5000 | Close the previous terminal running `app.py` |
