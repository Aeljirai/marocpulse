import os

from dotenv import load_dotenv
from google.cloud import bigquery

SCHEMAS = {
    "exchange_rates": [
        bigquery.SchemaField("date", "DATE"),
        bigquery.SchemaField("base", "STRING"),
        bigquery.SchemaField("quote", "STRING"),
        bigquery.SchemaField("rate", "FLOAT"),
    ],
    "weather": [
        bigquery.SchemaField("date", "DATE"),
        bigquery.SchemaField("city", "STRING"),
        bigquery.SchemaField("temp_max", "FLOAT"),
        bigquery.SchemaField("temp_min", "FLOAT"),
        bigquery.SchemaField("precipitation", "FLOAT"),
    ],
    "news": [
        bigquery.SchemaField("article_id", "STRING"),
        bigquery.SchemaField("source", "STRING"),
        bigquery.SchemaField("title", "STRING"),
        bigquery.SchemaField("link", "STRING"),
        bigquery.SchemaField("published_at", "TIMESTAMP"),
        bigquery.SchemaField("summary", "STRING"),
    ],
}


def load_table(source: str, client: bigquery.Client, bucket: str) -> None:
    uri = f"gs://{bucket}/raw/{source}/*.json"
    table_id = f"{client.project}.raw.{source}"
    job_config = bigquery.LoadJobConfig(
        schema=SCHEMAS[source],
        source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )
    client.load_table_from_uri(uri, table_id, job_config=job_config).result()
    print(source, client.get_table(table_id).num_rows, "rows")


if __name__ == "__main__":
    load_dotenv()
    client = bigquery.Client(location=os.environ["GCP_REGION"])

    for source in SCHEMAS:
        load_table(source, client, os.environ["GCS_BUCKET"])
