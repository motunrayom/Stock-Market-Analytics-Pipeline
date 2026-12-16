from airflow import DAG
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta

CODE_DIR = "/opt/airflow/python-files"
default_args = {
    'owner': 'airflow',
    'depends_on_past':False,
    'start_date': datetime(2025, 4, 20),
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'python_task_dag',
    default_args=default_args,
    description='Extract stock data to MinIO, then load it into Postgres',
    schedule_interval='0 8 * * *',  # every day at 08:00 UTC
    catchup = False
) as dag:
    
    # Task to extract from the api and store raw data in MinIO
    run_python_extract = BashOperator(
        task_id='run_python_extract',
        bash_command=f'cd {CODE_DIR} && python extract_rawdata.py',
        retries=0, 
    )
    
    # Task to transform and load to postgres
    run_python_load = BashOperator(
        task_id='run_python_load',
        bash_command=f'cd {CODE_DIR} && python load_refine_data.py',
        trigger_rule='all_done',   # load whatever arrived, even if extract hit the limit
    )

    # Define task dependencies
    run_python_extract >> run_python_load



