# Building an End-to-End Data Pipeline for Stock Price Analysis

This project is an end-to-end data engineering and analytics pipeline. It collects hourly stock prices from a public API, stores the raw data in object storage, cleans and transforms it, loads it into a PostgreSQL database, and visualizes the results in Power BI. Apache Airflow runs the whole pipeline on a daily schedule, and every service runs in its own Docker container.

## Objective

- Collect hourly stock market data for **IBM**, **Microsoft**, and **Apple** from **January 2023 to the present day**
- Analyze market trends
- Perform comparative analysis between the three companies
- Automate the entire data pipeline

## Data Source

- **API**: [Alpha Vantage](https://www.alphavantage.co) `TIME_SERIES_INTRADAY` endpoint

## End to End Stock price Data Engineering Pipeline

<img src="data_architecture.png"
     alt="Pipeline architecture: Alpha Vantage API to MinIO, PostgreSQL and Power BI, orchestrated by Airflow in Docker"
     width="800">


## Key Features
**API Integration**: Retrieves historical stock data from the Alpha Vantage public API, and handles its daily request limit.

**Object Storage**: Stores raw data in MinIO (S3-compatible object storage), one file per company per month.

**Data Transformation**: Converts data types, removes invalid and duplicate rows and transforms data into a structured format.

**Database Storage**: Loads processed data into a PostgreSQL database.

**Visualization**: Creates interactive dashboards in Power BI to track market trends.

**Containerization**: Runs each service (MinIO, PostgreSQL, Airflow, Python) in its own Docker container.

**Orchestration**: Automates the entire workflow using Apache Airflow.

**Testing**: Unit tests cover the incremental download logic and the data transformation logic.

## Tech Stack
|Tool            | Purpose|
| ------         | -------|
| Python         | Data extraction, cleaning, and transformation|
| PostgreSQL     | Stores the processed data|
| MinIO          | Stores the raw data as JSON objects |
| Docker         |  Containerizes the services and simplifies set-up and deployment|
| Apache Airflow   |Orchestrates and schedules the pipeline |
|pytest      | Unit tests |
|Power BI        | Visualizes market trends|
|GitHub            | Version control and collaboration |

## Project Structure

```
Stock-Market-Analytics-Pipeline/
├── airflow-docker/
│   └── dags/
│       └── daily_data_etl_dag.py      # Airflow DAG: extract, then load
├── init-db/
│   └── airflow-db.sql                 # creates Airflow's own database on first start
├── python-files/
│   ├── extract_rawdata.py             # task 1: API -> MinIO
│   ├── load_refine_data.py            # task 2: MinIO -> PostgreSQL
│   ├── sql/
│   │   └── daily_summary.sql          # builds the daily_stock_summary table
│   ├── utility/
│   │   ├── main.py                    # decides which months to download
│   │   ├── extract_data.py            # calls the API, checks every response
│   │   ├── data_loader.py             # uploads raw files, reads and cleans them
│   │   └── auxiliary.py               # MinIO connection and existing-file lookup
│   ├── tests/                         # unit tests (pytest)
│   ├── Dockerfile
│   └── requirements.txt
├── .env.example                       # template for your settings
├── docker-compose.yml
├── data_architecture.png
└── Stock_Market_Analysis_Dashboard.pbix
```

### 🚀 How to Set Up & Run the Project

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (or Docker Engine with Docker Compose v2 on Linux), with **at least 4 GB of memory** available to Docker
- [Git](https://git-scm.com/downloads)
- A free [Alpha Vantage API key](https://www.alphavantage.co/support/#api-key)
- Free ports on your computer: **8080** (Airflow), **9000** and **9001** (MinIO) and **5433** (PostgreSQL)
- Optional: [Power BI Desktop](https://www.microsoft.com/power-platform/products/power-bi/desktop) (Windows) for the dashboard

#### **1. Clone the GitHub Repository**

First, you'll need to clone the repository to your local machine using Git. Open your terminal and run the following command:

```bash
git clone https://github.com/motunrayom/Stock-Market-Analytics-Pipeline.git
cd Stock-Market-Analytics-Pipeline
```

#### **2. Create a `.env` file**

Copy the code associated to your system type:

| System Type | Command |
|---|---|
| Mac, Linux, Git Bash or PowerShell | `cp .env.example .env` |
| Windows Command Prompt | `copy .env.example .env` |

Then open `.env` and fill in your own values:

- `ALPHA_VANTAGE_API_KEY`: your API key.
- **Passwords:** choose your own. `MINIO_ROOT_PASSWORD` must be **at least 8 characters**, or MinIO will not start.
- The password inside `AIRFLOW__DATABASE__SQL_ALCHEMY_CONN` must be the **same** as `POSTGRES_PASSWORD`.

> `.env` holds your secrets and is ignored by Git. Never commit it.

#### **3. Linux only: let Airflow write its logs**

On Windows and Mac, skip this step. On Linux, run this once:

```bash
mkdir -p airflow-docker/logs airflow-docker/plugins
echo "AIRFLOW_UID=$(id -u)" >> .env
```

Airflow then runs with your user ID, so it can write to these folders.

#### **4. Start the Services**

```bash
# creates the MinIO, Postgres, Airflow and Python services
docker compose up --build -d
```

The first start takes a few minutes. Docker downloads the images, then Airflow sets up its database. Check progress with:

```bash
docker compose ps          # postgres should show "healthy"
docker logs -f airflow     # wait until the webserver and scheduler are running; Ctrl+C to stop watching
```
When everything is running:

| Service | Address | Login |
|---|---|---|
| Airflow | http://localhost:8080 | `_AIRFLOW_WWW_USER_USERNAME` / `_AIRFLOW_WWW_USER_PASSWORD` |
| MinIO console | http://localhost:9001 | `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` |
| PostgreSQL | localhost:5433, database `mydb` | `POSTGRES_USER` / `POSTGRES_PASSWORD` |

#### **5. Running the Pipeline**

**Automatically:** the DAG `python_task_dag` is switched on when Airflow starts, and runs every day at **08:00 UTC**.

You can run the entire pipeline manually from Apache Airflow webserver `http://localhost:8080/`, find `python_task_dag` and click ▶ **Trigger DAG**. Click a task square, then **Logs**, to see what it did. or manually from the command line.

```bash
docker exec -it pythonapp python extract_rawdata.py  # extract data from Alpha Vantage API and store in MinIO
docker exec -it pythonapp python load_refine_data.py  # transform the data and Load into PostgreSQL
```

#### **6. Run the tests**

```bash
docker exec pythonapp python -m pytest
```

The tests check the pipeline's own logic and do not require API calls or internet access.

#### **7. Visualizing the Data**
Once the data is loaded into PostgreSQL, you can use **Power BI** or other visualization tools to create interactive dashboards. 

1. In Power BI Desktop, choose **Get Data → PostgreSQL database**.
2. Server: `localhost:5433` (port 5433, not the default 5432) · Database: `mydb`
3. Sign in with **Database** credentials: your `POSTGRES_USER` and `POSTGRES_PASSWORD`.
4. Select `stock_data` (hourly) and `daily_stock_summary` (daily), then click **Load**.

The report `Stock_Market_Analysis_Dashboard.pbix` is included in the repository.

> Times in `date` are US Eastern (New York market hours), as provided by Alpha Vantage.

---

#### **8. Troubleshooting**
- **View its logs:** `docker logs <container>`, where the container is `airflow`, `minio`, `mypostgres` or `pythonapp`.
- **DAG missing or "Broken DAG" in Airflow:** `docker exec airflow airflow dags list-import-errors`
- **API limits:** the free Alpha Vantage key allows about 25 requests a day, and the full history needs roughly 3 requests per month of data. The extract task stops when the limit is reached and shows as failed. The next run continues from the last month saved in MinIO, so the full history fills in over a few days.
- **Code changes not taking effect in `pythonapp`:** the code is copied in at build time, so rebuild with `docker compose up -d --build pythonapp`.

---

#### 🔄 Final Notes
After following these steps, you should have the entire pipeline running locally. You can modify the DAGs in Airflow, tweak the transformation logic in Python, or create custom dashboards in Power BI.