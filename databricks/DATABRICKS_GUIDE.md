# Databricks Setup & Execution Guide

This guide documents how to run `supply_chain_databricks_etl_ml.ipynb` (or `.py`) in **Databricks Free Edition** using **Serverless compute** and a **Unity Catalog Volume**.

---

## Verified Execution Environment & Results

- **Platform:** Databricks Free Edition (Serverless Compute)
- **Input Volume Path:** `/Volumes/workspace/default/supply_chain_data/simulated_supply_chain_raw.csv`
- **Output Volume Path:** `/Volumes/workspace/default/supply_chain_data/processed`
- **Final Output Confirmed:** `"Exported processed Spark outputs successfully."`

### Actual Databricks PySpark MLlib Results (Kept Separate from Local Flask Scikit-learn Model)
| Model | Accuracy | Weighted Precision | Weighted Recall | Weighted F1-Score | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| **Logistic Regression** | **73.89%** | **74.04%** | **73.89%** | **73.82%** | **0.7992** |
| **Random Forest** | 68.05% | 68.36% | 68.05% | 67.82% | 0.7662 |

*In the Databricks PySpark experiment, **Logistic Regression** outperformed Random Forest across all metrics, whereas the local Flask application continues to use the separately trained Scikit-learn Random Forest pipeline saved in `ml/delivery_delay_model.joblib`.*

---

## Step-by-Step Instructions to Re-Run in Databricks

1. **Sign In:** Open Databricks Free Edition and navigate to **Catalog**.
2. **Create Volume & Upload Dataset:**
   - Under `workspace` -> `default`, create a Volume named `supply_chain_data`.
   - Upload `data/raw/simulated_supply_chain_raw.csv` into `/Volumes/workspace/default/supply_chain_data/`.
3. **Import Notebook:**
   - Go to **Workspace** -> **Import** -> select `databricks/supply_chain_databricks_etl_ml.ipynb`.
4. **Select Compute & Run:**
   - Attach **Serverless** compute (or a single-node cluster).
   - Click **Run all** to execute data loading, cleaning, EDA, feature engineering, PySpark MLlib training/evaluation, and CSV export to `/Volumes/workspace/default/supply_chain_data/processed`.
