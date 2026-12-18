import pytest
import requests

from utility import extract_data
from utility.extract_data import MassiveAccessError, fetch_month, get_data, month_range

BASE = "https://api.massive.com"


class FakeHTTPResponse:
    def __init__(self, status_code, payload=None, text=""):
        self.status_code = status_code
        self.payload = payload or {}
        self.text = text

    def json(self):
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


@pytest.fixture
def api(monkeypatch):
    """Fake Massive: answers are queued in api.answers; every call is recorded in api.calls."""
    state = type("Api", (), {})()
    state.calls, state.answers = [], []

    def fake_get(url, params, timeout):
        state.calls.append((url, dict(params)))
        return state.answers.pop(0)

    monkeypatch.setattr(extract_data.requests, "get", fake_get)
    monkeypatch.setattr(extract_data.time, "sleep", lambda seconds: None)
    monkeypatch.setenv("MASSIVE_API_KEY", "test-key")
    return state


def ok(results, next_url=None):
    payload = {"status": "OK", "results": results}
    if next_url:
        payload["next_url"] = next_url
    return FakeHTTPResponse(200, payload)


BAR = {"o": 1, "h": 1, "l": 1, "c": 1, "v": 1, "t": 1704207600000}


def test_month_range_handles_month_ends_and_leap_years():
    assert month_range("2024-02") == ("2024-02-01", "2024-02-29")
    assert month_range("2025-12") == ("2025-12-01", "2025-12-31")


def test_fetch_month_asks_for_hourly_bars_for_the_whole_month(api):
    api.answers = [ok([BAR])]
    data = fetch_month(BASE, "test-key", "AAPL", "2025-03")

    url, params = api.calls[0]
    assert url == f"{BASE}/v2/aggs/ticker/AAPL/range/1/hour/2025-03-01/2025-03-31"
    assert params["apiKey"] == "test-key" and params["adjusted"] == "true"
    assert data == {"ticker": "AAPL", "month": "2025-03", "results": [BAR]}


def test_fetch_month_follows_next_url_pages(api):
    api.answers = [ok([BAR], next_url=f"{BASE}/v2/aggs/page2"), ok([BAR, BAR])]
    data = fetch_month(BASE, "test-key", "AAPL", "2025-03")

    assert len(data["results"]) == 3
    assert api.calls[1] == (f"{BASE}/v2/aggs/page2", {"apiKey": "test-key"})


def test_too_many_requests_is_retried(api):
    api.answers = [FakeHTTPResponse(429), ok([BAR])]
    data = fetch_month(BASE, "test-key", "AAPL", "2025-03")

    assert len(api.calls) == 2 and data["results"] == [BAR]


def test_wrong_key_stops_the_whole_run(api):
    api.answers = [FakeHTTPResponse(403, text="Unknown API Key")]
    with pytest.raises(MassiveAccessError):
        get_data(BASE, None, "bucket", "AAPL", "2025-01", "2025-03")
    assert len(api.calls) == 1  # stopped after the first refusal


def test_empty_months_are_reported_and_not_uploaded(api, monkeypatch):
    uploads = []
    monkeypatch.setattr(extract_data, "upload_to_minio", lambda c, d, b, co, m: uploads.append(m))
    api.answers = [ok([BAR]), ok([]), ok([BAR])]

    failed = get_data(BASE, None, "bucket", "AAPL", "2025-01", "2025-03")

    assert failed == ["2025-02"]
    assert uploads == ["2025-01", "2025-03"]


def test_missing_key_stops_before_any_request(api, monkeypatch):
    monkeypatch.delenv("MASSIVE_API_KEY")
    with pytest.raises(RuntimeError, match="MASSIVE_API_KEY"):
        get_data(BASE, None, "bucket", "AAPL", "2025-01", "2025-03")
    assert api.calls == []
