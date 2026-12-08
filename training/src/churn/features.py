"""Feature engineering shared by training and scoring."""

import pandas as pd

FEATURES = ["tenure_months", "monthly_fee", "support_calls", "last_login_days", "plan_basic", "plan_premium",
            "calls_per_year", "inactive"]


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame()
    out["customer_id"] = df["customer_id"]
    out["tenure_months"] = df["tenure_months"]
    out["monthly_fee"] = df["monthly_fee"]
    out["support_calls"] = df["support_calls"]
    out["last_login_days"] = df["last_login_days"]
    out["plan_basic"] = (df["plan"] == "basic").astype(int)
    out["plan_premium"] = (df["plan"] == "premium").astype(int)
    out["calls_per_year"] = df["support_calls"] / (df["tenure_months"] / 12)
    out["inactive"] = (df["last_login_days"] > 30).astype(int)
    if "churned" in df.columns:
        out["churned"] = df["churned"].astype(int)
    return out
