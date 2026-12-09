"""
Machine Learning Training & Evaluation Script for Delivery Delay Prediction.

Models trained:
  1. Logistic Regression (Baseline)
  2. Random Forest Classifier (Comparison)

Data Leakage Prevention:
  - Excludes actual_delivery_date, delivery_delay_days, and delivery_status from features.
  - Uses only order-time and dispatch-time attributes available before delivery occurs.
"""
import json
import os
import sys
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from config import Config

NUMERIC_FEATURES = [
    "supplier_reliability",
    "order_quantity",
    "unit_price",
    "warehouse_stock",
    "shipping_distance",
    "planned_lead_days",
    "order_month",
    "stock_to_order_ratio",
]

CATEGORICAL_FEATURES = [
    "product_category",
    "transportation_mode",
    "weather_condition",
]

FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES
FORBIDDEN_LEAKAGE_COLS = {"actual_delivery_date", "delivery_delay_days", "delivery_status", "is_delayed"}


def evaluate_model(name, pipeline, X_test, y_test):
    """Compute genuine classification metrics on the held-out test set."""
    y_pred = pipeline.predict(X_test)
    y_prob = pipeline.predict_proba(X_test)[:, 1]
    cm = confusion_matrix(y_test, y_pred)

    return {
        "model_name": name,
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
        "confusion_matrix": cm.tolist(),
    }, y_pred, y_prob


def save_evaluation_charts(lr_metrics, rf_metrics, rf_pipeline, charts_dir):
    """Generate clean Matplotlib/Seaborn evaluation plots for report and docs."""
    os.makedirs(charts_dir, exist_ok=True)
    sns.set_theme(style="whitegrid")

    # 1. Model Comparison Bar Chart
    metrics_names = ["accuracy", "precision", "recall", "f1_score", "roc_auc"]
    labels = ["Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC"]
    lr_vals = [lr_metrics[m] for m in metrics_names]
    rf_vals = [rf_metrics[m] for m in metrics_names]

    x = np.arange(len(labels))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    b1 = ax.bar(x - width / 2, lr_vals, width, label="Logistic Regression", color="#4B5563")
    b2 = ax.bar(x + width / 2, rf_vals, width, label="Random Forest", color="#1E3A8A")
    ax.set_ylabel("Score (0.0 - 1.0)")
    ax.set_title("Delivery Delay Model Performance Comparison (Test Set)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 1.08)
    ax.legend()
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.annotate(f"{h:.2f}", (bar.get_x() + bar.get_width() / 2, h), ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(charts_dir, "model_comparison.png"))
    plt.close(fig)

    # 2. Confusion Matrices Side-by-Side
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), dpi=150)
    for ax, m_res in zip(axes, [lr_metrics, rf_metrics]):
        cm = np.array(m_res["confusion_matrix"])
        sns.heatmap(
            cm,
            annot=True,
            fmt="d",
            cmap="Blues",
            cbar=False,
            ax=ax,
            xticklabels=["On Time (0)", "Delayed (1)"],
            yticklabels=["On Time (0)", "Delayed (1)"],
        )
        ax.set_title(f"{m_res['model_name']}\nConfusion Matrix")
        ax.set_xlabel("Predicted Label")
        ax.set_ylabel("Actual Label")
    plt.tight_layout()
    plt.savefig(os.path.join(charts_dir, "confusion_matrices.png"))
    plt.close(fig)

    # 3. Feature Importance (Random Forest)
    preprocessor = rf_pipeline.named_steps["preprocessor"]
    clf = rf_pipeline.named_steps["classifier"]
    ohe_names = preprocessor.named_transformers_["cat"].get_feature_names_out(CATEGORICAL_FEATURES).tolist()
    all_feature_names = NUMERIC_FEATURES + ohe_names
    importances = clf.feature_importances_

    imp_df = (
        pd.DataFrame({"feature": all_feature_names, "importance": importances})
        .sort_values("importance", ascending=False)
        .head(10)
    )

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    sns.barplot(data=imp_df, x="importance", y="feature", color="#1E3A8A", ax=ax)
    ax.set_title("Top 10 Feature Importances - Random Forest Classifier")
    ax.set_xlabel("Relative Importance")
    ax.set_ylabel("Feature")
    plt.tight_layout()
    plt.savefig(os.path.join(charts_dir, "feature_importance.png"))
    plt.close(fig)

    return imp_df.to_dict(orient="records")


