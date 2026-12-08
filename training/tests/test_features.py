import pandas as pd

from churn.features import FEATURES, build_features


def test_build_features():
    df = pd.DataFrame({"customer_id": [1, 2], "tenure_months": [12, 24], "monthly_fee": [9.99, 39.99],
                       "support_calls": [2, 0], "last_login_days": [40, 3], "plan": ["basic", "premium"],
                       "churned": [True, False]})
    out = build_features(df)
    assert list(out.columns) == ["customer_id"] + FEATURES + ["churned"]
    assert out["plan_basic"].tolist() == [1, 0]
    assert out["inactive"].tolist() == [1, 0]
