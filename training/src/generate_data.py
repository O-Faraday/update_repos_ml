# Databricks notebook source
# MAGIC %md
# MAGIC # Customer data
# MAGIC Builds the customer table the model trains on. Until the CRM export is ready we generate it.

# COMMAND ----------

dbutils.widgets.text("catalog", "main")
dbutils.widgets.text("schema", "churn")
catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")

# COMMAND ----------

import numpy as np
import pandas as pd

N = 1000
rng = np.random.default_rng(42)

first_names = ["Alice", "Bruno", "Chloe", "David", "Emma", "Farid", "Gabriel", "Hugo", "Ines", "Jules", "Lea", "Louis"]
last_names = ["Martin", "Bernard", "Dubois", "Thomas", "Robert", "Richard", "Petit", "Durand", "Leroy", "Moreau"]

customer_id = np.arange(1, N + 1)
first = rng.choice(first_names, N)
last = rng.choice(last_names, N)
# SYNTHETIC ONLY: fake names and emails on the reserved example.com domain (RFC 2606). Do not reuse this pattern for real CRM data.
email = [f"{f.lower()}.{l.lower()}{i}@example.com" for f, l, i in zip(first, last, customer_id)]
tenure_months = rng.integers(1, 120, N)
plan = rng.choice(["basic", "standard", "premium"], N, p=[0.5, 0.35, 0.15])
monthly_fee = np.where(plan == "basic", 9.99, np.where(plan == "standard", 19.99, 39.99))
support_calls = rng.poisson(1.5, N)
last_login_days = rng.exponential(10, N).astype(int)
country = rng.choice(["FR", "BE", "CH", "LU"], N, p=[0.7, 0.15, 0.1, 0.05])

# churn depends on a few things, plus noise
logit = -2 + 0.35 * support_calls + 0.05 * last_login_days - 0.02 * tenure_months + (plan == "basic") * 0.5
churned = rng.random(N) < 1 / (1 + np.exp(-logit))

pdf = pd.DataFrame({
    "customer_id": customer_id,
    "first_name": first,
    "last_name": last,
    "email": email,
    "country": country,
    "plan": plan,
    "monthly_fee": monthly_fee,
    "tenure_months": tenure_months,
    "support_calls": support_calls,
    "last_login_days": last_login_days,
    "churned": churned,
})

# COMMAND ----------

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{schema}")
spark.createDataFrame(pdf).write.mode("overwrite").saveAsTable(f"{catalog}.{schema}.customers")
print(f"{len(pdf)} customers written")