# Databricks notebook source
dbutils.widgets.text("catalog", "main")
dbutils.widgets.text("schema", "churn")
catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")

# COMMAND ----------

summary = spark.sql(f"""
    SELECT date(scored_at) AS day, plan, count(*) AS customers, sum(cast(at_risk AS int)) AS at_risk,
           round(avg(churn_prediction), 3) AS avg_score
    FROM {catalog}.{schema}.churn_predictions
    GROUP BY date(scored_at), plan
    ORDER BY day DESC, plan
""")
display(summary)
summary.write.mode("overwrite").saveAsTable(f"{catalog}.{schema}.churn_daily_summary")
