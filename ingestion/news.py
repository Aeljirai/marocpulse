import hashlib
import json
import os
import time

import feedparser
import requests
from dotenv import load_dotenv
from google.cloud import storage

FEEDS = {
    "medias24": "https://medias24.com/feed/",
    "hespress": "https://fr.hespress.com/economie/feed",
}
HEADERS = {"User-Agent": "MarocPulse/1.0 (educational project)"}


def fetch_articles(source: str) -> list[dict]:
    response = requests.get(FEEDS[source], headers=HEADERS, timeout=10)
    response.raise_for_status()
    feed = feedparser.parse(response.content)

    articles = []
    for entry in feed.entries:
        articles.append(
            {
                "article_id": hashlib.sha256(entry.link.encode()).hexdigest()[:16],
                "source": source,
                "title": entry.title,
                "link": entry.link,
                "published_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", entry.published_parsed),
                "summary": entry.summary,
            }
        )
    return articles


def save_to_gcs(article: dict, bucket: storage.Bucket) -> None:
    date = article["published_at"][:10]
    path = f"raw/news/date={date}/{article['article_id']}.json"
    data = json.dumps(article, ensure_ascii=False)
    bucket.blob(path).upload_from_string(data, content_type="application/json")
    print("Saved", path)


if __name__ == "__main__":
    load_dotenv()
    bucket = storage.Client().bucket(os.environ["GCS_BUCKET"])

    for source in FEEDS:
        for article in fetch_articles(source):
            save_to_gcs(article, bucket)
