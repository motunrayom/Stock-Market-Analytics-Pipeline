from dateutil.relativedelta import relativedelta
import requests
import os
import time
from datetime import datetime
from utility.data_loader import upload_to_minio

# Function to get data from the api and pass to Minio
def get_data(base_url, client, bucket_name, company_name, start_date, end_date):
    """
    Download data in 'YYYY-MM' format for each month between start_date and end_date (inclusive),
    and upload to MinIO. Returns a list of the months that failed.
    """
    api_key = os.getenv("ALPHA_VANTAGE_API_KEY")
    if not api_key:
        raise RuntimeError("ALPHA_VANTAGE_API_KEY is not set - check your .env file")
    
    # Parse dates
    start = datetime.strptime(start_date, "%Y-%m")
    end = datetime.strptime(end_date, "%Y-%m")
        
    if start > end:
        raise ValueError("Start date must not be after end date.")
    failed_months = []
    current = start
    while current <= end:
        current_month = current.strftime("%Y-%m")
        params = {
            'outputsize': 'full',
            'extended_hours': 'false',
            'apikey': api_key,
            'interval': '60min',
            'function': 'TIME_SERIES_INTRADAY',
            'symbol': company_name,
            'month': current_month
        }

        try:
            response = requests.get(base_url, params=params, timeout=30)
            response.raise_for_status()  # Raise an error for bad responses
            data = response.json()
            
        except requests.RequestException as e:
            print(f"Request failed for {company_name} {current_month}: {e}")
            failed_months.append(current_month)
            current += relativedelta(months=1)
            time.sleep(15)
            continue

        if "Time Series (60min)" not in data:
            message = (data.get("Error Message")
                       or data.get("Information")
                       or data.get("Note")
                       or str(data))
            print(f"No data for {company_name} {current_month}: {message}")
            failed_months.append(current_month)

            if "rate limit" in message.lower() or "per day" in message.lower():
                print("Daily API limit reached - stopping. The next run will continue from here.")
                break

            current += relativedelta(months=1)
            time.sleep(15)
            continue

        upload_to_minio(client, data, bucket_name, company_name, current_month)
        print(f"Saved {company_name} {current_month}")

        current += relativedelta(months=1)
        time.sleep(15)  # space out calls so the free tier doesn't reject bursts

    return failed_months