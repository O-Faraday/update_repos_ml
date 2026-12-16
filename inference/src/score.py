# Databricks notebook source
# MAGIC %md
# MAGIC # Daily churn scoring
# MAGIC Scores every active customer with the model behind the serving endpoint. The CRM team reads
# MAGIC `churn_predictions` every morning.

# COMMAND ----------

# MAGIC %pip install requests==2.31.0

# COMMAND ----------

dbutils.widgets.text("catalog", "main")
dbutils.widgets.text("schema", "churn")
dbutils.widgets.text("endpoint_name", "churn-endpoint")
catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
endpoint_name = dbutils.widgets.get("endpoint_name")

# COMMAND ----------

import json
import time
from datetime import datetime

import pandas as pd
import requests

ctx = dbutils.notebook.entry_point.getDbutils().notebook().getContext()
host = ctx.apiUrl().get()
token = ctx.apiToken().get()
url = f"{host}/serving-endpoints/{endpoint_name}/invocations"

BATCH = 500
THRESHOLD = 0.5

# COMMAND ----------

# Same features as training (copied from training/src/churn/features.py)
def build_features(df):
    out = pd.DataFrame()
    out["tenure_months"] = df["tenure_months"]
    out["monthly_fee"] = df["monthly_fee"]
    out["support_calls"] = df["support_calls"]
    out["last_login_days"] = df["last_login_days"]
    out["plan_basic"] = (df["plan"] == "basic").astype(int)
    out["plan_premium"] = (df["plan"] == "premium").astype(int)
    out["calls_per_year"] = df["support_calls"] / (df["tenure_months"] / 12)
    out["inactive"] = (df["last_login_days"] > 30).astype(int)
    return out


def score(features):
    payload = {"dataframe_split": features.to_dict(orient="split")}
    r = requests.post(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                      data=json.dumps(payload), timeout=60)
    r.raise_for_status()
    return r.json()["predictions"]

# COMMAND ----------

customers = spark.sql(f"""
    SELECT customer_id, email, first_name, last_name, plan, monthly_fee, tenure_months, support_calls, last_login_days
    FROM {catalog}.{schema}.customers
    WHERE churned = false
""").toPandas()

predictions = []
for start in range(0, len(customers), BATCH):
    batch = customers.iloc[start:start + BATCH]
    for attempt in range(3):
        try:
            predictions += score(build_features(batch))
            break
        except requests.RequestException:
            if attempt == 2:
                raise  # endpoint still failing after 3 tries: fail the task
            time.sleep(5 * 2 ** attempt)

customers["churn_prediction"] = predictions
customers["at_risk"] = customers["churn_prediction"] >= THRESHOLD
customers["scored_at"] = datetime.now()

# COMMAND ----------

spark.createDataFrame(customers).write.mode("append").option("mergeSchema", "true") \
    .saveAsTable(f"{catalog}.{schema}.churn_predictions")
print(f"{len(customers)} customers scored, {int(customers['at_risk'].sum())} at risk")
