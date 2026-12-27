from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PYTHON = "/home/airflow/pipeline/bin/python"
DBT = "/home/airflow/pipeline/bin/dbt"
PROJECT = "/opt/marocpulse"

with DAG(
    dag_id="dag_rag_indexing",
    schedule="30 * * * *",
    start_date=datetime(2026, 12, 27),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["marocpulse"],
) as dag:
    fetch_news = BashOperator(
        task_id="fetch_news",
        bash_command=f"{PYTHON} {PROJECT}/ingestion/news.py",
    )
    load = BashOperator(
        task_id="load_to_bigquery",
        bash_command=f"{PYTHON} {PROJECT}/ingestion/load_to_bigquery.py",
    )
    build_articles = BashOperator(
        task_id="build_articles",
        bash_command=f"cd {PROJECT}/dbt && {DBT} build --select +dim_articles",
    )
    index_articles = BashOperator(
        task_id="index_articles",
        bash_command=f"{PYTHON} {PROJECT}/rag/indexing.py",
    )

    fetch_news >> load >> build_articles >> index_articles
