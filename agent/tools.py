import os

from dotenv import load_dotenv
from google.cloud import bigquery

ALLOWED_TABLES = {
    "marts.fct_exchange_rates_daily",
    "marts.fct_weather_daily",
    "marts.dim_articles",
}
MAX_BYTES = 100 * 1024 * 1024
MAX_ROWS = 100

load_dotenv()


def query_sql(sql: str) -> dict:
    """Run a read-only BigQuery SELECT on the marts tables.

    Args:
        sql: A BigQuery SELECT statement. Tables must be written as marts.<table>.

    Returns:
        A dict with "rows" on success, or "error" with the reason.
    """
    client = bigquery.Client(
        project=os.environ["GCP_PROJECT"], location=os.environ["GCP_REGION"]
    )
    try:
        check = client.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True))
        if check.statement_type != "SELECT":
            return {"error": "Only SELECT statements are allowed."}

        tables = {f"{t.dataset_id}.{t.table_id}" for t in check.referenced_tables}
        if not tables <= ALLOWED_TABLES:
            return {"error": f"Tables not allowed: {sorted(tables - ALLOWED_TABLES)}"}

        config = bigquery.QueryJobConfig(maximum_bytes_billed=MAX_BYTES)
        rows = client.query(sql, job_config=config).result(max_results=MAX_ROWS)
        return {"rows": [{k: str(v) for k, v in row.items()} for row in rows]}
    except Exception as error:
        return {"error": str(error)}


if __name__ == "__main__":
    tests = [
        "SELECT rate_date, rate_mad, daily_change_pct FROM marts.fct_exchange_rates_daily "
        "WHERE currency = 'EUR' ORDER BY rate_date DESC LIMIT 3",
        "DELETE FROM marts.dim_articles WHERE TRUE",
        "SELECT * FROM raw.news LIMIT 1",
    ]
    for sql in tests:
        print(sql, "\n  ->", query_sql(sql), "\n")