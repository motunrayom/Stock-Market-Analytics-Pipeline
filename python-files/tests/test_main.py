import pytest

from utility import main


@pytest.fixture
def calls(monkeypatch):
    """Replace MinIO and the API with fakes, and record every get_data call."""
    recorded = []

    def fake_get_data(base_url, client, bucket, company, start, end):
        recorded.append((company, start, end))
        return []  # pretend every month succeeded

    monkeypatch.setattr(main, "get_data", fake_get_data)
    monkeypatch.setattr(main, "set_up_minio", lambda *args: None)
    return recorded


def use_existing_files(monkeypatch, min_date, max_date):
    monkeypatch.setattr(main, "get_current_file", lambda *args: (min_date, max_date))


def run(start="2023-01", end="2024-06"):
    main.get_stock_data(["IBM"], "conn", "key", "secret", "bucket", start, end)


def test_empty_bucket_fetches_full_range(monkeypatch, calls):
    use_existing_files(monkeypatch, [], [])
    run()
    assert calls == [("IBM", "2023-01", "2024-06")]


def test_missing_first_month_is_fetched(monkeypatch, calls):
    # Files start in February, so January 2023 must still be downloaded (bug 4)
    use_existing_files(monkeypatch, (2023, 2), (2024, 6))
    run()
    assert ("IBM", "2023-01", "2023-01") in calls


def test_latest_month_is_refreshed(monkeypatch, calls):
    # Data is complete up to the current month: that month is fetched again
    use_existing_files(monkeypatch, (2023, 1), (2024, 6))
    run()
    assert calls == [("IBM", "2024-06", "2024-06")]


def test_gap_after_existing_data(monkeypatch, calls):
    use_existing_files(monkeypatch, (2023, 1), (2024, 3))
    run()
    assert calls == [("IBM", "2024-03", "2024-06")]


def test_failed_months_raise_error(monkeypatch):
    monkeypatch.setattr(main, "set_up_minio", lambda *args: None)
    monkeypatch.setattr(main, "get_current_file", lambda *args: ([], []))
    monkeypatch.setattr(main, "get_data", lambda *args: ["2023-05"])
    with pytest.raises(RuntimeError, match="2023-05"):
        run()
