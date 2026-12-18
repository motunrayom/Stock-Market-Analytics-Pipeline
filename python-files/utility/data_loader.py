import io
import json
import pandas as pd

# Function to upload the json data to a minio bucket
def upload_to_minio(client,data,bucket_name,company_name, current_month):

    # Convert to bytes
    data_bytes = io.BytesIO(json.dumps(data, indent=2).encode("utf-8"))

    object_path = f"{company_name}/{current_month}.json"
    
    # Upload to MinIO
    client.put_object(
        bucket_name,
        object_path,
        data_bytes,
        length=len(data_bytes.getvalue()),
        content_type="application/json"
    )

REGULAR_SESSION_HOURS = range(9, 16)
MARKET_TIMEZONE = "America/New_York"


# Function to load data from minio and convert to dataframe, with some transformations
def load_data(client, bucket_name):
    data_list = []

    # List all files in the bucket
    objects = client.list_objects(bucket_name, recursive=True)

    for obj in objects:
        obj_data = client.get_object(bucket_name, obj.object_name)
        file_content = obj_data.read() 

        # Convert to dict
        json_data = json.loads(file_content.decode("utf-8"))

        # Massive format
        if json_data.get("ticker") and json_data.get("results"):
            df = pd.DataFrame(json_data["results"])
            df["company"] = json_data["ticker"]
            data_list.append(df)

    if not data_list:
        return pd.DataFrame()  # Return empty DF if nothing was loaded

    result_df = pd.concat(data_list, ignore_index=True)
    result_df.rename(columns={
        't': 'date',
        'o': 'open_price',
        'h': 'high_price',
        'l': 'low_price',
        'c': 'close_price',
        'v': 'volume'
    }, inplace=True)

    # Massive gives the date in milliseconds, in UTC.
    # Convert to US time
    result_df['date'] = (pd.to_datetime(result_df['date'], unit='ms', utc=True, errors='coerce')
                           .dt.tz_convert(MARKET_TIMEZONE)
                           .dt.tz_localize(None))

    # Convert to actual data types
    price_cols = ['open_price', 'high_price', 'low_price', 'close_price']
    result_df[price_cols] = result_df[price_cols].apply(pd.to_numeric, errors='coerce').astype('float64')
    result_df['volume'] = pd.to_numeric(result_df['volume'], errors='coerce').round().astype('Int64')

    # Remove unusable rows and duplicates, and report how many
    before = len(result_df)
    result_df = result_df.dropna(subset=['date', 'close_price'])
    result_df = result_df.drop_duplicates(subset=['company', 'date'])
    removed = before - len(result_df)

    if removed:
        print(f"Removed {removed} unusable or duplicate rows")

    # Keep regular trading hours only (pre-market and after-hours are dropped)
    result_df = result_df[result_df['date'].dt.hour.isin(REGULAR_SESSION_HOURS)]

    return result_df[['company', 'date', *price_cols, 'volume']].reset_index(drop=True)
