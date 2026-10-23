"""Optional manual FlightAPI probe; never execute during pytest collection."""

import os

import requests


def main():
    api_key = os.environ.get("FLIGHT_API_KEY")
    if not api_key:
        raise SystemExit("Set FLIGHT_API_KEY explicitly before running this manual probe.")
    url = (
        "https://api.flightapi.io/onewaytrip/"
        f"{api_key}/KUL/PEN/2026-12-02/1/0/0/Economy/MYR"
    )
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    print(response.json())


if __name__ == "__main__":
    main()
