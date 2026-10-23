from pathlib import Path

from services.flightapi_adapter import (
    adapt_flightapi_response,
    build_flightapi_url,
    load_flightapi_result_file,
    request_flightapi,
)


PROJECT_DIR = Path(__file__).resolve().parents[1]


def test_flightapi_url_uses_documented_dynamic_get_path():
    url = build_flightapi_url(
        "KUL", "PEN", "2026-12-02",
        adults=1, children=0, infants=0,
        cabin_class="Economy", currency="MYR",
        api_key="test-key",
        base_url="https://api.flightapi.io",
        search_path="/onewaytrip",
    )

    assert url == (
        "https://api.flightapi.io/onewaytrip/test-key/"
        "KUL/PEN/2026-12-02/1/0/0/Economy/MYR"
    )


def test_flightapi_request_is_get_without_body(monkeypatch):
    class FakeResponse:
        status = 200

        def read(self):
            return b'{"itineraries": []}'

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    captured = {}

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setenv("FLIGHTAPI_API_KEY", "test-key")
    monkeypatch.setenv("FLIGHTAPI_BASE_URL", "https://api.flightapi.io")
    monkeypatch.setenv("FLIGHTAPI_SEARCH_PATH", "/onewaytrip")
    monkeypatch.setattr("services.flightapi_adapter.urlopen", fake_urlopen)

    result = request_flightapi("KUL", "PEN", "2026-12-02")

    assert result == {"itineraries": []}
    assert captured["request"].get_method() == "GET"
    assert captured["request"].data is None
    assert captured["request"].full_url.endswith(
        "/onewaytrip/test-key/KUL/PEN/2026-12-02/1/0/0/Economy/MYR"
    )


def test_flightapi_result_is_converted_to_sorted_current_flights():
    payload = load_flightapi_result_file(PROJECT_DIR / "result.txt")
    flights = adapt_flightapi_response(
        payload,
        booking_base_url="https://www.skyscanner.net",
    )

    assert flights
    assert flights == sorted(flights, key=lambda flight: flight["price"])
    first = flights[0]
    assert set(first) >= {
        "airline",
        "flight_number",
        "price",
        "currency",
        "departure_airport",
        "departure_time",
        "arrival_airport",
        "arrival_time",
        "stops",
        "is_direct",
        "booking_url",
        "price_type",
    }
    assert first["price"] > 0
    assert first["currency"] == "MYR"
    assert first["price_type"] == "current"
    assert first["booking_url"].startswith("https://www.skyscanner.net/")
    assert first["stops"] == 0
    assert first["is_direct"] is True


def test_relative_booking_path_is_not_exposed_without_verified_base(monkeypatch):
    monkeypatch.delenv("FLIGHTAPI_BOOKING_BASE_URL", raising=False)
    monkeypatch.delenv("FLIGHTAPI_BASE_URL", raising=False)
    payload = load_flightapi_result_file(PROJECT_DIR / "result.txt")

    flights = adapt_flightapi_response(payload)

    assert flights
    assert all(flight["booking_url"] == "" for flight in flights)
