import json
from types import SimpleNamespace

from utility.data_loader import load_data


class FakeResponse:
    def __init__(self, payload):
        self.body = json.dumps(payload).encode("utf-8")

    def read(self):
        return self.body

    def close(self):
        pass

    def release_conn(self):
        pass


class FakeMinio:
    """Behaves like the MinIO client for list_objects and get_object."""
    def __init__(self, files):
        self.files = files  # {object_name: payload}

    def list_objects(self, bucket_name, recursive=True):
        return [SimpleNamespace(object_name=name) for name in self.files]

    def get_object(self, bucket_name, object_name):
        return FakeResponse(self.files[object_name])


def month_payload(symbol, bars):
    return {"Meta Data": {"2. Symbol": symbol}, "Time Series (60min)": bars}


BAR = {"1. open": "161.5000", "2. high": "162.0000", "3. low": "161.0000",
       "4. close": "161.8000", "5. volume": "12345"}


def test_columns_are_converted_to_real_types():
    client = FakeMinio({"IBM/2024-01.json": month_payload("IBM", {"2024-01-02 10:00:00": BAR})})
    df = load_data(client, "bucket")

    assert str(df["date"].dtype).startswith("datetime64")
    assert df["close_price"].dtype == "float64"
    assert str(df["volume"].dtype) == "Int64"
    assert df.loc[0, "close_price"] == 161.8
    assert df.loc[0, "company"] == "IBM"


def test_error_responses_are_skipped():
    client = FakeMinio({
        "IBM/2024-01.json": month_payload("IBM", {"2024-01-02 10:00:00": BAR}),
        "IBM/2024-02.json": {"Information": "rate limit reached"},
    })
    assert len(load_data(client, "bucket")) == 1


def test_duplicate_hours_are_removed():
    same_month = month_payload("IBM", {"2024-01-02 10:00:00": BAR})
    client = FakeMinio({"IBM/2024-01.json": same_month, "IBM/2024-01-copy.json": same_month})
    assert len(load_data(client, "bucket")) == 1


def test_rows_without_a_close_price_are_dropped():
    bad_bar = dict(BAR, **{"4. close": "not a number"})
    client = FakeMinio({"IBM/2024-01.json": month_payload("IBM", {
        "2024-01-02 10:00:00": BAR,
        "2024-01-02 11:00:00": bad_bar,
    })})
    df = load_data(client, "bucket")
    assert len(df) == 1


def test_empty_bucket_returns_empty_dataframe():
    assert load_data(FakeMinio({}), "bucket").empty
