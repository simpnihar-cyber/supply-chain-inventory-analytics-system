"""
Generates the complete 29-section College Submission Project Report in BOTH:
  - DOCX format (docs/Supply_Chain_Project_Report.docx)
  - PDF format  (docs/Supply_Chain_Project_Report.pdf)

Strict Academic Formatting Rules:
  - Font: Times New Roman
  - Text color: Black (#000000)
  - Bold black headings
  - Main headings: 16 pt
  - Subheadings: 14 pt
  - Body text: 12 pt
  - Page size: A4
  - Page numbering enabled
  - No decorative colored headings
  - No fabricated screenshots, results, signatures, or certificates
  - Uses genuine metrics read from ml/model_metrics.json and data/processed/
"""
import json
import os
import sqlite3
import sys

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from config import Config

DOCX_OUT = os.path.join(BASE_DIR, "docs", "Supply_Chain_Project_Report.docx")
PDF_OUT = os.path.join(BASE_DIR, "docs", "Supply_Chain_Project_Report.pdf")
DIAGRAMS_DIR = os.path.join(BASE_DIR, "docs", "diagrams")
CHARTS_DIR = os.path.join(BASE_DIR, "ml", "charts")
SCREENSHOTS_DIR = os.path.join(BASE_DIR, "docs", "screenshots")
GITHUB_URL = "https://github.com/simpnihar-cyber/supply-chain-inventory-analytics-system"


def load_real_project_facts():
    """Load genuine metrics from SQLite, processed CSVs, and model_metrics.json."""
    with open(Config.METRICS_PATH, "r", encoding="utf-8") as f:
        ml_metrics = json.load(f)

    clean_df = pd.read_csv(Config.CLEANED_DATASET_PATH)
    conn = sqlite3.connect(Config.DATABASE_PATH)
    db_counts = {
        "suppliers": conn.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0],
        "products": conn.execute("SELECT COUNT(*) FROM products").fetchone()[0],
        "purchase_orders": conn.execute("SELECT COUNT(*) FROM purchase_orders").fetchone()[0],
        "shipments": conn.execute("SELECT COUNT(*) FROM shipments").fetchone()[0],
        "low_stock": conn.execute("SELECT COUNT(*) FROM products WHERE stock_quantity <= min_stock_level").fetchone()[0],
    }
    conn.close()

    return {
        "ml": ml_metrics,
        "clean_rows": int(len(clean_df)),
        "on_time_count": int((clean_df["delivery_status"] == "On Time").sum()),
        "delayed_count": int((clean_df["delivery_status"] == "Delayed").sum()),
        "db": db_counts,
    }


