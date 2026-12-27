from types import SimpleNamespace

from ingestion import exchange_rates, news, weather

RSS = b"""<?xml version="1.0"?>
<rss version="2.0"><channel><title>Test</title><item>
<title>Le dirham progresse</title>
<link>https://example.com/dirham/</link>
<pubDate>Sat, 26 Dec 2026 12:00:22 +0000</pubDate>
<description>Resume</description>
</item></channel></rss>"""


class FakeBucket:
    """Stands in for GCS: one dict entry per file name."""

    def __init__(self):
        self.files = {}

    def blob(self, path):
        def upload(data, content_type):
            self.files[path] = data

        return SimpleNamespace(upload_from_string=upload)


def fake_response(json_data=None, content=b""):
    return SimpleNamespace(raise_for_status=lambda: None, json=lambda: json_data, content=content)


def test_weather_returns_one_row_per_day(monkeypatch):
    daily = {
        "time": ["2026-12-25", "2026-12-26"],
        "temperature_2m_max": [20.0, 21.0],
        "temperature_2m_min": [10.0, 11.0],
        "precipitation_sum": [0.0, 3.5],
    }
    monkeypatch.setattr(weather.requests, "get", lambda *a, **k: fake_response({"daily": daily}))

    rows = weather.fetch_weather("rabat", "2026-12-25", "2026-12-26")

    assert len(rows) == 2
    assert rows[1] == {
        "date": "2026-12-26",
        "city": "rabat",
        "temp_max": 21.0,
        "temp_min": 11.0,
        "precipitation": 3.5,
    }


def test_saving_the_same_rate_twice_keeps_one_file():
    bucket = FakeBucket()
    rate = {"date": "2026-12-24", "base": "EUR", "quote": "MAD", "rate": 11.0105}

    exchange_rates.save_to_gcs(rate, bucket)
    exchange_rates.save_to_gcs(rate, bucket)

    assert list(bucket.files) == ["raw/exchange_rates/date=2026-12-24/EUR.json"]


def test_news_id_is_stable_and_file_uses_publication_date(monkeypatch):
    monkeypatch.setattr(news.requests, "get", lambda *a, **k: fake_response(content=RSS))
    bucket = FakeBucket()

    first = news.fetch_articles("medias24")[0]
    second = news.fetch_articles("medias24")[0]
    news.save_to_gcs(first, bucket)

    assert first["article_id"] == second["article_id"]
    assert first["title"] == "Le dirham progresse"
    assert list(bucket.files) == [f"raw/news/date=2026-12-26/{first['article_id']}.json"]
