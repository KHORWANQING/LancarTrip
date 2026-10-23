from services import flightapi_booking_service as booking_service
from routes import user_routes


def test_budget_filter_excludes_below_and_above_prices():
    flights = [
        {"price": 99.99},
        {"price": 100.00},
        {"price": 150.00},
        {"price": 200.00},
        {"price": 200.01},
    ]

    filtered = booking_service.filter_flightapi_results_by_budget(
        flights, "RM 100-200"
    )

    assert [flight["price"] for flight in filtered] == [100.00, 150.00, 200.00]
    assert booking_service.flight_budget_allows_flights("RM 20-50") is False
    assert booking_service.flight_budget_allows_flights("RM 50-100") is False
    assert booking_service.flight_budget_allows_flights("RM 100-200") is True


def test_booking_flow_calls_adapter_and_filters_real_price(monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "flightapi")
    calls = {}

    def fake_request(origin, destination, departure_date, **kwargs):
        calls.update({
            "origin": origin,
            "destination": destination,
            "departure_date": departure_date,
            "kwargs": kwargs,
        })
        return {"real": "mocked FlightAPI response"}

    monkeypatch.setattr(booking_service, "request_flightapi", fake_request)
    monkeypatch.setattr(
        booking_service,
        "adapt_flightapi_response",
        lambda response: [
            {"airline": "Below", "price": 99.0},
            {"airline": "Inside", "price": 150.0},
            {"airline": "Above", "price": 201.0},
        ],
    )

    results = booking_service.get_flightapi_transport_options(
        "Kuala Lumpur", "Pulau Pinang", "RM 100-200", "2026-12-02", 2
    )

    assert calls["origin"] == "KUL"
    assert calls["destination"] == "PEN"
    assert calls["departure_date"] == "2026-12-02"
    assert calls["kwargs"]["adults"] == 2
    assert calls["kwargs"]["children"] == 0
    assert calls["kwargs"]["infants"] == 0
    assert [result["airline"] for result in results] == ["Inside"]
    assert results[0]["budget"] == "RM 100-200"


def test_booking_flow_sorts_and_caps_display_results(monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "flightapi")
    monkeypatch.setattr(booking_service, "request_flightapi", lambda *args, **kwargs: {})
    monkeypatch.setattr(
        booking_service,
        "adapt_flightapi_response",
        lambda response: [{"price": price} for price in range(113, 100, -1)],
    )

    results = booking_service.get_flightapi_transport_options(
        "Kuala Lumpur", "Pulau Pinang", "RM 100-200", "2026-12-02", 1
    )

    assert len(results) == 12
    assert [result["price"] for result in results] == list(range(101, 113))


def test_transportation_booking_route_passes_flightapi_results(client, monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "flightapi")
    monkeypatch.setattr(user_routes, "flightapi_enabled", lambda: True)
    monkeypatch.setattr(
        user_routes,
        "get_flightapi_transport_options",
        lambda *args: [{
            "airline": "Mock Airline",
            "price": 150.0,
            "budget": "RM 100-200",
            "price_type": "current",
            "flight_number": "123",
            "departure_airport": "KUL",
            "departure_time": "2026-12-02T10:00:00",
            "arrival_airport": "PEN",
            "arrival_time": "2026-12-02T11:00:00",
            "stops": 0,
            "is_direct": True,
            "_metadata": {"update_status": "current"},
        }],
    )

    response = client.post(
        "/query",
        data={
            "query_text": "I want to go to Penang for 2 days",
            "departure": "Kuala Lumpur",
            "departure_date": "2026-10-15",
            "return_date": "2026-10-16",
            "trip_budget": "RM 1000-2000",
        },
    )
    selection_response = client.post(
        response.location,
        data={},
    )
    booking_page = client.get(selection_response.location)

    assert booking_page.status_code == 200
    assert b"Mock Airline" in booking_page.data
    assert b"150.0" in booking_page.data
    assert b"/transport_deeplink/" not in booking_page.data
