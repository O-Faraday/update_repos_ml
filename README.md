# Churn model

Predicts which customers are likely to leave in the next 90 days.

Two Databricks Asset Bundles:

- `training/`: generates the customer data, builds the features, trains a
  scikit-learn model, registers it in Unity Catalog and deploys it to the
  `churn-endpoint` serving endpoint. Weekly.
- `inference/`: scores the active customers every morning by calling the
  serving endpoint, and writes the scores to `churn_predictions` for the CRM
  team.

## Deploy

```bash
cd training
databricks bundle deploy -t dev
databricks bundle run churn_training -t dev

cd ../inference
databricks bundle deploy -t dev
databricks bundle run churn_scoring -t dev
```

Train first: the scoring job needs the endpoint.

## Tables

All in `${catalog}.${schema}` (default `main.churn`):

| Table | Written by | What |
|---|---|---|
| `customers` | training / generate_data | one row per customer |
| `churn_features` | training / features | model features |
| `churn_predictions` | inference / score | daily scores |

## Tests

```bash
cd training && pip install -r requirements.txt pytest && pytest
```