def train_and_save_models():
    """Load cleaned dataset, train LR & RF models, evaluate, and save artifacts."""
    if not os.path.exists(Config.CLEANED_DATASET_PATH):
        raise FileNotFoundError(
            f"Cleaned dataset not found at {Config.CLEANED_DATASET_PATH}. Run pipeline/etl_pipeline.py first."
        )

    df = pd.read_csv(Config.CLEANED_DATASET_PATH)

    # Guard against target leakage
    overlap = set(FEATURE_COLUMNS) & FORBIDDEN_LEAKAGE_COLS
    if overlap:
        raise ValueError(f"Data leakage detected! Remove forbidden columns: {overlap}")

    X = df[FEATURE_COLUMNS].copy()
    y = df["is_delayed"].astype(int)

    X_train, X_test, y_train, y_test, idx_train, idx_test = train_test_split(
        X, y, df.index, test_size=0.20, random_state=42, stratify=y
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
        ]
    )

    lr_pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("classifier", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
        ]
    )

    rf_pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=200,
                    max_depth=10,
                    min_samples_leaf=5,
                    class_weight="balanced",
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )

    lr_pipeline.fit(X_train, y_train)
    rf_pipeline.fit(X_train, y_train)

    lr_metrics, lr_pred, lr_prob = evaluate_model("Logistic Regression", lr_pipeline, X_test, y_test)
    rf_metrics, rf_pred, rf_prob = evaluate_model("Random Forest", rf_pipeline, X_test, y_test)

    charts_dir = os.path.join(BASE_DIR, "ml", "charts")
    top_features = save_evaluation_charts(lr_metrics, rf_metrics, rf_pipeline, charts_dir)

    # Select best model by F1-score (breaking ties by ROC-AUC)
    if (rf_metrics["f1_score"], rf_metrics["roc_auc"]) >= (lr_metrics["f1_score"], lr_metrics["roc_auc"]):
        best_model_name = "Random Forest"
        best_pipeline = rf_pipeline
        best_pred, best_prob = rf_pred, rf_prob
    else:
        best_model_name = "Logistic Regression"
        best_pipeline = lr_pipeline
        best_pred, best_prob = lr_pred, lr_prob

    # Save test-set prediction output CSV for Power BI Page 4
    test_subset = df.loc[idx_test, [
        "record_id", "supplier_id", "product_id", "product_category",
        "transportation_mode", "weather_condition", "shipping_distance",
        "supplier_reliability", "delivery_status"
    ]].copy()
    test_subset = test_subset.rename(columns={"delivery_status": "actual_delivery_status"})
    test_subset["predicted_delivery_status"] = np.where(best_pred == 1, "Delayed", "On Time")
    test_subset["delay_probability_pct"] = (best_prob * 100).round(2)
    test_subset["risk_level"] = pd.cut(
        test_subset["delay_probability_pct"],
        bins=[-0.1, 35.0, 65.0, 100.1],
        labels=["Low Risk", "Medium Risk", "High Risk"],
    ).astype(str)
    test_subset["model_used"] = best_model_name
    test_subset.to_csv(os.path.join(Config.PROCESSED_DIR, "ml_predictions_output.csv"), index=False)

    # Save Joblib bundle
    os.makedirs(os.path.dirname(Config.MODEL_PATH), exist_ok=True)
    model_bundle = {
        "best_model_name": best_model_name,
        "best_pipeline": best_pipeline,
        "logistic_regression_pipeline": lr_pipeline,
        "random_forest_pipeline": rf_pipeline,
        "feature_columns": FEATURE_COLUMNS,
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "categories": {
            "product_category": sorted(df["product_category"].unique().tolist()),
            "transportation_mode": sorted(df["transportation_mode"].unique().tolist()),
            "weather_condition": sorted(df["weather_condition"].unique().tolist()),
        },
    }
    joblib.dump(model_bundle, Config.MODEL_PATH)

    metrics_payload = {
        "dataset_rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "delayed_rate_pct": round(float(y.mean() * 100), 2),
        "best_model_name": best_model_name,
        "logistic_regression": lr_metrics,
        "random_forest": rf_metrics,
        "top_features": top_features,
    }
    with open(Config.METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)

    return metrics_payload


if __name__ == "__main__":
    results = train_and_save_models()
    print("ML Training & Evaluation Complete:")
    print(f"  Dataset: {results['dataset_rows']} rows (Train: {results['train_rows']}, Test: {results['test_rows']})")
    print(f"  Best Model Selected: {results['best_model_name']}")
    print("  Logistic Regression:", results["logistic_regression"])
    print("  Random Forest:      ", results["random_forest"])
