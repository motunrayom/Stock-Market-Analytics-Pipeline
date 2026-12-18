import os
from datetime import datetime

from dateutil.relativedelta import relativedelta

from utility.main import get_stock_data

if __name__ == "__main__":
    company_list = ['AAPL', 'IBM', 'MSFT']

    connection_str = os.getenv("MINIO_CONNECTION_STRING")
    access_key = os.getenv("MINIO_ROOT_USER")
    secret_key = os.getenv("MINIO_ROOT_PASSWORD")

    bucket_name = "stock-rawdata"

    # Massive's free plan keeps 2 years of history. Start at the first full month
    today = datetime.now()
    start_date = (today - relativedelta(months=23)).strftime("%Y-%m")
    end_date = today.strftime("%Y-%m")

    get_stock_data(company_list, connection_str, access_key, secret_key, bucket_name, start_date, end_date)
