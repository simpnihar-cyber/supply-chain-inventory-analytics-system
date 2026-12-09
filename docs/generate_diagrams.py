"""
Generates clean, academic black-and-white diagrams for the Project Report:
  1. system_architecture.png
  2. dfd_level_0.png
  3. dfd_level_1.png
  4. er_diagram.png
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

DIAGRAMS_DIR = os.path.join(os.path.dirname(__file__), "diagrams")


def draw_box(ax, x, y, w, h, text, fontsize=9, bold=False, shape="rect"):
    if shape == "round":
        box = FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.04",
            linewidth=1.2, edgecolor="#000000", facecolor="#F8FAFC"
        )
    else:
        box = FancyBboxPatch(
            (x, y), w, h, boxstyle="square,pad=0.01",
            linewidth=1.2, edgecolor="#000000", facecolor="#FFFFFF"
        )
    ax.add_patch(box)
    ax.text(
        x + w / 2, y + h / 2, text,
        ha="center", va="center", fontsize=fontsize,
        fontweight="bold" if bold else "normal", color="#000000",
        family="serif"
    )


def draw_arrow(ax, x1, y1, x2, y2, label=""):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="->", color="#000000", lw=1.1)
    )
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(mx, my + 0.02, label, ha="center", va="bottom", fontsize=7.5, color="#000000", family="serif")


def make_system_architecture():
    fig, ax = plt.subplots(figsize=(9, 5), dpi=180)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.95, "System Architecture - Supply Chain & Inventory Analytics System",
            ha="center", va="center", fontsize=11, fontweight="bold", family="serif")

    # Presentation Layer
    draw_box(ax, 0.06, 0.72, 0.40, 0.14, "Web UI (HTML, Bootstrap 5, JS, Chart.js)\nDashboard, Suppliers, POs, Stock, Deliveries, ML", 8.5, True, "round")
    draw_box(ax, 0.56, 0.72, 0.38, 0.14, "Microsoft Power BI Desktop\n4-Page Analytics Dashboard (Star Schema)", 8.5, True, "round")

    # Application & Processing Layer
    draw_box(ax, 0.06, 0.44, 0.40, 0.16, "Python Flask Application (app.py)\nREST/Form Routes, Auth, Stock Rules, CSV Export\nML Inference (ml/predict.py)", 8.5, False)
    draw_box(ax, 0.56, 0.44, 0.38, 0.16, "Data Pipeline & ML Layer\nETL (pipeline/etl_pipeline.py)\nScikit-learn (LR & RF) + Databricks PySpark", 8.5, False)

    # Data Layer
    draw_box(ax, 0.06, 0.14, 0.40, 0.16, "SQLite Relational Database\n(supply_chain.db - 8 Normalized Tables)", 8.5, True)
    draw_box(ax, 0.56, 0.14, 0.38, 0.16, "Dataset & Model Artifacts\nRaw CSV (3,535 rows) | Processed CSVs\ndelivery_delay_model.joblib", 8.5, False)

    draw_arrow(ax, 0.26, 0.72, 0.26, 0.61, "HTTP")
    draw_arrow(ax, 0.26, 0.44, 0.26, 0.31, "SQL")
    draw_arrow(ax, 0.47, 0.22, 0.55, 0.49, "Extract")
    draw_arrow(ax, 0.75, 0.44, 0.75, 0.31, "Save/Load")
    draw_arrow(ax, 0.75, 0.61, 0.75, 0.72, "Clean CSVs")
    draw_arrow(ax, 0.55, 0.24, 0.47, 0.48, "Joblib")

    plt.tight_layout()
    plt.savefig(os.path.join(DIAGRAMS_DIR, "system_architecture.png"))
    plt.close(fig)


def make_dfd_level_0():
    fig, ax = plt.subplots(figsize=(8.5, 4.2), dpi=180)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.93, "Context Diagram (DFD Level 0)", ha="center", va="center", fontsize=11, fontweight="bold", family="serif")

    draw_box(ax, 0.04, 0.55, 0.22, 0.18, "Admin / Warehouse\nManager", 9, True)
    draw_box(ax, 0.04, 0.18, 0.22, 0.18, "Suppliers &\nLogistics Carriers", 9, True)
    draw_box(ax, 0.37, 0.36, 0.26, 0.26, "0.0\nSupply Chain &\nInventory Analytics\nSystem", 9.5, True, "round")
    draw_box(ax, 0.74, 0.55, 0.22, 0.18, "Power BI\nAnalytics User", 9, True)
    draw_box(ax, 0.74, 0.18, 0.22, 0.18, "Databricks\nPySpark Workspace", 9, True)

    draw_arrow(ax, 0.26, 0.64, 0.37, 0.53, "Orders / Stock / Predict")
    draw_arrow(ax, 0.37, 0.48, 0.26, 0.59, "KPIs / Alerts / CSV")
    draw_arrow(ax, 0.26, 0.27, 0.37, 0.42, "Delivery Dates")
    draw_arrow(ax, 0.63, 0.53, 0.74, 0.62, "Clean Star-Schema CSVs")
    draw_arrow(ax, 0.63, 0.42, 0.74, 0.28, "Raw/Processed CSV")

    plt.tight_layout()
    plt.savefig(os.path.join(DIAGRAMS_DIR, "dfd_level_0.png"))
    plt.close(fig)


def make_dfd_level_1():
    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=180)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.95, "Data Flow Diagram (DFD Level 1)", ha="center", va="center", fontsize=11, fontweight="bold", family="serif")

    draw_box(ax, 0.04, 0.72, 0.24, 0.14, "1.0 Supplier &\nProduct Master", 8.5, True, "round")
    draw_box(ax, 0.38, 0.72, 0.24, 0.14, "2.0 Purchase Order\nProcessing", 8.5, True, "round")
    draw_box(ax, 0.72, 0.72, 0.24, 0.14, "3.0 Warehouse &\nStock Validation", 8.5, True, "round")
    draw_box(ax, 0.04, 0.40, 0.24, 0.14, "4.0 Dispatch &\nDelivery Tracking", 8.5, True, "round")
    draw_box(ax, 0.38, 0.40, 0.24, 0.14, "5.0 Python ETL\nPipeline", 8.5, True, "round")
    draw_box(ax, 0.72, 0.40, 0.24, 0.14, "6.0 ML Delay\nPrediction Engine", 8.5, True, "round")

    draw_box(ax, 0.12, 0.12, 0.32, 0.14, "D1: SQLite Database\n(supply_chain.db)", 8.5, False)
    draw_box(ax, 0.56, 0.12, 0.34, 0.14, "D2: Processed CSVs & Joblib Model\n(Power BI / Databricks / Flask)", 8.5, False)

    draw_arrow(ax, 0.28, 0.79, 0.38, 0.79, "Supplier/Item")
    draw_arrow(ax, 0.62, 0.79, 0.72, 0.79, "Stock IN")
    draw_arrow(ax, 0.50, 0.72, 0.18, 0.55, "PO Details")
    draw_arrow(ax, 0.18, 0.40, 0.24, 0.26, "Shipments")
    draw_arrow(ax, 0.84, 0.72, 0.36, 0.26, "Tx Logs")
    draw_arrow(ax, 0.36, 0.26, 0.46, 0.40, "Extract")
    draw_arrow(ax, 0.50, 0.40, 0.68, 0.26, "Load CSVs")
    draw_arrow(ax, 0.78, 0.26, 0.82, 0.40, "Model")

    plt.tight_layout()
    plt.savefig(os.path.join(DIAGRAMS_DIR, "dfd_level_1.png"))
    plt.close(fig)


def make_er_diagram():
    fig, ax = plt.subplots(figsize=(9.5, 5.5), dpi=180)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "Entity-Relationship (ER) Diagram - 8 Relational Tables", ha="center", va="center", fontsize=11, fontweight="bold", family="serif")

    draw_box(ax, 0.03, 0.68, 0.20, 0.20, "USERS\nPK: id\nusername, role\npassword_hash", 8, False)
    draw_box(ax, 0.03, 0.36, 0.20, 0.22, "SUPPLIERS\nPK: id\nsupplier_code\ncompany_name\nreliability_score", 8, False)
    draw_box(ax, 0.34, 0.52, 0.24, 0.26, "PURCHASE_ORDERS\nPK: id\npo_number\nFK: supplier_id, created_by\norder_date, total_amount\nstatus", 8, False)
    draw_box(ax, 0.68, 0.66, 0.28, 0.22, "PURCHASE_ORDER_ITEMS\nPK: id\nFK: purchase_order_id\nFK: product_id\nquantity, unit_price, line_total", 8, False)
    draw_box(ax, 0.68, 0.34, 0.28, 0.24, "PRODUCTS\nPK: id\nproduct_code, category\nunit_price, stock_quantity\nmin_stock_level", 8, False)
    draw_box(ax, 0.68, 0.05, 0.28, 0.22, "INVENTORY_TRANSACTIONS\nPK: id\nFK: product_id\ntransaction_type (IN/OUT)\nquantity, reference_type", 8, False)
    draw_box(ax, 0.34, 0.16, 0.24, 0.24, "SHIPMENTS\nPK: id\nshipment_code\nFK: purchase_order_id\ndispatch_date, mode, weather\nshipping_distance_km", 8, False)
    draw_box(ax, 0.03, 0.05, 0.22, 0.22, "DELIVERY_RECORDS\nPK: id\nFK: shipment_id (1:1)\nactual_delivery_date\ndelivery_status, delay_days", 8, False)

    draw_arrow(ax, 0.23, 0.76, 0.34, 0.68, "1:N")
    draw_arrow(ax, 0.23, 0.47, 0.34, 0.60, "1:N")
    draw_arrow(ax, 0.58, 0.68, 0.68, 0.76, "1:N")
    draw_arrow(ax, 0.82, 0.58, 0.82, 0.66, "1:N")
    draw_arrow(ax, 0.82, 0.34, 0.82, 0.27, "1:N")
    draw_arrow(ax, 0.46, 0.52, 0.46, 0.40, "1:N")
    draw_arrow(ax, 0.34, 0.24, 0.25, 0.18, "1:1")

    plt.tight_layout()
    plt.savefig(os.path.join(DIAGRAMS_DIR, "er_diagram.png"))
    plt.close(fig)


def main():
    os.makedirs(DIAGRAMS_DIR, exist_ok=True)
    make_system_architecture()
    make_dfd_level_0()
    make_dfd_level_1()
    make_er_diagram()
    print(f"Diagrams created in {DIAGRAMS_DIR}")


if __name__ == "__main__":
    main()
