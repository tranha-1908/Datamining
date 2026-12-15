"""Small manual smoke check for the Finnhub company-news endpoint."""

import os
from datetime import datetime

import requests


def main() -> None:
    api_key = os.environ.get("FINNHUB_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set FINNHUB_API_KEY before running this check.")

    params = {
        "symbol": "NVDA",
        "from": "2026-10-20",
        "to": "2026-10-28",
        "token": api_key,
    }
    response = requests.get(
        "https://finnhub.io/api/v1/company-news",
        params=params,
        timeout=15,
    )

    print(f"Finnhub status: {response.status_code}")
    response.raise_for_status()
    data = response.json()
    print(f"News items received: {len(data)}")
    if data:
        first = data[0]
        published = datetime.fromtimestamp(first["datetime"])
        print(f"First headline: {first.get('headline', '')}")
        print(f"Published (local time): {published}")


if __name__ == "__main__":
    main()
