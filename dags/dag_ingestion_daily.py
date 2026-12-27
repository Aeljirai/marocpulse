from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PYTHON = "/home/airflow/pipeline/bin/python"
DBT = "/home/airflow/pipeline/bin/dbt"
INGESTION = "/opt/marocpulse/ingestion"
DBT_DIR = "/opt/marocpulse/dbt"

# The DAG runs in the morning and fetches the previous day.
YESTERDAY = "{{ macros.ds_add(ds, -1) }}"

with DAG(
    dag_id="dag_ingestion_daily",
    schedule="0 8 * * *",
    start_date=datetime(2026, 12, 26),
    catchup=True,
    max_active_runs=1,
    default_args={"retries": 3, "retry_delay": timedelta(minutes=5)},
    tags=["marocpulse"],
) as dag:
    exchange_rates = BashOperator(
        task_id="exchange_rates",
        bash_command=f"{PYTHON} {INGESTION}/exchange_rates.py --start {YESTERDAY} --end {YESTERDAY}",
    )
    weather = BashOperator(
        task_id="weather",
        bash_command=f"{PYTHON} {INGESTION}/weather.py --start {YESTERDAY} --end {YESTERDAY}",
    )
    news = BashOperator(
        task_id="news",
        bash_command=f"{PYTHON} {INGESTION}/news.py",
    )
    load = BashOperator(
        task_id="load_to_bigquery",
        bash_command=f"{PYTHON} {INGESTION}/load_to_bigquery.py",
    )
    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=f"cd {DBT_DIR} && {DBT} run",
    )
    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"cd {DBT_DIR} && {DBT} test",
    )

    [exchange_rates, weather, news] >> load >> dbt_run >> dbt_test
