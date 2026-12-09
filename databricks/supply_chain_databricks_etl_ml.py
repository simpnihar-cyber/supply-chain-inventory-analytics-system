# Databricks notebook source
# MAGIC %md
# MAGIC # Supply Chain & Inventory Analytics System — Databricks ETL & ML Notebook
# MAGIC
# MAGIC **Student Project (BCA AI & ML)**
# MAGIC
# MAGIC This notebook performs end-to-end **PySpark Data Engineering and Machine Learning** on the simulated supply chain dataset:
# MAGIC 1. Load raw CSV data into a Spark DataFrame
# MAGIC 2. Clean missing values, duplicates, and data types
# MAGIC 3. Run Exploratory Data Analysis (EDA)
# MAGIC 4. Engineer leak-free features (`planned_lead_days`, `order_month`, `stock_to_order_ratio`)
# MAGIC 5. Train Logistic Regression and Random Forest models using PySpark MLlib
# MAGIC 6. Evaluate models (Accuracy, Precision, Recall, F1-Score, ROC-AUC)
# MAGIC 7. Generate predictions and export clean CSV tables for Power BI

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 1: Import Libraries & Configure Dataset Path
# MAGIC Upload `simulated_supply_chain_raw.csv` to a Databricks Unity Catalog Volume (e.g. `/Volumes/workspace/default/supply_chain_data/simulated_supply_chain_raw.csv`) before running on Serverless compute.

# COMMAND ----------

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, IntegerType
from pyspark.ml import Pipeline
from pyspark.ml.feature import StringIndexer, OneHotEncoder, VectorAssembler, StandardScaler
from pyspark.ml.classification import LogisticRegression, RandomForestClassifier
from pyspark.ml.evaluation import BinaryClassificationEvaluator, MulticlassClassificationEvaluator

spark = SparkSession.builder.appName("SupplyChainDeliveryDelayAnalytics").getOrCreate()

RAW_CSV_PATH = "/Volumes/workspace/default/supply_chain_data/simulated_supply_chain_raw.csv"
PROCESSED_OUTPUT_DIR = "/Volumes/workspace/default/supply_chain_data/processed"

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 2: Load Raw Dataset
# MAGIC We read the simulated CSV file with header and schema inference enabled.

# COMMAND ----------

raw_df = (
    spark.read.format("csv")
    .option("header", "true")
    .option("inferSchema", "true")
    .load(RAW_CSV_PATH)
)

print(f"Raw record count: {raw_df.count()}")
raw_df.printSchema()
display(raw_df.limit(5))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 3: Data Cleaning & Type Standardization
# MAGIC - Remove duplicate `record_id` entries
# MAGIC - Fill missing `weather_condition` with `'Clear'` and missing `warehouse_stock` with median
# MAGIC - Parse dates and enforce numeric data types

# COMMAND ----------

clean_df = raw_df.dropDuplicates(["record_id"]).dropDuplicates()

# Fill missing values
median_stock = clean_df.approxQuantile("warehouse_stock", [0.5], 0.01)[0]
clean_df = clean_df.fillna({"weather_condition": "Clear", "warehouse_stock": int(median_stock)})

# Cast numeric and date columns
clean_df = (
    clean_df
    .withColumn("order_quantity", F.col("order_quantity").cast(IntegerType()))
    .withColumn("warehouse_stock", F.col("warehouse_stock").cast(IntegerType()))
    .withColumn("unit_price", F.col("unit_price").cast(DoubleType()))
    .withColumn("shipping_distance", F.col("shipping_distance").cast(DoubleType()))
    .withColumn("supplier_reliability", F.col("supplier_reliability").cast(DoubleType()))
    .withColumn("order_date", F.to_date("order_date", "yyyy-MM-dd"))
    .withColumn("dispatch_date", F.to_date("dispatch_date", "yyyy-MM-dd"))
    .withColumn("expected_delivery_date", F.to_date("expected_delivery_date", "yyyy-MM-dd"))
    .withColumn("actual_delivery_date", F.to_date("actual_delivery_date", "yyyy-MM-dd"))
    .dropna(subset=["order_date", "dispatch_date", "expected_delivery_date", "actual_delivery_date"])
)

