import requests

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


if __name__ == "__main__":
    for currency in CURRENCIES:
        rates = fetch_rates(currency, "2026-12-14", "2026-12-24")
        for rate in rates:
            print(rate["base"], rate["date"], rate["rate"])