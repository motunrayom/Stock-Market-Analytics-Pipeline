# Building an End-to-End Data Pipeline for Stock Price Analysis

This project is an end-to-end data engineering and analytics pipeline. It collects hourly stock prices from a public API, stores the raw data in object storage, cleans and transforms it, loads it into a PostgreSQL database, and visualizes the results in Power BI. Apache Airflow runs the whole pipeline on a daily schedule, and every service runs in its own Docker container.

## Objective

- Collect hourly stock market data for **IBM**, **Microsoft**, and **Apple** for the **most recent two years** (a rolling window that moves forward every month)
- Analyze market trends
- Perform comparative analysis between the three companies
- Automate the entire data pipeline

## Data Source

- **API**: [Massive](https://massive.com) (formerly Polygon.io), *Custom Bars* endpoint, 1-hour bars
- **Free plan**: 5 requests a minute and 2 years of history, no credit card needed

> The project originally used Alpha Vantage. Its historical intraday data became a paid feature, so the extract step was moved to Massive's free plan. Only the extract and load code changed; everything from MinIO onwards stayed the same.

## End to End Stock price Data Engineering Pipeline

<img src="data_architecture.png"
     alt="Pipeline architecture: Massive API to MinIO, PostgreSQL and Power BI, orchestrated by Airflow in Docker"
     width="800">

## Dashboard

The Power BI report has four pages. Each one answers one question about the three stocks.

### 1. Overview: how did each stock perform?

![Overview page: growth of 100 by company, risk and return table, latest trading day against the previous day, and average daily volume](images/dashboard-overview.png)

Growth of 100 compares the three stocks from the same starting point. The Risk and Return table shows each stock's annualised return, volatility and return per unit of risk. A matrix compares the latest trading day with the previous day.

### 2. Price & Trend: where is the price heading?

![Price and Trend page: closing price with 7-day and 20-day moving averages, daily volume coloured by up and down days, and trend cards](images/dashboard-price-trend.png)

Shows one company at a time. The closing price is plotted against its 7-day and 20-day moving averages, with daily volume coloured green on up days and red on down days. Cards show the latest close, the period return, whether the price is above or below its 20-day average, and how far it is below its period high.

### 3. Risk & Returns: how risky is each stock, and is the return worth it?

![Risk and Returns page: distribution of daily returns, volatility over time, return against risk scatter chart, and the worst days](images/dashboard-risk-returns.png)

The distribution of daily returns shows how widely the price swings. Volatility over time compares the three stocks quarter by quarter. The scatter chart places each stock by risk and return: top left is best. The table lists the worst trading days.

### 4. Intraday Patterns: when in the day does trading happen?

![Intraday Patterns page: average volume by hour, average size of an hourly price move, and a weekday by hour heatmap](images/dashboard-intraday.png)

Built from the hourly data. Average volume by hour shows the busy open and close, and the quiet middle of the day. The heatmap shows the busiest hours of the week.

## Key Features
**API Integration**: Retrieves hourly stock data from the Massive API, stays under its rate limit, retries when asked to slow down, and stops at once if the key is rejected.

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
├── images/                         # dashboard screenshots used in this README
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
- A free [Massive API key](https://massive.com) (sign up, then copy the key from your dashboard)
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

- `MASSIVE_API_KEY`: your Massive API key.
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
docker exec -it pythonapp python extract_rawdata.py  # extract data from the Massive API and store in MinIO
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

> Times in `date` are US Eastern (New York). Massive sends times in UTC; the pipeline converts them.

---

#### **8. Troubleshooting**
- **View its logs:** `docker logs <container>`, where the container is `airflow`, `minio`, `mypostgres` or `pythonapp`.
- **DAG missing or "Broken DAG" in Airflow:** `docker exec airflow airflow dags list-import-errors`
- **API limits:** the free Massive plan allows 5 requests a minute. The extract waits 13 seconds between requests, and if Massive still answers "too many requests" it waits a minute and tries again.
- **`Massive refused the request (401)` or `(403)`:** the API key in `.env` is wrong, or the request is outside the free plan. The extraction stops at once, because every other request would fail the same way. Check the key, then run `docker compose up -d --force-recreate`.
- **`MASSIVE_API_KEY is not set`:** the key is missing from `.env`. Add it, then run `docker compose up -d --force-recreate`.
- **Code changes not taking effect in `pythonapp`:** the code is copied in at build time, so rebuild with `docker compose up -d --build pythonapp`.

---

#### 🔄 Final Notes
After following these steps, you should have the entire pipeline running locally. You can modify the DAGs in Airflow, tweak the transformation logic in Python, or create custom dashboards in Power BI.