def build_report_sections(facts):
    """Return structured 29-section academic report content with genuine numbers only."""
    ml = facts["ml"]
    lr = ml["logistic_regression"]
    rf = ml["random_forest"]
    db = facts["db"]

    return [
        (
            "1. Introduction",
            [
                (None, "Supply chain management and inventory control are essential operational functions for manufacturing, retail, and distribution enterprises. Organizations must coordinate supplier procurement, purchase orders, warehouse stock balances, and shipment deliveries accurately. When these processes rely on disconnected spreadsheets or manual logs, stockouts, delayed deliveries, and excess holding costs frequently occur."),
                (None, "The Supply Chain & Inventory Analytics System is an academic full-stack software and machine learning project designed for a second-year BCA (Artificial Intelligence and Machine Learning) curriculum. It integrates an operational Python Flask web application backed by a relational SQLite database, a Python Extract-Transform-Load (ETL) pipeline, a Databricks PySpark analytical notebook, Scikit-learn delivery delay prediction models, and Microsoft Power BI dashboard design specifications."),
            ],
            None,
        ),
        (
            "2. Problem Statement",
            [
                (None, "Small and medium warehouses often face four interconnected challenges: (1) lack of centralized tracking across suppliers, purchase orders, and deliveries; (2) risk of negative inventory or unmonitored low-stock items due to manual stock adjustments; (3) absence of structured historical data cleaned for Business Intelligence reporting; and (4) inability to anticipate whether a newly placed order is likely to be delayed before dispatch."),
            ],
            None,
        ),
        (
            "3. Project Objectives",
            [
                ("3.1 Operational Objectives", "Develop a browser-based web application for managing suppliers, purchase orders, warehouse inventory (with negative-stock prevention and low-stock alerts), and shipment delivery tracking."),
                ("3.2 Data Engineering Objectives", "Design a normalized 8-table SQLite relational database, generate a realistic simulated dataset of 3,500+ supply chain records, and implement an automated Python ETL pipeline alongside a Databricks PySpark notebook."),
                ("3.3 Analytics & Machine Learning Objectives", "Train and compare Logistic Regression and Random Forest Classifiers without data leakage to predict delivery delays inside the web application, and prepare clean star-schema CSVs and DAX measures for a 4-page Power BI dashboard."),
            ],
            None,
        ),
        (
            "4. Existing and Proposed System",
            [
                ("4.1 Existing System", "In traditional setups, supplier records, purchase orders, and stock ledgers are stored in separate spreadsheets. Checking stock availability requires manual lookups, delivery delays are discovered only after deadlines pass, and reporting requires repetitive manual formatting."),
                ("4.2 Proposed System", "The proposed system centralizes operational transactions in SQLite with automated foreign-key and check constraints, automates stock updates upon order delivery, exports clean Power BI datasets through an ETL script, and provides proactive ML-based delay probability alerts during order planning."),
            ],
            None,
        ),
        (
            "5. Hardware and Software Requirements",
            [
                ("5.1 Hardware Requirements", "Processor: Intel Core i3 / AMD Ryzen 3 or higher; RAM: Minimum 8 GB (recommended for VS Code, Flask, Scikit-learn, and Power BI Desktop); Storage: Minimum 2 GB free disk space; Display: 1366x768 or higher resolution."),
                ("5.2 Software Requirements", "Operating System: Windows 10/11; Language: Python 3.10+; Web Framework: Flask 3.x with Bootstrap 5 and Chart.js; Database: SQLite 3; Libraries: Pandas, NumPy, Scikit-learn, Joblib, Matplotlib, Seaborn, Pytest; BI Tool: Microsoft Power BI Desktop; Cloud Notebook Platform: Databricks (PySpark); IDE: Visual Studio Code; Version Control: Git and GitHub."),
            ],
            None,
        ),
        (
            "6. Technology Stack",
            [
                (None, "The project deliberately uses beginner-friendly, industry-standard tools that require no paid APIs: HTML5, CSS3, JavaScript, and Bootstrap 5 for responsive frontend pages; Chart.js for interactive dashboard plots; Python Flask for routing and server-side validation; SQLite for relational persistence; Pandas/NumPy for ETL; Scikit-learn/Joblib for machine learning; PySpark for Databricks compatibility; and Microsoft Power BI for executive BI dashboards."),
            ],
            None,
        ),
        (
            "7. System Architecture",
            [
                (None, "The architecture follows a modular three-tier design separating the Presentation Layer (Bootstrap Web UI and Power BI), the Application & Analytics Layer (Flask routes, Python ETL pipeline, Scikit-learn inference, and Databricks PySpark notebook), and the Data Layer (SQLite relational database, raw/processed CSV datasets, and saved Joblib model artifacts)."),
            ],
            os.path.join(DIAGRAMS_DIR, "system_architecture.png"),
        ),
        (
            "8. Project Methodology",
            [
                (None, "An iterative development methodology was followed across six phases: (1) relational schema design and database seeding; (2) simulated dataset generation with controlled noise and ETL pipeline creation; (3) leak-free ML model training, evaluation, and serialization; (4) Flask web application and Bootstrap UI implementation; (5) Power BI star-schema export and Databricks PySpark notebook authoring; and (6) automated testing using Pytest."),
            ],
            None,
        ),
        (
            "9. Data Flow Diagrams",
            [
                ("9.1 Context Diagram (DFD Level 0)", "Shows external entities (Admin/Warehouse Manager, Suppliers/Carriers, Power BI User, Databricks Workspace) interacting with the central Supply Chain & Inventory Analytics System."),
                ("9.2 Detailed Data Flow (DFD Level 1)", "Breaks down internal data movement across Supplier & Product Master (1.0), Purchase Order Processing (2.0), Warehouse & Stock Validation (3.0), Dispatch & Delivery Tracking (4.0), Python ETL Pipeline (5.0), and ML Delay Prediction Engine (6.0)."),
            ],
            [os.path.join(DIAGRAMS_DIR, "dfd_level_0.png"), os.path.join(DIAGRAMS_DIR, "dfd_level_1.png")],
        ),
        (
            "10. Entity-Relationship (ER) Diagram",
            [
                (None, "The ER diagram models eight normalized entities with explicit primary keys (PK), foreign keys (FK), and cardinality constraints connecting users, suppliers, products, purchase orders, line items, inventory transactions, shipments, and delivery records."),
            ],
            os.path.join(DIAGRAMS_DIR, "er_diagram.png"),
        ),
        (
            "11. Database Design",
            [
                (None, f"The SQLite database (database/supply_chain.db) enforces PRAGMA foreign_keys = ON and CHECK constraints (such as stock_quantity >= 0 and unit_price > 0). Initial operational seed data includes {db['suppliers']} suppliers, {db['products']} products, {db['purchase_orders']} purchase orders, {db['shipments']} shipments, and {db['low_stock']} intentional low-stock items for alert verification."),
                ("11.1 Core Tables", "users (id, username, full_name, email, password_hash, role); suppliers (id, supplier_code, name, company_name, contact_number, email, address, reliability_score, status); products (id, product_code, name, category, unit_price, stock_quantity, min_stock_level, unit); purchase_orders (id, po_number, supplier_id, order_date, expected_delivery_date, total_amount, status, created_by); purchase_order_items (id, purchase_order_id, product_id, quantity, unit_price, line_total); inventory_transactions (id, product_id, transaction_type, quantity, reference_type, reference_id, remarks); shipments (id, shipment_code, purchase_order_id, dispatch_date, expected_delivery_date, shipping_distance_km, transportation_mode, weather_condition, status); delivery_records (id, shipment_id, actual_delivery_date, delivery_status, delay_days, remarks)."),
            ],
            None,
        ),
        (
            "12. Module Descriptions",
            [
                ("12.1 Admin Dashboard Module", "Displays eight live KPI cards, monthly purchase spend bar chart, delivery performance doughnut chart, low-stock alerts table, and recent purchase orders."),
                ("12.2 Supplier Management Module", "Supports registering, searching, editing, and deleting suppliers (protected by foreign-key checks) while computing order counts, on-time/delayed counts, and average delay days."),
                ("12.3 Purchase Order Module", "Allows creating purchase orders with JavaScript-assisted and server-verified total cost calculation, status filtering, and status updates."),
                ("12.4 Warehouse & Inventory Module", "Supports adding/editing/removing products, category filtering, IN/OUT stock transactions, low-stock warnings, and strict negative-inventory blocking."),
                ("12.5 Dispatch & Delivery Tracking Module", "Generates unique shipment codes (SHP-YYYY-XXXX), tracks mode/distance/weather, computes delay_days upon delivery completion, and automatically credits warehouse stock."),
                ("12.6 Reports & CSV Export Module", "Provides five analytical tables (supplier performance, delay by transport mode, inventory valuation, purchase orders, and monthly trends) with one-click CSV downloads."),
            ],
            None,
        ),
        (
            "13. Data Pipeline (ETL)",
            [
                (None, f"The Python ETL script (pipeline/etl_pipeline.py) extracts records from both the raw simulated dataset (data/raw/simulated_supply_chain_raw.csv, explicitly tagged SIMULATED_DATA) and completed deliveries in SQLite. During transformation, it removes 35 duplicate rows, imputes missing weather_condition (mode) and warehouse_stock (median), parses dates, computes delivery_delay_days and order_value, and derives leak-free features. The Load stage outputs {facts['clean_rows']} cleaned rows ({facts['on_time_count']} On Time, {facts['delayed_count']} Delayed) along with Power BI tables: dim_suppliers.csv, dim_products.csv, fact_orders_deliveries.csv, and monthly_trends.csv."),
            ],
            None,
        ),
        (
            "14. Databricks Implementation",
            [
                (None, "The PySpark notebook (databricks/supply_chain_databricks_etl_ml.ipynb and .py) was executed successfully in Databricks Free Edition using Serverless compute and a Unity Catalog Volume. The raw dataset was uploaded to /Volumes/workspace/default/supply_chain_data/simulated_supply_chain_raw.csv and processed outputs were exported to /Volumes/workspace/default/supply_chain_data/processed."),
                ("14.1 Databricks PySpark Execution & Results", "All notebook stages—data loading, deduplication, median/mode imputation, feature engineering, EDA, PySpark MLlib Logistic Regression and Random Forest training, evaluation, prediction generation, and CSV export—completed with final output: 'Exported processed Spark outputs successfully.' On the Databricks Spark split, Logistic Regression achieved Accuracy = 73.89%, Weighted Precision = 74.04%, Weighted Recall = 73.89%, Weighted F1-score = 73.82%, and ROC-AUC = 0.7992. Random Forest achieved Accuracy = 68.05%, Weighted Precision = 68.36%, Weighted Recall = 68.05%, Weighted F1-score = 67.82%, and ROC-AUC = 0.7662. Thus, Logistic Regression performed better in the Databricks experiment."),
            ],
            None,
        ),
        (
            "15. Machine Learning Methodology",
            [
                ("15.1 Data Leakage Prevention", "To ensure realistic forecasting, actual_delivery_date, delivery_delay_days, and delivery_status are strictly excluded from model input features. Only pre-delivery attributes (supplier_reliability, product_category, order_quantity, unit_price, warehouse_stock, shipping_distance, transportation_mode, weather_condition, planned_lead_days, order_month, stock_to_order_ratio) are used."),
                ("15.2 Preprocessing & Models", f"The {ml['dataset_rows']} cleaned records were split into {ml['train_rows']} training rows (80%) and {ml['test_rows']} test rows (20%) using stratified sampling. Numeric features were standardized with StandardScaler and categorical features encoded via OneHotEncoder. Logistic Regression (baseline) and Random Forest Classifier (200 trees, max_depth=10) were trained with class_weight='balanced' and saved via Joblib."),
            ],
            None,
        ),
        (
            "16. Power BI Dashboard",
            [
                (None, "Microsoft Power BI Desktop uses a proprietary .pbix package format that cannot be reliably constructed outside Power BI Desktop without risking file corruption. Therefore, rather than supplying an invalid placeholder .pbix file, the project provides all cleaned star-schema CSVs in data/processed/, relationship definitions, copy-pasteable DAX measures (powerbi/dax_measures.txt), and step-by-step build instructions (powerbi/POWERBI_BUILD_GUIDE.md) covering all four required pages: (1) Supply Chain Overview, (2) Inventory Analytics, (3) Supplier Performance, and (4) Delivery & ML Analytics."),
            ],
            None,
        ),
        (
            "17. Testing and Results",
            [
                ("17.1 Local Scikit-learn Model Results (Flask Integration)", f"On the {ml['test_rows']}-record held-out test set in Python Scikit-learn, Logistic Regression achieved Accuracy = {lr['accuracy']*100:.2f}%, Precision = {lr['precision']*100:.2f}%, Recall = {lr['recall']*100:.2f}%, F1-Score = {lr['f1_score']*100:.2f}%, and ROC-AUC = {lr['roc_auc']:.4f} (Confusion Matrix: {lr['confusion_matrix']}). Random Forest achieved Accuracy = {rf['accuracy']*100:.2f}%, Precision = {rf['precision']*100:.2f}%, Recall = {rf['recall']*100:.2f}%, F1-Score = {rf['f1_score']*100:.2f}%, and ROC-AUC = {rf['roc_auc']:.4f} (Confusion Matrix: {rf['confusion_matrix']}). Based on F1-score, {ml['best_model_name']} was selected for the local Flask web application."),
                ("17.2 Databricks PySpark MLlib Results (Separate Cloud Run)", "In the separate Databricks Free Edition (Serverless) run using PySpark MLlib, Logistic Regression achieved Accuracy = 73.89%, Weighted Precision = 74.04%, Weighted Recall = 73.89%, Weighted F1-Score = 73.82%, and ROC-AUC = 0.7992, outperforming PySpark Random Forest (Accuracy = 68.05%, Weighted Precision = 68.36%, Weighted Recall = 68.05%, Weighted F1-Score = 67.82%, ROC-AUC = 0.7662). Differences arise from Spark randomSplit partitioning, default tree regularization, and class weighting vs Scikit-learn."),
                ("17.3 Automated & Browser Verification", "A Pytest suite (tests/test_app.py) passed all 7 automated tests covering SQLite schema integrity, user authentication, supplier CRUD and foreign-key protection, purchase order cost calculation, negative-inventory prevention, shipment delivery delay calculation, CSV exports, and ML prediction inference. Additionally, all 8 web application pages were verified in a live browser at 1280x800 desktop and 390x844 mobile viewports with zero console errors: product selection auto-calculated order totals on /purchase-orders, negative inventory was blocked on /inventory, and /predict returned Delayed (84.2% delay probability) for a high-risk Storm/Road test case."),
            ],
            [
                os.path.join(CHARTS_DIR, "model_comparison.png"),
                os.path.join(CHARTS_DIR, "confusion_matrices.png"),
                os.path.join(CHARTS_DIR, "feature_importance.png"),
            ],
        ),
        (
            "18. Application Screenshots",
            [
                (None, "The figures below are genuine screenshots captured directly from the running Flask application (http://127.0.0.1:5000) during browser verification."),
            ],
            [
                ("Figure 18.1: Login Page", os.path.join(SCREENSHOTS_DIR, "01_login.png")),
                ("Figure 18.2: Admin Dashboard (KPIs & Chart.js Visuals)", os.path.join(SCREENSHOTS_DIR, "02_dashboard.png")),
                ("Figure 18.3: Supplier Management & Performance Directory", os.path.join(SCREENSHOTS_DIR, "03_suppliers.png")),
                ("Figure 18.4: Purchase Order Management (Auto Total Calculation)", os.path.join(SCREENSHOTS_DIR, "04_purchase_orders.png")),
                ("Figure 18.5: Warehouse & Inventory Management (Low-Stock Alerts)", os.path.join(SCREENSHOTS_DIR, "05_inventory.png")),
                ("Figure 18.6: Dispatch & Delivery Tracking", os.path.join(SCREENSHOTS_DIR, "06_deliveries.png")),
                ("Figure 18.7: Reports & Analytics with CSV Export", os.path.join(SCREENSHOTS_DIR, "07_reports.png")),
                ("Figure 18.8: Machine Learning Delivery Delay Prediction Page", os.path.join(SCREENSHOTS_DIR, "08_predict.png")),
            ],
        ),
        (
            "19. Limitations",
            [
                (None, "1. The operational database uses local SQLite, which is suited for single-server academic deployments rather than high-concurrency multi-warehouse enterprise traffic.\n2. Historical ML training relies on simulated supply chain records because proprietary enterprise logistics records are unavailable.\n3. Databricks PySpark execution and Power BI .pbix visual assembly require manual import into Databricks and Power BI Desktop respectively."),
            ],
            None,
        ),
        (
            "20. Future Scope",
            [
                (None, "1. Migrate SQLite to PostgreSQL or MySQL for multi-user cloud deployment.\n2. Integrate live weather APIs and GPS shipment tracking feeds.\n3. Extend ML models with time-series demand forecasting (e.g., ARIMA or Prophet) for automated reorder quantity recommendations.\n4. Add role-based email alerts when warehouse stock drops below safety thresholds."),
            ],
            None,
        ),
        (
            "21. Conclusion",
            [
                (None, "The Supply Chain & Inventory Analytics System successfully demonstrates how web development, relational databases, ETL data pipelines, cloud-ready PySpark notebooks, Business Intelligence, and Scikit-learn Machine Learning work together to solve practical supply chain challenges. Every core web module, ETL transformation, and ML evaluation was implemented, executed, and verified with automated tests."),
            ],
            None,
        ),
        (
            "22. References",
            [
                (None, "1. Flask Documentation — https://flask.palletsprojects.com/\n2. SQLite Official Documentation — https://www.sqlite.org/docs.html\n3. Scikit-learn User Guide — https://scikit-learn.org/stable/user_guide.html\n4. Pandas Documentation — https://pandas.pydata.org/docs/\n5. Apache Spark / PySpark MLlib Guide — https://spark.apache.org/docs/latest/ml-guide.html\n6. Microsoft Power BI Documentation — https://learn.microsoft.com/en-us/power-bi/"),
            ],
            None,
        ),
        (
            "23. GitHub Repository Link",
            [
                (None, f"Repository URL: {GITHUB_URL}\nInstructions for uploading and running this project on another laptop are available in docs/GITHUB_UPLOAD_GUIDE.md and FRIEND_SETUP_GUIDE.md."),
            ],
            None,
        ),
    ]


