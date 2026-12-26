import json
import os

import requests
from dotenv import load_dotenv
from google.cloud import storage

URL = "https://api.frankfurter.dev/v2/rates"
CURRENCIES = ["EUR", "USD"]


def fetch_rates(base: str, start: str, end: str) -> list[dict]:
    params = {
        "base": base,
        "quotes": "MAD",
        "from": start,
        "to": end,
        "providers": "bam",
    }
    response = requests.get(URL, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


def save_to_gcs(rate: dict, bucket: storage.Bucket) -> None:
    path = f"raw/exchange_rates/date={rate['date']}/{rate['base']}.json"
    blob = bucket.blob(path)
    blob.upload_from_string(json.dumps(rate), content_type="application/json")
    print("Saved", path)


if __name__ == "__main__":
    load_dotenv()
    bucket = storage.Client().bucket(os.environ["GCS_BUCKET"])

    for currency in CURRENCIES:
        for rate in fetch_rates(currency, "2026-12-14", "2026-12-24"):
            save_to_gcs(rate, bucket)