# Databricks notebook source
# MAGIC %pip install databricks-sdk==0.30.0

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

dbutils.widgets.text("catalog", "main")
dbutils.widgets.text("schema", "churn")
dbutils.widgets.text("endpoint_name", "churn-endpoint")
catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
endpoint_name = dbutils.widgets.get("endpoint_name")

# COMMAND ----------

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.serving import EndpointCoreConfigInput, ServedModelInput, ServedModelInputWorkloadSize
from mlflow.tracking import MlflowClient

model_name = f"{catalog}.{schema}.churn_model"
version = MlflowClient(registry_uri="databricks-uc").get_model_version_by_alias(model_name, "champion").version

w = WorkspaceClient()
served = [ServedModelInput(model_name=model_name, model_version=version, workload_size=ServedModelInputWorkloadSize.SMALL,
                           scale_to_zero_enabled=True)]

# COMMAND ----------

existing = [e.name for e in w.serving_endpoints.list()]
if endpoint_name in existing:
    w.serving_endpoints.update_config_and_wait(endpoint_name, served_models=served)
else:
    w.serving_endpoints.create_and_wait(endpoint_name, config=EndpointCoreConfigInput(served_models=served))
print(f"{endpoint_name} serves {model_name} v{version}")
