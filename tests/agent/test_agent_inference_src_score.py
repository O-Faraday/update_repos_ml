import json

import math

import pandas as pd
import pytest


PATH = "inference/src/score.py"
WIDGETS = {"catalog": "c", "schema": "s", "endpoint_name": "test-endpoint"}


def _customers():
    return pd.DataFrame(
        {
            "customer_id": [1, 2, 3, 4],
            "email": ["a@example.com", "b@example.com", "c@example.com", "d@example.com"],
            "first_name": ["Ann", "Bob", "Cid", "Dee"],
            "last_name": ["One", "Two", "Three", "Four"],
            "plan": ["basic", "premium", "standard", "basic"],
            "monthly_fee": [10.0, 30.0, 20.0, 15.5],
            "tenure_months": [12, 24, 6, 36],
            "support_calls": [3, 0, 2, 9],
            "last_login_days": [5, 30, 31, 100],
        }
    )


class _FakeResponse:
    def __init__(self, body):
        self._body = body
        self.status_code = 200

    def json(self):
        return self._body

    def raise_for_status(self):
        return None


class _FakeRequests:
    class RequestException(Exception):
        pass

    def __init__(self, body):
        self.body = body
        self.calls = []

    def post(self, url, *args, **kwargs):
        self.calls.append((url, args, kwargs))
        return _FakeResponse(self.body)


@pytest.fixture
def code(load_code):
    return load_code(PATH, widgets=WIDGETS)


def _patch_score(monkeypatch, code, body):
    fake = _FakeRequests(body)
    g = code.score.__globals__
    monkeypatch.setitem(g, "url", "https://endpoint.example.com/serving-endpoints/test-endpoint/invocations")
    monkeypatch.setitem(g, "token", "fake-token")
    monkeypatch.setitem(g, "requests", fake)
    return fake


def test_constants():
    """Pins the batch size and the at-risk threshold."""
    pass


def test_constants_values(code):
    """BATCH is 500 and THRESHOLD is 0.5."""
    assert code.BATCH == 500
    assert code.THRESHOLD == 0.5


def test_build_features_columns_in_order(code):
    """build_features returns exactly the eight model features in training order."""
    out = code.build_features(_customers())
    assert list(out.columns) == [
        "tenure_months",
        "monthly_fee",
        "support_calls",
        "last_login_days",
        "plan_basic",
        "plan_premium",
        "calls_per_year",
        "inactive",
    ]


def test_build_features_drops_personal_columns(code):
    """build_features does not pass id, email or names to the model."""
    out = code.build_features(_customers())
    for col in ["customer_id", "email", "first_name", "last_name", "plan"]:
        assert col not in out.columns


def test_build_features_copies_raw_columns(code):
    """Raw numeric columns are copied unchanged."""
    df = _customers()
    out = code.build_features(df)
    assert out["tenure_months"].tolist() == [12, 24, 6, 36]
    assert out["monthly_fee"].tolist() == [10.0, 30.0, 20.0, 15.5]
    assert out["support_calls"].tolist() == [3, 0, 2, 9]
    assert out["last_login_days"].tolist() == [5, 30, 31, 100]


def test_build_features_plan_one_hot(code):
    """Plan is one-hot encoded for basic and premium only; other plans are all zeros."""
    out = code.build_features(_customers())
    assert out["plan_basic"].tolist() == [1, 0, 0, 1]
    assert out["plan_premium"].tolist() == [0, 1, 0, 0]


def test_build_features_calls_per_year(code):
    """calls_per_year is support_calls divided by tenure in years."""
    out = code.build_features(_customers())
    assert out["calls_per_year"].tolist() == pytest.approx([3.0, 0.0, 4.0, 3.0])


def test_build_features_inactive_strictly_over_30_days(code):
    """inactive is 1 only when last_login_days is greater than 30 (30 is still active)."""
    out = code.build_features(_customers())
    assert out["inactive"].tolist() == [0, 0, 1, 1]


def test_build_features_zero_tenure_gives_inf(code):
    """A zero tenure with calls yields an infinite calls_per_year, and 0/0 yields NaN (no error)."""
    df = _customers().iloc[:2].copy()
    df["tenure_months"] = [0, 0]
    df["support_calls"] = [4, 0]
    out = code.build_features(df)
    assert math.isinf(out["calls_per_year"].iloc[0])
    assert math.isnan(out["calls_per_year"].iloc[1])


def test_build_features_keeps_index_of_batch(code):
    """build_features keeps the index of a sliced batch."""
    df = _customers()
    df.index = [500, 501, 502, 503]
    out = code.build_features(df.iloc[1:3])
    assert out.index.tolist() == [501, 502]
    assert len(out) == 2


def test_score_returns_predictions(code, monkeypatch):
    """score returns the 'predictions' list of the endpoint response."""
    _patch_score(monkeypatch, code, {"predictions": [0.1, 0.9]})
    feats = code.build_features(_customers().iloc[:2])
    assert code.score(feats) == [0.1, 0.9]


def test_score_posts_once_to_endpoint_url(code, monkeypatch):
    """On success score makes exactly one POST to the endpoint invocations URL."""
    fake = _patch_score(monkeypatch, code, {"predictions": [0.2]})
    feats = code.build_features(_customers().iloc[:1])
    code.score(feats)
    assert len(fake.calls) == 1
    assert fake.calls[0][0] == "https://endpoint.example.com/serving-endpoints/test-endpoint/invocations"


def test_score_sends_bearer_token_and_json_header(code, monkeypatch):
    """score authenticates with a bearer token and sends JSON."""
    fake = _patch_score(monkeypatch, code, {"predictions": [0.2]})
    feats = code.build_features(_customers().iloc[:1])
    code.score(feats)
    headers = fake.calls[0][2]["headers"]
    assert headers["Authorization"] == "Bearer fake-token"
    assert headers["Content-Type"] == "application/json"


def test_score_payload_is_dataframe_split(code, monkeypatch):
    """score sends the features as a JSON 'dataframe_split' with columns, index and data."""
    fake = _patch_score(monkeypatch, code, {"predictions": [0.2, 0.3]})
    feats = code.build_features(_customers().iloc[:2])
    code.score(feats)
    payload = json.loads(fake.calls[0][2]["data"])
    assert list(payload.keys()) == ["dataframe_split"]
    split = payload["dataframe_split"]
    assert split["columns"] == list(feats.columns)
    assert split["index"] == [0, 1]
    assert len(split["data"]) == 2
    assert split["data"][0][:4] == [12, 10.0, 3, 5]
