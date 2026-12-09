"""
Inference helper for the Flask Web Application.
Loads the saved Joblib model bundle and generates delivery delay predictions,
probabilities, and actionable recommendations without target leakage.
"""
import os
import sys
import joblib
import pandas as pd

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from config import Config

_MODEL_BUNDLE = None


def load_model_bundle():
    """Load and cache the trained model bundle from disk."""
    global _MODEL_BUNDLE
    if _MODEL_BUNDLE is None:
        if not os.path.exists(Config.MODEL_PATH):
            raise FileNotFoundError(
                f"Trained model not found at {Config.MODEL_PATH}. Run ml/train_model.py first."
            )
        _MODEL_BUNDLE = joblib.load(Config.MODEL_PATH)
    return _MODEL_BUNDLE


def predict_delivery_delay(order_input):
    """
    Predict delivery status ('On Time' or 'Delayed'), delay probability (%),
    and a practical suggested action for a given order dictionary.
    """
    bundle = load_model_bundle()
    pipeline = bundle["best_pipeline"]
    feature_columns = bundle["feature_columns"]

    order_qty = max(1, int(order_input.get("order_quantity", 10)))
    warehouse_stock = max(0, int(order_input.get("warehouse_stock", 50)))

    row = {
        "supplier_reliability": float(order_input.get("supplier_reliability", 0.85)),
        "order_quantity": order_qty,
        "unit_price": float(order_input.get("unit_price", 1000.0)),
        "warehouse_stock": warehouse_stock,
        "shipping_distance": float(order_input.get("shipping_distance", 300.0)),
        "planned_lead_days": max(1, int(order_input.get("planned_lead_days", 5))),
        "order_month": max(1, min(12, int(order_input.get("order_month", 6)))),
        "stock_to_order_ratio": round(warehouse_stock / order_qty, 3),
        "product_category": str(order_input.get("product_category", "Electronics")),
        "transportation_mode": str(order_input.get("transportation_mode", "Road")),
        "weather_condition": str(order_input.get("weather_condition", "Clear")),
    }

    input_df = pd.DataFrame([row])[feature_columns]
    pred_class = int(pipeline.predict(input_df)[0])
    delay_prob = float(pipeline.predict_proba(input_df)[0][1])
    delay_prob_pct = round(delay_prob * 100, 1)

    predicted_status = "Delayed" if pred_class == 1 else "On Time"

    # Build clear, domain-relevant suggested action
    suggestions = []
    if row["weather_condition"] in ("Storm", "Fog", "Rain"):
        suggestions.append(f"account for {row['weather_condition'].lower()} weather transit buffer")
    if row["supplier_reliability"] < 0.80:
        suggestions.append("contact supplier early for dispatch confirmation or consider backup supplier")
    if row["shipping_distance"] > 1000 and row["transportation_mode"] in ("Road", "Sea"):
        suggestions.append("consider switching to Air/Rail freight for urgent shipments")
    if row["stock_to_order_ratio"] < 1.0:
        suggestions.append("replenish safety stock because order quantity exceeds current stock")

    if delay_prob_pct >= 65.0:
        risk_badge = "High Risk"
        action_prefix = "High delay risk detected. Recommended action: "
    elif delay_prob_pct >= 35.0:
        risk_badge = "Moderate Risk"
        action_prefix = "Moderate delay risk. Recommended action: "
    else:
        risk_badge = "Low Risk"
        action_prefix = "Low delay risk. Recommended action: "

    if suggestions:
        suggested_action = action_prefix + "; ".join(suggestions).capitalize() + "."
    elif predicted_status == "Delayed":
        suggested_action = action_prefix + "Add a 2-3 day buffer to expected delivery date and monitor shipment closely."
    else:
        suggested_action = action_prefix + "Proceed with standard dispatch schedule and normal tracking."

    return {
        "predicted_status": predicted_status,
        "delay_probability_pct": delay_prob_pct,
        "on_time_probability_pct": round(100.0 - delay_prob_pct, 1),
        "risk_level": risk_badge,
        "model_used": bundle["best_model_name"],
        "suggested_action": suggested_action,
    }