print(f"Cleaned record count: {clean_df.count()}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 4: Feature Engineering & Target Creation (No Data Leakage)
# MAGIC - Target `is_delayed`: `1` if `actual_delivery_date > expected_delivery_date` else `0`
# MAGIC - Features used for ML exclude `actual_delivery_date` and `delivery_delay_days` so there is no leakage.

# COMMAND ----------

feat_df = (
    clean_df
    .withColumn(
        "delivery_delay_days",
        F.greatest(F.lit(0), F.datediff(F.col("actual_delivery_date"), F.col("expected_delivery_date")))
    )
    .withColumn("is_delayed", F.when(F.col("delivery_delay_days") > 0, 1).otherwise(0))
    .withColumn("delivery_status", F.when(F.col("is_delayed") == 1, "Delayed").otherwise("On Time"))
    .withColumn("order_value", F.round(F.col("order_quantity") * F.col("unit_price"), 2))
    .withColumn(
        "planned_lead_days",
        F.greatest(F.lit(1), F.datediff(F.col("expected_delivery_date"), F.col("order_date")))
    )
    .withColumn("order_month", F.month(F.col("order_date")))
    .withColumn("order_year_month", F.date_format(F.col("order_date"), "yyyy-MM"))
    .withColumn(
        "stock_to_order_ratio",
        F.round(F.col("warehouse_stock") / F.greatest(F.col("order_quantity"), F.lit(1)), 3)
    )
)

display(feat_df.select("record_id", "supplier_id", "planned_lead_days", "weather_condition", "is_delayed").limit(10))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 5: Exploratory Data Analysis (EDA)
# MAGIC Inspect delay rates by transportation mode, weather condition, and supplier reliability.

# COMMAND ----------

print("Delivery Status Distribution:")
display(feat_df.groupBy("delivery_status").count())

print("Delay Rate by Weather Condition:")
display(
    feat_df.groupBy("weather_condition")
    .agg(
        F.count("*").alias("total_orders"),
        F.round(F.avg("is_delayed") * 100, 2).alias("delay_rate_pct")
    )
    .orderBy(F.desc("delay_rate_pct"))
)

print("Delay Rate by Transportation Mode:")
display(
    feat_df.groupBy("transportation_mode")
    .agg(
        F.count("*").alias("total_orders"),
        F.round(F.avg("is_delayed") * 100, 2).alias("delay_rate_pct"),
        F.round(F.avg("delivery_delay_days"), 2).alias("avg_delay_days")
    )
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 6: Machine Learning Pipeline (Logistic Regression vs Random Forest)
# MAGIC We encode categorical columns, scale numeric features, split 80/20, and train both classifiers.

# COMMAND ----------

categorical_cols = ["product_category", "transportation_mode", "weather_condition"]
numeric_cols = [
    "supplier_reliability", "order_quantity", "unit_price", "warehouse_stock",
    "shipping_distance", "planned_lead_days", "order_month", "stock_to_order_ratio"
]

indexers = [StringIndexer(inputCol=c, outputCol=f"{c}_idx", handleInvalid="keep") for c in categorical_cols]
encoders = [OneHotEncoder(inputCol=f"{c}_idx", outputCol=f"{c}_ohe") for c in categorical_cols]

num_assembler = VectorAssembler(inputCols=numeric_cols, outputCol="num_features_raw")
num_scaler = StandardScaler(inputCol="num_features_raw", outputCol="num_features_scaled", withMean=True, withStd=True)

final_inputs = ["num_features_scaled"] + [f"{c}_ohe" for c in categorical_cols]
feature_assembler = VectorAssembler(inputCols=final_inputs, outputCol="features")

train_df, test_df = feat_df.randomSplit([0.8, 0.2], seed=42)
print(f"Train rows: {train_df.count()}, Test rows: {test_df.count()}")

lr = LogisticRegression(featuresCol="features", labelCol="is_delayed", maxIter=100)
rf = RandomForestClassifier(featuresCol="features", labelCol="is_delayed", numTrees=150, maxDepth=10, seed=42)

lr_pipeline = Pipeline(stages=indexers + encoders + [num_assembler, num_scaler, feature_assembler, lr])
rf_pipeline = Pipeline(stages=indexers + encoders + [num_assembler, num_scaler, feature_assembler, rf])

lr_model = lr_pipeline.fit(train_df)
rf_model = rf_pipeline.fit(train_df)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 7: Model Evaluation & Comparison

# COMMAND ----------

def evaluate_spark_model(model_name, model, test_data):
    preds = model.transform(test_data)
    acc = MulticlassClassificationEvaluator(labelCol="is_delayed", metricName="accuracy").evaluate(preds)
    prec = MulticlassClassificationEvaluator(labelCol="is_delayed", metricName="weightedPrecision").evaluate(preds)
    rec = MulticlassClassificationEvaluator(labelCol="is_delayed", metricName="weightedRecall").evaluate(preds)
    f1 = MulticlassClassificationEvaluator(labelCol="is_delayed", metricName="f1").evaluate(preds)
    auc = BinaryClassificationEvaluator(labelCol="is_delayed", metricName="areaUnderROC").evaluate(preds)
    print(f"{model_name} -> Accuracy: {acc:.4f}, Precision: {prec:.4f}, Recall: {rec:.4f}, F1: {f1:.4f}, ROC-AUC: {auc:.4f}")
    return preds

lr_preds = evaluate_spark_model("Logistic Regression", lr_model, test_df)
rf_preds = evaluate_spark_model("Random Forest", rf_model, test_df)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 8: Generate Predictions & Export Processed Tables for Power BI

# COMMAND ----------

pred_export_df = (
    rf_preds
    .withColumn("predicted_status", F.when(F.col("prediction") == 1.0, "Delayed").otherwise("On Time"))
    .select(
        "record_id", "supplier_id", "product_id", "product_category",
        "transportation_mode", "weather_condition", "delivery_status", "predicted_status"
    )
)

display(pred_export_df.limit(10))

# Save processed tables as CSV for download into Power BI Desktop
feat_df.coalesce(1).write.mode("overwrite").option("header", "true").csv(f"{PROCESSED_OUTPUT_DIR}/cleaned_supply_chain")
pred_export_df.coalesce(1).write.mode("overwrite").option("header", "true").csv(f"{PROCESSED_OUTPUT_DIR}/ml_predictions")

print("Exported processed Spark outputs successfully.")
