import json
from types import SimpleNamespace

import pandas as pd

from utility.data_loader import load_data, upload_to_minio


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


def ms(new_york_time):
    """New York clock time -> Unix milliseconds in UTC, the way Massive sends it."""
    return int(pd.Timestamp(new_york_time, tz="America/New_York").timestamp() * 1000)


def bar(new_york_time, close=161.8, volume=12345.0):
    return {"o": 161.5, "h": 162.0, "l": 161.0, "c": close, "v": volume, "vw": 161.7, "n": 950,
            "t": ms(new_york_time)}


def month_payload(symbol, bars):
    return {"ticker": symbol, "month": "2024-01", "results": bars}


def test_columns_are_converted_to_real_types():
    client = FakeMinio({"IBM/2024-01.json": month_payload("IBM", [bar("2024-01-02 10:00")])})
    df = load_data(client, "bucket")

    assert list(df.columns) == ["company", "date", "open_price", "high_price",
                                "low_price", "close_price", "volume"]
    assert str(df["date"].dtype).startswith("datetime64")
    assert df["close_price"].dtype == "float64"
    assert str(df["volume"].dtype) == "Int64"
    assert df.loc[0, "close_price"] == 161.8
    assert df.loc[0, "company"] == "IBM"


def test_times_are_converted_to_new_york_time_in_winter_and_summer():
    # Winter: New York is UTC-5. Summer: UTC-4. Both bars should read 10:00.
    client = FakeMinio({"AAPL/2024-01.json": month_payload("AAPL", [
        bar("2024-01-02 10:00"),
        bar("2024-07-01 10:00"),
    ])})
    df = load_data(client, "bucket")

    assert list(df["date"]) == [pd.Timestamp("2024-01-02 10:00"), pd.Timestamp("2024-07-01 10:00")]


def test_only_regular_trading_hours_are_kept():
    client = FakeMinio({"AAPL/2024-01.json": month_payload("AAPL", [
        bar("2024-01-02 04:00"),   # pre-market
        bar("2024-01-02 08:00"),   # pre-market
        bar("2024-01-02 09:00"),   # kept: includes the 09:30 open
        bar("2024-01-02 15:00"),   # kept: last regular hour
        bar("2024-01-02 16:00"),   # after-hours
        bar("2024-01-02 19:00"),   # after-hours
    ])})
    df = load_data(client, "bucket")

    assert list(df["date"].dt.hour) == [9, 15]


def test_volume_is_rounded_to_whole_shares():
    client = FakeMinio({"IBM/2024-01.json": month_payload("IBM", [bar("2024-01-02 10:00", volume=1234.6)])})
    assert load_data(client, "bucket").loc[0, "volume"] == 1235


def test_empty_and_error_files_are_skipped():
    client = FakeMinio({
        "IBM/2024-01.json": month_payload("IBM", [bar("2024-01-02 10:00")]),
        "IBM/2024-02.json": month_payload("IBM", []),
        "IBM/2024-03.json": {"status": "ERROR", "error": "Unknown API Key"},
    })
    assert len(load_data(client, "bucket")) == 1


def test_duplicate_hours_are_removed():
    same_month = month_payload("IBM", [bar("2024-01-02 10:00")])
    client = FakeMinio({"IBM/2024-01.json": same_month, "IBM/2024-01-copy.json": same_month})
    assert len(load_data(client, "bucket")) == 1


def test_rows_without_a_close_price_are_dropped():
    client = FakeMinio({"IBM/2024-01.json": month_payload("IBM", [
        bar("2024-01-02 10:00"),
        bar("2024-01-02 11:00", close=None),
    ])})
    assert len(load_data(client, "bucket")) == 1


def test_empty_bucket_returns_empty_dataframe():
    assert load_data(FakeMinio({}), "bucket").empty


def test_upload_saves_each_month_under_its_own_name():
    saved = []

    class FakeUploadClient:
        def put_object(self, bucket_name, object_name, data, length, content_type):
            saved.append((bucket_name, object_name))

    upload_to_minio(FakeUploadClient(), {"a": 1}, "stock-rawdata", "AAPL", "2023-01")
    upload_to_minio(FakeUploadClient(), {"a": 1}, "stock-rawdata", "IBM", "2023-02")

    assert saved == [("stock-rawdata", "AAPL/2023-01.json"),
                     ("stock-rawdata", "IBM/2023-02.json")]
