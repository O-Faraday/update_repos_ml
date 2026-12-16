# Databricks notebook source
dbutils.widgets.text("catalog", "main")
dbutils.widgets.text("schema", "churn")
catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")

# COMMAND ----------

from datetime import datetime

from churn.features import build_features

customers = spark.table(f"{catalog}.{schema}.customers").toPandas()
features = build_features(customers)
snapshot_date = datetime.now().strftime("%Y-%m-%d")
features["snapshot_date"] = snapshot_date

# COMMAND ----------

# Replace only this run's snapshot_date so a rerun on the same day does not duplicate rows
spark.createDataFrame(features).write.mode("overwrite").option("replaceWhere", f"snapshot_date = '{snapshot_date}'").saveAsTable(f"{catalog}.{schema}.churn_features")
display(features.head(20))
