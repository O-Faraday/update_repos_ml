# Databricks notebook source
# MAGIC %pip install scikit-learn==1.3.2 pandas==2.0.3 mlflow==2.9.2

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

dbutils.widgets.text("catalog", "main")
dbutils.widgets.text("schema", "churn")
catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")

# COMMAND ----------

import mlflow
import pandas as pd
from mlflow.models.signature import infer_signature
from mlflow.tracking import MlflowClient
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import train_test_split

from churn.features import FEATURES

mlflow.set_registry_uri("databricks-uc")
mlflow.set_experiment("/Shared/churn")
model_name = f"{catalog}.{schema}.churn_model"

# COMMAND ----------

df = spark.table(f"{catalog}.{schema}.churn_features").toPandas()
X = df[FEATURES]
y = df["churned"]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)

# COMMAND ----------

with mlflow.start_run() as run:
    model = RandomForestClassifier(n_estimators=200, max_depth=8)
    model.fit(X_train, y_train)
    proba = model.predict_proba(X_test)[:, 1]
    auc = roc_auc_score(y_test, proba)
    f1 = f1_score(y_test, proba > 0.5)
    mlflow.log_params({"n_estimators": 200, "max_depth": 8})
    mlflow.log_metrics({"auc": auc, "f1": f1})
    mlflow.sklearn.log_model(model, "model", signature=infer_signature(X_train, model.predict(X_train)),
                             input_example=X_train.head(5))
    print(f"auc={auc:.3f} f1={f1:.3f}")

# COMMAND ----------

version = mlflow.register_model(f"runs:/{run.info.run_id}/model", model_name)
MlflowClient().set_registered_model_alias(model_name, "champion", version.version)
print(f"{model_name} version {version.version} is now champion")
