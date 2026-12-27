import argparse
import json
import os

import requests
from dotenv import load_dotenv
from google.cloud import storage

URL = "https://api.open-meteo.com/v1/forecast"
CITIES = {
    "casablanca": (33.57, -7.59),
    "rabat": (34.02, -6.84),
    "marrakech": (31.63, -7.99),
    "tanger": (35.77, -5.80),
    "agadir": (30.42, -9.60),
}


def fetch_weather(city: str, start: str, end: str) -> list[dict]:
    lat, lon = CITIES[city]
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "Africa/Casablanca",
        "start_date": start,
        "end_date": end,
    }
    response = requests.get(URL, params=params, timeout=10)
    response.raise_for_status()
    daily = response.json()["daily"]

    rows = []
    for i, day in enumerate(daily["time"]):
        rows.append(
            {
                "date": day,
                "city": city,
                "temp_max": daily["temperature_2m_max"][i],
                "temp_min": daily["temperature_2m_min"][i],
                "precipitation": daily["precipitation_sum"][i],
            }
        )
    return rows


def save_to_gcs(row: dict, bucket: storage.Bucket) -> None:
    path = f"raw/weather/date={row['date']}/{row['city']}.json"
    bucket.blob(path).upload_from_string(json.dumps(row), content_type="application/json")
    print("Saved", path)


def parse_args() -> argparse.Namespace:  # 👈 هنا
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", required=True, help="YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="YYYY-MM-DD")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    load_dotenv()
    bucket = storage.Client().bucket(os.environ["GCS_BUCKET"])

    for city in CITIES:
        for row in fetch_weather(city, args.start, args.end):
            save_to_gcs(row, bucket)
