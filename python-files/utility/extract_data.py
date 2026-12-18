import calendar
import os
import time
from datetime import datetime

import requests
from dateutil.relativedelta import relativedelta

from utility.data_loader import upload_to_minio

# Massive's free plan allows 5 requests a minute, so wait 13 seconds between calls
REQUEST_PAUSE_SECONDS = 13
# How long to wait after a "too many requests" (429) answer, and how often to retry
RATE_LIMIT_WAIT_SECONDS = 60
MAX_RETRIES = 3


class MassiveAccessError(Exception):
    """The API key is missing, wrong, or not allowed. Retrying won't help."""


def month_range(month):
    """Does this conversion: e.g from ('2025-03-01', '2025-03-31') to '2025-03'"""
    first = datetime.strptime(month, "%Y-%m")
    last_day = calendar.monthrange(first.year, first.month)[1]
    return first.strftime("%Y-%m-%d"), first.replace(day=last_day).strftime("%Y-%m-%d")


def request_with_retry(url, params):
    """GET a URL, waiting and retrying."""
    for attempt in range(1, MAX_RETRIES + 1):
        response = requests.get(url, params=params, timeout=30)

        if response.status_code == 429:
            print(f"Too many requests - waiting {RATE_LIMIT_WAIT_SECONDS}s (attempt {attempt} of {MAX_RETRIES})")
            time.sleep(RATE_LIMIT_WAIT_SECONDS)
            continue

        if response.status_code in (401, 403):
            raise MassiveAccessError(
                f"Massive refused the request ({response.status_code}): {response.text[:200]}")

        response.raise_for_status()
        return response.json()

    raise requests.HTTPError("Still rate limited after several retries")


def fetch_month(base_url, api_key, company_name, month):
    """
    Download one month of hourly data for one company.
    """
    start, end = month_range(month)
    url = f"{base_url}/v2/aggs/ticker/{company_name}/range/1/hour/{start}/{end}"
    params = {"adjusted": "true", "sort": "asc", "limit": 50000, "apiKey": api_key}

    results = []
    while url:
        data = request_with_retry(url, params)
        status = data.get("status")
        if status not in ("OK", "DELAYED"):
            raise requests.HTTPError(f"Unexpected status {status}: {data.get('error') or data}")

        results.extend(data.get("results", []))

        # next_url already holds the query, so only the key needs adding
        url = data.get("next_url")
        params = {"apiKey": api_key}
        if url:
            time.sleep(REQUEST_PAUSE_SECONDS)

    return {"ticker": company_name, "month": month, "results": results}


# Function to get data from the api and pass to Minio
def get_data(base_url, client, bucket_name, company_name, start_date, end_date):
    """
    Download hourly data for each month between start_date and end_date, upload each month to MinIO.
    Returns a list of the months that failed.
    """
    api_key = os.getenv("MASSIVE_API_KEY")
    if not api_key:
        raise RuntimeError("MASSIVE_API_KEY is not set - check your .env file")

    # Parse dates
    start = datetime.strptime(start_date, "%Y-%m")
    end = datetime.strptime(end_date, "%Y-%m")

    if start > end:
        raise ValueError("Start date must not be after end date.")

    failed_months = []
    current = start
    while current <= end:
        current_month = current.strftime("%Y-%m")

        try:
            data = fetch_month(base_url, api_key, company_name, current_month)
        except MassiveAccessError:
            raise  # a wrong key fails every request, so stop at once
        except requests.RequestException as e:
            print(f"Request failed for {company_name} {current_month}: {e}")
            failed_months.append(current_month)
            current += relativedelta(months=1)
            time.sleep(REQUEST_PAUSE_SECONDS)
            continue

        if not data["results"]:
            if current_month == end_date:
                # Nothing traded yet this month (e.g. on the 1st, or a weekend) - not a failure
                print(f"No trading data yet for {company_name} {current_month}")
            else:
                print(f"No data for {company_name} {current_month}")
                failed_months.append(current_month)
        else:
            upload_to_minio(client, data, bucket_name, company_name, current_month)
            print(f"Saved {company_name} {current_month} ({len(data['results'])} bars)")

        current += relativedelta(months=1)
        time.sleep(REQUEST_PAUSE_SECONDS)  # stay under 5 requests a minute

    return failed_months