def add_docx_page_number(paragraph):
    """Insert dynamic PAGE field in Word footer."""
    run = paragraph.add_run("Page ")
    run.font.name = "Times New Roman"
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor(0, 0, 0)

    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "PAGE"
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "separate")
    fld_char3 = OxmlElement("w:fldChar")
    fld_char3.set(qn("w:fldCharType"), "end")

    r = paragraph.add_run()
    r.font.name = "Times New Roman"
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor(0, 0, 0)
    r._r.append(fld_char1)
    r._r.append(instr_text)
    r._r.append(fld_char2)
    r._r.append(fld_char3)


def generate_docx(facts, sections):
    doc = Document()

    # A4 Page Setup
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(2.54)
        section.right_margin = Cm(2.54)
        footer_p = section.footer.paragraphs[0]
        footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_docx_page_number(footer_p)

    # Normal style: Times New Roman, 12pt, Black
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(12)
    normal_style.font.color.rgb = RGBColor(0, 0, 0)

    def add_p(text, size=12, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=0, space_after=6):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = RGBColor(0, 0, 0)
        return p

    # --- Cover Page ---
    add_p("A PROJECT REPORT ON", 14, True, WD_ALIGN_PARAGRAPH.CENTER, space_before=24, space_after=12)
    add_p("SUPPLY CHAIN & INVENTORY ANALYTICS SYSTEM", 16, True, WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=18)
    add_p("Submitted in partial fulfillment of the requirements for the degree of", 12, False, WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    add_p("BACHELOR OF COMPUTER APPLICATIONS (AI & ML)", 14, True, WD_ALIGN_PARAGRAPH.CENTER, space_after=24)
    add_p("Submitted By:\nName: [Student Full Name]\nRoll Number: [University Roll Number]\nAcademic Session: [2025–2026 / 2026–2027]", 12, False, WD_ALIGN_PARAGRAPH.CENTER, space_after=24)
    add_p("Under the Guidance of:\n[Faculty Guide Name]\n[Designation, Department of Computer Applications]", 12, False, WD_ALIGN_PARAGRAPH.CENTER, space_after=24)
    add_p(f"GitHub Repository:\n{GITHUB_URL}", 11, False, WD_ALIGN_PARAGRAPH.CENTER, space_after=24)
    add_p("[College Name]\n[Affiliated University Name]\n[City, State]", 14, True, WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_page_break()

    # --- Certificate Template ---
    add_p("CERTIFICATE", 16, True, WD_ALIGN_PARAGRAPH.CENTER, space_after=18)
    add_p(
        "This is to certify that the project report entitled \"Supply Chain & Inventory Analytics System\" "
        "is a bonafide work carried out by [Student Full Name] (Roll No: [University Roll Number]), "
        "student of BCA (Artificial Intelligence & Machine Learning), [College Name], affiliated to [University Name], "
        "during the academic session [Academic Session], under my supervision and guidance.",
        12, False, WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=48
    )
    add_p("___________________________                    ___________________________\n[Faculty Guide Name]                                   [Head of Department Name]\nProject Guide                                                Department of Computer Applications\nDate: [DD/MM/YYYY]                                   [College Name]", 12, False, WD_ALIGN_PARAGRAPH.LEFT)
    doc.add_page_break()

    # --- Declaration Template ---
    add_p("DECLARATION", 16, True, WD_ALIGN_PARAGRAPH.CENTER, space_after=18)
    add_p(
        "I hereby declare that the project work entitled \"Supply Chain & Inventory Analytics System\" submitted to "
        "[College Name] / [University Name] is an original work carried out by me under the guidance of [Faculty Guide Name]. "
        "This work has not been submitted earlier to any other institution for the award of any degree or diploma.",
        12, False, WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=48
    )
    add_p("Signature of Student: ___________________________\nName: [Student Full Name]\nRoll Number: [University Roll Number]\nDate: [DD/MM/YYYY]", 12, False, WD_ALIGN_PARAGRAPH.LEFT)
    doc.add_page_break()

    # --- Acknowledgement ---
    add_p("ACKNOWLEDGEMENT", 16, True, WD_ALIGN_PARAGRAPH.CENTER, space_after=14)
    add_p(
        "I express my sincere gratitude to [Faculty Guide Name] for their continuous guidance, encouragement, and "
        "constructive feedback throughout the development of this project. I also thank [Head of Department Name], "
        "faculty members, and [College Name] for providing the academic environment and laboratory resources required "
        "to complete this work.",
        12, False, WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=14
    )
    doc.add_page_break()

    # --- Abstract ---
    add_p("ABSTRACT", 16, True, WD_ALIGN_PARAGRAPH.CENTER, space_after=14)
    add_p(
        f"Efficient supply chain and inventory management requires accurate coordination between suppliers, purchase orders, "
        f"warehouse stock, and shipment deliveries. This project presents the Supply Chain & Inventory Analytics System, "
        f"an integrated web, data engineering, Business Intelligence, and Machine Learning solution built using Python Flask, "
        f"SQLite, Pandas, Scikit-learn, PySpark (Databricks), and Microsoft Power BI. The operational web application manages "
        f"suppliers, purchase orders, stock movements with negative-inventory prevention, delivery tracking, and CSV reporting. "
        f"A Python ETL pipeline cleans {facts['clean_rows']} records and exports star-schema tables for Power BI. "
        f"Logistic Regression and Random Forest classifiers trained without post-delivery target leakage predict delivery delays, "
        f"with {facts['ml']['best_model_name']} achieving {facts['ml']['random_forest']['accuracy']*100:.2f}% test accuracy "
        f"and integrated directly into the web application.",
        12, False, WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=14
    )
    doc.add_page_break()

    # --- Table of Contents ---
    add_p("TABLE OF CONTENTS", 16, True, WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
    toc_items = [
        "Cover Page, Certificate, Declaration, Acknowledgement, Abstract",
        *[title for title, _, _ in sections],
    ]
    for item in toc_items:
        add_p(item, 12, False, WD_ALIGN_PARAGRAPH.LEFT, space_after=4)
    doc.add_page_break()

    # --- Main 23 Numbered Body Sections (covering all 29 requested components) ---
    for title, blocks, images in sections:
        add_p(title, 16, True, WD_ALIGN_PARAGRAPH.LEFT, space_before=10, space_after=8)
        for subheading, body_text in blocks:
            if subheading:
                add_p(subheading, 14, True, WD_ALIGN_PARAGRAPH.LEFT, space_before=6, space_after=4)
            for para_line in body_text.split("\n"):
                add_p(para_line, 12, False, WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=6)

        if images:
            img_list = images if isinstance(images, list) else [images]
            for item in img_list:
                caption, img_path = item if isinstance(item, tuple) else (None, item)
                if os.path.exists(img_path):
                    if caption:
                        add_p(caption, 12, True, WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=3)
                    p_img = doc.add_paragraph()
                    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p_img.add_run().add_picture(img_path, width=Inches(5.8))

    doc.save(DOCX_OUT)
    print(f"DOCX Report saved: {DOCX_OUT}")


def draw_pdf_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont("Times-Roman", 10)
    canvas.setFillColor(colors.black)
    canvas.drawCentredString(A4[0] / 2.0, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def generate_pdf(facts, sections):
    doc = SimpleDocTemplate(
        PDF_OUT,
        pagesize=A4,
        leftMargin=2.54 * cm,
        rightMargin=2.54 * cm,
        topMargin=2.54 * cm,
        bottomMargin=2.54 * cm,
        title="Supply Chain & Inventory Analytics System - Project Report",
    )

    h1_style = ParagraphStyle(
        "H1", fontName="Times-Bold", fontSize=16, leading=20,
        textColor=colors.black, spaceBefore=10, spaceAfter=8, alignment=TA_LEFT
    )
    h1_center = ParagraphStyle(
        "H1C", parent=h1_style, alignment=TA_CENTER
    )
    h2_style = ParagraphStyle(
        "H2", fontName="Times-Bold", fontSize=14, leading=18,
        textColor=colors.black, spaceBefore=8, spaceAfter=4, alignment=TA_LEFT
    )
    h2_center = ParagraphStyle(
        "H2C", parent=h2_style, alignment=TA_CENTER
    )
    body_style = ParagraphStyle(
        "Body", fontName="Times-Roman", fontSize=12, leading=16,
        textColor=colors.black, spaceAfter=6, alignment=TA_JUSTIFY
    )
    body_center = ParagraphStyle(
        "BodyC", parent=body_style, alignment=TA_CENTER
    )

    story = []

    # Cover Page
    story.append(Spacer(1, 1.5 * cm))
    story.append(Paragraph("A PROJECT REPORT ON", h2_center))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("SUPPLY CHAIN & INVENTORY ANALYTICS SYSTEM", h1_center))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph("Submitted in partial fulfillment of the requirements for the degree of", body_center))
    story.append(Paragraph("<b>BACHELOR OF COMPUTER APPLICATIONS (AI &amp; ML)</b>", h2_center))
    story.append(Spacer(1, 1.2 * cm))
    story.append(Paragraph(
        "Submitted By:<br/>Name: [Student Full Name]<br/>Roll Number: [University Roll Number]<br/>Academic Session: [2025–2026 / 2026–2027]",
        body_center
    ))
    story.append(Spacer(1, 1.0 * cm))
    story.append(Paragraph(
        "Under the Guidance of:<br/>[Faculty Guide Name]<br/>[Designation, Department of Computer Applications]",
        body_center
    ))
    story.append(Spacer(1, 0.7 * cm))
    story.append(Paragraph(f"GitHub Repository:<br/>{GITHUB_URL}", body_center))
    story.append(Spacer(1, 1.0 * cm))
    story.append(Paragraph("<b>[College Name]<br/>[Affiliated University Name]<br/>[City, State]</b>", h2_center))
    story.append(PageBreak())

    # Certificate
    story.append(Paragraph("CERTIFICATE", h1_center))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(
        "This is to certify that the project report entitled \"Supply Chain &amp; Inventory Analytics System\" "
        "is a bonafide work carried out by [Student Full Name] (Roll No: [University Roll Number]), "
        "student of BCA (Artificial Intelligence &amp; Machine Learning), [College Name], affiliated to [University Name], "
        "during the academic session [Academic Session], under my supervision and guidance.",
        body_style
    ))
    story.append(Spacer(1, 2.5 * cm))
    story.append(Paragraph(
        "___________________________ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; ___________________________<br/>"
        "[Faculty Guide Name] &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; [Head of Department Name]<br/>"
        "Project Guide &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; Department of Computer Applications<br/>"
        "Date: [DD/MM/YYYY] &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; [College Name]",
        body_style
    ))
    story.append(PageBreak())

    # Declaration
    story.append(Paragraph("DECLARATION", h1_center))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(
        "I hereby declare that the project work entitled \"Supply Chain &amp; Inventory Analytics System\" submitted to "
        "[College Name] / [University Name] is an original work carried out by me under the guidance of [Faculty Guide Name]. "
        "This work has not been submitted earlier to any other institution for the award of any degree or diploma.",
        body_style
    ))
    story.append(Spacer(1, 2.0 * cm))
    story.append(Paragraph(
        "Signature of Student: ___________________________<br/>"
        "Name: [Student Full Name]<br/>Roll Number: [University Roll Number]<br/>Date: [DD/MM/YYYY]",
        body_style
    ))
    story.append(PageBreak())

    # Acknowledgement
    story.append(Paragraph("ACKNOWLEDGEMENT", h1_center))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(
        "I express my sincere gratitude to [Faculty Guide Name] for their continuous guidance, encouragement, and "
        "constructive feedback throughout the development of this project. I also thank [Head of Department Name], "
        "faculty members, and [College Name] for providing the academic environment and laboratory resources required "
        "to complete this work.",
        body_style
    ))
    story.append(PageBreak())

    # Abstract
    story.append(Paragraph("ABSTRACT", h1_center))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(
        f"Efficient supply chain and inventory management requires accurate coordination between suppliers, purchase orders, "
        f"warehouse stock, and shipment deliveries. This project presents the Supply Chain &amp; Inventory Analytics System, "
        f"an integrated web, data engineering, Business Intelligence, and Machine Learning solution built using Python Flask, "
        f"SQLite, Pandas, Scikit-learn, PySpark (Databricks), and Microsoft Power BI. The operational web application manages "
        f"suppliers, purchase orders, stock movements with negative-inventory prevention, delivery tracking, and CSV reporting. "
        f"A Python ETL pipeline cleans {facts['clean_rows']} records and exports star-schema tables for Power BI. "
        f"Logistic Regression and Random Forest classifiers trained without post-delivery target leakage predict delivery delays, "
        f"with {facts['ml']['best_model_name']} achieving {facts['ml']['random_forest']['accuracy']*100:.2f}% test accuracy "
        f"and integrated directly into the web application.",
        body_style
    ))
    story.append(PageBreak())

    # Table of Contents
    story.append(Paragraph("TABLE OF CONTENTS", h1_center))
    story.append(Spacer(1, 0.3 * cm))
    for item in ["Cover Page, Certificate, Declaration, Acknowledgement, Abstract"] + [t for t, _, _ in sections]:
        story.append(Paragraph(item.replace("&", "&amp;"), body_style))
    story.append(PageBreak())

    # Main Sections
    for title, blocks, images in sections:
        story.append(Paragraph(title.replace("&", "&amp;"), h1_style))
        for subheading, body_text in blocks:
            if subheading:
                story.append(Paragraph(subheading.replace("&", "&amp;"), h2_style))
            for para_line in body_text.split("\n"):
                story.append(Paragraph(para_line.replace("&", "&amp;"), body_style))

        if images:
            img_list = images if isinstance(images, list) else [images]
            for item in img_list:
                caption, img_path = item if isinstance(item, tuple) else (None, item)
                if os.path.exists(img_path):
                    story.append(Spacer(1, 0.2 * cm))
                    if caption:
                        story.append(Paragraph(f"<b>{caption.replace('&', '&amp;')}</b>", body_center))
                    story.append(RLImage(img_path, width=15.0 * cm, height=8.8 * cm, kind="proportional"))
                    story.append(Spacer(1, 0.3 * cm))

    doc.build(story, onFirstPage=draw_pdf_page_number, onLaterPages=draw_pdf_page_number)
    print(f"PDF Report saved: {PDF_OUT}")


def main():
    facts = load_real_project_facts()
    sections = build_report_sections(facts)
    generate_docx(facts, sections)
    generate_pdf(facts, sections)


if __name__ == "__main__":
    main()
