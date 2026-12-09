"""
Configuration settings for the Supply Chain & Inventory Analytics System.
Uses SQLite for local storage and Joblib for the trained ML delivery delay model.
"""
import os
import secrets

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Use environment SECRET_KEY when provided; otherwise generate a cryptographically random runtime key
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    TEMPLATES_AUTO_RELOAD = True
    DATABASE_PATH = os.path.join(BASE_DIR, "database", "supply_chain.db")
    SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")

    RAW_DATASET_PATH = os.path.join(BASE_DIR, "data", "raw", "simulated_supply_chain_raw.csv")
    PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
    CLEANED_DATASET_PATH = os.path.join(PROCESSED_DIR, "cleaned_supply_chain.csv")

    MODEL_PATH = os.path.join(BASE_DIR, "ml", "delivery_delay_model.joblib")
    METRICS_PATH = os.path.join(BASE_DIR, "ml", "model_metrics.json")

    ROWS_PER_PAGE = 25
