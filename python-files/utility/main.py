from datetime import datetime
from dateutil.relativedelta import relativedelta
from utility.auxiliary import get_current_file, set_up_minio
from utility.extract_data import get_data

# Main function that combines all the steps
def get_stock_data(company_list, connection_str, access_key, secret_key, bucket_name, start_date, end_date):
    base_url = 'https://www.alphavantage.co/query'
    
    # Parse dates
    start = datetime.strptime(start_date, "%Y-%m")
    end = datetime.strptime(end_date, "%Y-%m")
    
    # Create a MinIO connection
    client = set_up_minio(connection_str, access_key, secret_key, bucket_name)

    all_failed = {}

    for company_name in company_list:
        min_date, max_date = get_current_file(client, bucket_name, company_name)
        failed = []
        
        if min_date and max_date:

            # Convert tuples like (2023, 4) to datetime
            min_date_obj = datetime(min_date[0], min_date[1], 1) - relativedelta(months=1) # Exclude existing min file
            max_date_obj = datetime(max_date[0], max_date[1], 1)

            # Determine gaps before or after existing data
            if min_date_obj >= start:
                failed += get_data(base_url, client, bucket_name, company_name,
                                   start_date, min_date_obj.strftime("%Y-%m"))

            if max_date_obj <= end:
                failed += get_data(base_url, client, bucket_name, company_name,
                                   max_date_obj.strftime("%Y-%m"), end_date)
        else:
            failed += get_data(base_url, client, bucket_name, company_name, start_date, end_date)

        if failed:
            all_failed[company_name] = failed

    # Fail loudly at the end, so Airflow marks the task red
    if all_failed:
        raise RuntimeError(f"Some months were not loaded: {all_failed}")