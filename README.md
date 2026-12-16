# Building an End-to-End Data Pipeline for Stock Price Analysis

This project is an end-to-end data engineering and analytics pipeline that collects stock market data from a public API, cleans and transforms it, stores it in a PostgreSQL database, and visualizes insights using Power BI.

## Objective

- Collect hourly stock market data for **IBM**, **Microsoft**, and **Apple** from **January 2023 to the present day**
- Analyze market trends
- Perform comparative analysis between the three companies
- Automate the entire data pipeline

## Data Source

- **API**: [Alpha Vantage](https://www.alphavantage.co)

## End to End Stock price Data Engineering Pipeline

<img src="data_architecture.png"
     alt="Pipeline architecture: Alpha Vantage API to MinIO, PostgreSQL and Power BI, orchestrated by Airflow in Docker"
     width="800">


## Key Features
**API Integration**: Retrieves historical stock data from the Alpha Vantage public API.

**Object Storage**: Stores raw data in MinIO (S3-compatible object storage).

**Data Transformation**: Cleans, curates, and transforms data into a structured format.

**Database Storage**: Loads processed data into a PostgreSQL database.

**Visualization**: Creates interactive dashboards in Power BI to track market trends.

**Containerization**: Runs each service (MinIO, PostgreSQL, Airflow, Python) in its own Docker container.

**Orchestration**: Automates the entire workflow using Apache Airflow.

## Tech Stack
|Tool            | Purpose|
| ------         | -------|
| Python         | For data extraction, cleaning, and transformation|
| PostgreSQL     | To store processed data|
| MinIO          |For storing raw data in object format |
| Docker         |  To containerize and simplify deployment|
| Apache Airflow   |For orchestrating and scheduling pipeline tasks|
|Power BI        | For visualizing market trends|
|GitHub            | For version control and collaboration |



### 🚀 How to Set Up & Run the Project

---

#### **1. Clone the GitHub Repository**
First, you'll need to clone the repository to your local machine using Git. Open your terminal and run the following command:

```bash
git clone https://github.com/motunrayom/Stock-Market-Analytics-Pipeline.git
cd Stock-Market-Analytics-pipeline
```

---
#### **2. Create a .env file**

Copy the `.env.example` template, then fill in your own values. Get a free API key at [alphavantage.co](https://www.alphavantage.co/support/#api-key).

```bash
copy .env.example .env
```

The password in `AIRFLOW__DATABASE__SQL_ALCHEMY_CONN` must match with `POSTGRES_PASSWORD`.

---
#### **3. Run Docker Compose to Set Up the Required Services**

```bash
# creates the MinIO, Postgres, Airflow and Python services
docker compose up --build -d
```

Airflow runs in `standalone` mode, so it sets up its database and starts the webserver and scheduler by itself. Once the containers are running:

| Service | Address | Login |
|---|---|---|
| Airflow | http://localhost:8080 | `_AIRFLOW_WWW_USER_USERNAME` / `_AIRFLOW_WWW_USER_PASSWORD` |
| MinIO console | http://localhost:9001 | `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` |
| PostgreSQL | localhost:5433, database `mydb` | `POSTGRES_USER` / `POSTGRES_PASSWORD` |

---

#### **4. Running the Pipeline**
Once your environment is set up, the pipeline has been scheduled to run every day at 8:00 UTC. You can run the entire pipeline manually using Apache Airflow webserver `http://localhost:8080/` or manually through Python scripts.

To manually run the data extraction and loading, you can execute:

```bash
docker exec -it pythonapp python extract_rawdata.py  # extract data from Alpha Vantage and store in MinIO
docker exec -it pythonapp python load_refine_data.py  # transform the data and Load into PostgreSQL
```

If you prefer to use Airflow webserver, trigger the appropriate DAG from the Airflow UI to automate the process.
The name of the dag is `python_task_dag`


#### **5. Visualizing the Data**
Once the data is loaded into PostgreSQL, you can use **Power BI** or other visualization tools to create interactive dashboards. 

1. In Power BI Desktop, choose **Get Data → PostgreSQL database**.
2. Server: `localhost:5433` (port 5433, not the default 5432) · Database: `mydb`
3. Sign in with **Database** credentials: your `POSTGRES_USER` and `POSTGRES_PASSWORD`.
4. Select the `stock_data` table and click **Load**.

> Times in `date` are US Eastern (New York market hours), as provided by Alpha Vantage.

---

#### **6. Troubleshooting**
- **View a service's logs:** `docker logs <container>`, where the container is `airflow`, `minio`, `mypostgres` or `pythonapp`.
- **DAG missing or "Broken DAG" in Airflow:** `docker exec airflow airflow dags list-import-errors`
- **API limits:** the free Alpha Vantage key allows about 25 requests a day, and the full history needs roughly 3 requests per month of data. The extract task stops when the limit is reached and shows as failed. The next run continues from the last month saved in MinIO, so the full history fills in over a few days.
- **Code changes not taking effect in `pythonapp`:** the code is copied in at build time, so rebuild with `docker compose up -d --build pythonapp`.

---

### 🔄 Final Notes
After following these steps, you should have the entire pipeline running locally. You can modify the DAGs in Airflow, tweak the transformation logic in Python, or create custom dashboards in Power BI.