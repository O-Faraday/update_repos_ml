# Databricks notebook source
# MAGIC %pip install pandas==2.0.3

# COMMAND ----------

dbutils.widgets.text("catalog", "main")
dbutils.widgets.text("schema", "churn")
catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")

# COMMAND ----------

from datetime import datetime

from churn.features import build_features

customers = spark.table(f"{catalog}.{schema}.customers").toPandas()
features = build_features(customers)
features["snapshot_date"] = datetime.now().strftime("%Y-%m-%d")

# COMMAND ----------

spark.createDataFrame(features).write.mode("append").saveAsTable(f"{catalog}.{schema}.churn_features")
display(features.head(20))
