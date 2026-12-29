import json

from models import db
from models.itinerary import Itinerary
from routes import user_routes


def _create_flight_itinerary(app, trip_budget="RM 100-200"):
    with app.app_context():
        itinerary = Itinerary(
            destination="Pulau Pinang",
            duration=2,
            preferences_json=json.dumps({
                "departure": "Kuala Lumpur",
                "departure_date": "2026-12-09",
                "trip_budget": trip_budget,
            }),
        )
        db.session.add(itinerary)
        db.session.commit()
        return itinerary.id


def _get_flight_page(client, app, trip_budget="RM 100-200"):
    itinerary_id = _create_flight_itinerary(app, trip_budget)
    response = client.get(f"/itinerary/{itinerary_id}/flights")
    assert response.status_code == 200
    return response


def _create_itinerary_with_preferences(app, preferences):
    with app.app_context():
        itinerary = Itinerary(
            destination="Pulau Pinang",
            duration=2,
            preferences_json=json.dumps(preferences),
        )
        db.session.add(itinerary)
        db.session.commit()
        return itinerary.id


def test_travelpayouts_provider_passes_existing_flight_details(client, app, monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    captured = {}

    def fake_travelpayouts(origin, destination, budget, departure_date):
        captured.update({
            "origin": origin,
            "destination": destination,
            "budget": budget,
            "departure_date": departure_date,
        })
        return []

    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        fake_travelpayouts,
    )

    _get_flight_page(client, app)

    assert captured == {
        "origin": "Kuala Lumpur",
        "destination": "Pulau Pinang",
        "budget": None,
        "departure_date": "2026-12-09",
    }


def test_travelpayouts_successful_response_is_rendered(client, app, monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        lambda *args: [{
            "departure_at": "2026-12-09T12:10:00+08:00",
            "value": 150.0,
            "trip_duration": 0,
            "ticket_link": "/KUL0912PEN1?t=opaque",
            "booking_url": "https://www.aviasales.com/search/KUL0912PEN1?t=opaque",
            "budget": "RM 100-200",
            "passenger_count": 2,
        }],
    )

    response = _get_flight_page(client, app)

    assert b"Pilihan Penerbangan" in response.data
    assert b"Kuala Lumpur &rarr; Pulau Pinang" in response.data
    assert b"9 Dec 2026" in response.data
    assert b"12:10 PM" in response.data
    assert b"Passengers" not in response.data
    assert b"RM 150.00" in response.data
    assert b"Tempah penerbangan" in response.data
    assert b"Dalam bajet anda" in response.data
    assert b"Ticket link" not in response.data
    assert b"https://www.aviasales.com/search/KUL0912PEN1?t=opaque" in response.data
    assert b"Flight number" not in response.data
    assert b"Duration" not in response.data


def test_overall_budget_does_not_filter_flight_price(client, app, monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        lambda *args: [{
            "departure_at": "2026-09-18T08:00:00+08:00",
            "value": 235.57,
            "trip_duration": 0,
            "ticket_link": "/JHB1809PEN1?t=opaque",
            "booking_url": "https://www.aviasales.com/search/JHB1809PEN1?t=opaque",
            "budget": None,
            "passenger_count": 1,
        }],
    )

    response = _get_flight_page(client, app, "RM 1000-2000")

    assert b"RM 235.57" in response.data
    assert b"9 Sep 2026" not in response.data
    assert b"18 Sep 2026" in response.data


def test_select_flight_saves_api_price_and_itinerary_details(client, app, monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com"
    )
    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        lambda *args: [{
            "departure_at": "2026-12-09T08:00:00+08:00",
            "value": 235.57,
            "trip_duration": 0,
            "ticket_link": "/KUL0912PEN1?t=opaque",
            "booking_url": "https://www.aviasales.com/search/KUL0912PEN1?t=opaque",
            "budget": None,
            "passenger_count": 1,
        }],
    )
    itinerary_id = _create_flight_itinerary(app, "RM 1000-2000")

    # Establish the server-side result snapshot before submitting a choice.
    page = client.get(f"/itinerary/{itinerary_id}/flights")
    assert page.status_code == 200

    response = client.post(
        f"/itinerary/{itinerary_id}/flights",
        data={
            "selected_transport_mode": "Travelpayouts",
            "selected_transport_kind": "flight",
            "selected_transport_estimated_price": "235.57",
            "selected_transport_origin": "Kuala Lumpur",
            "selected_transport_destination": "Pulau Pinang",
            "selected_transport_departure_at": "2026-12-09T08:00:00+08:00",
            "selected_transport_ticket_link": "/KUL0912PEN1?t=opaque",
            "selected_transport_booking_url": "https://www.aviasales.com/search/KUL0912PEN1?t=opaque",
        },
    )

    assert response.status_code == 302
    assert response.location == f"/itinerary/{itinerary_id}"
    with app.app_context():
        db.session.expire_all()
        saved = json.loads(Itinerary.query.get(itinerary_id).preferences_json)
    assert saved["selected_transport_mode"] == "Flight"
    assert saved["selected_transport_kind"] == "flight"
    assert saved["selected_transport_estimated_price"] == 235.57
    assert saved["selected_transport_origin"] == "Kuala Lumpur"
    assert saved["selected_transport_destination"] == "Pulau Pinang"
    assert saved["selected_transport_departure_date"] == "2026-12-09"
    assert saved["selected_transport_departure_time"] == "8:00 AM"
    assert saved["selected_transport_ticket_link"] == "/KUL0912PEN1?t=opaque"
    assert saved["selected_transport_confirmed"] is True



def test_booking_redirect_reuses_matching_saved_travelpayouts_url(client, app, monkeypatch):
    monkeypatch.delenv("TRAVELPAYOUTS_TRS", raising=False)  # Exercise the direct fallback.
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com"
    )
    itinerary_id = _create_flight_itinerary(app, "RM 1000-2000")

    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        lambda *args: [{
            "departure_at": "2026-12-09T08:00:00+08:00",
            "value": 235.57,
            "trip_duration": 0,
            "ticket_link": "/KUL0912PEN1?t=opaque",
            "booking_url": "https://www.aviasales.com/search/KUL0912PEN1?t=opaque",
        }],
    )
    assert client.get(f"/itinerary/{itinerary_id}/flights").status_code == 200

    client.post(
        f"/itinerary/{itinerary_id}/flights",
        data={
            "selected_transport_mode": "Travelpayouts",
            "selected_transport_kind": "flight",
            "selected_transport_estimated_price": "235.57",
            "selected_transport_origin": "Kuala Lumpur",
            "selected_transport_destination": "Pulau Pinang",
            "selected_transport_departure_at": "2026-12-09T08:00:00+08:00",
            "selected_transport_ticket_link": "/KUL0912PEN1?t=opaque",
            "selected_transport_booking_url": "https://www.aviasales.com/search/KUL0912PEN1?t=opaque",
        },
    )
    with app.app_context():
        db.session.expire_all()
    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        lambda *args: (_ for _ in ()).throw(AssertionError("API should not be called")),
    )

    response = client.get(f"/itinerary/{itinerary_id}/flight-booking")

    assert response.status_code == 302
    assert response.location == "https://www.aviasales.com/search/KUL0912PEN1?t=opaque"


def test_saved_one_way_ticket_redirects_even_when_itinerary_has_return_date(
    client, app, monkeypatch
):
    monkeypatch.delenv("TRAVELPAYOUTS_TRS", raising=False)  # Exercise the direct fallback.
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com/search"
    )
    itinerary_id = _create_itinerary_with_preferences(app, {
        "departure": "Kuala Lumpur",
        "departure_date": "2026-12-09",
        "return_date": "2026-12-11",
        "selected_transport_kind": "flight",
        "selected_transport_confirmed": True,
        "selected_transport_origin": "Kuala Lumpur",
        "selected_transport_destination": "Pulau Pinang",
        "selected_transport_departure_date": "2026-12-09",
        "selected_transport_ticket_link": "/KUL0912PEN1?t=outbound",
        "selected_transport_booking_url": "https://www.aviasales.com/KUL0912PEN1?t=outbound",
    })
    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        lambda *args: (_ for _ in ()).throw(AssertionError("saved link must be reused")),
    )

    response = client.get(f"/itinerary/{itinerary_id}/flight-booking")

    assert response.status_code == 302
    assert response.location == "https://www.aviasales.com/search/KUL0912PEN1?t=outbound"


def test_return_date_does_not_block_new_one_way_lookup(client, app, monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com/search"
    )
    itinerary_id = _create_itinerary_with_preferences(app, {
        "departure": "Kuala Lumpur",
        "departure_date": "2026-12-09",
        "return_date": "2026-12-11",
        "selected_transport_kind": "flight",
    })
    captured = {}

    def fake_options(origin, destination, budget, departure_date):
        captured.update({
            "origin": origin,
            "destination": destination,
            "departure_date": departure_date,
        })
        return []

    monkeypatch.setattr(user_routes, "get_travelpayouts_transport_options", fake_options)

    response = client.get(f"/itinerary/{itinerary_id}/flight-booking")

    assert response.status_code == 302
    assert response.location == f"/itinerary/{itinerary_id}"
    assert captured == {
        "origin": "Kuala Lumpur",
        "destination": "Pulau Pinang",
        "departure_date": "2026-12-09",
    }


def test_tempah_tiket_uses_booking_redirect_href(client, app, monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com/search"
    )
    itinerary_id = _create_itinerary_with_preferences(app, {
        "departure": "Kuala Lumpur",
        "departure_date": "2026-12-09",
        "selected_transport_kind": "flight",
        "selected_transport_confirmed": True,
        "selected_transport_origin": "Kuala Lumpur",
        "selected_transport_destination": "Pulau Pinang",
        "selected_transport_departure_date": "2026-12-09",
        "selected_transport_ticket_link": "/KUL0912PEN1?t=opaque",
        "selected_transport_booking_url": "https://www.aviasales.com/search/KUL0912PEN1?t=opaque",
    })

    response = client.get(f"/itinerary/{itinerary_id}")

    assert response.status_code == 200
    assert (
        f'href="/itinerary/{itinerary_id}/flight-booking">Tempah tiket'.encode()
        in response.data
    )


def test_empty_ticket_link_does_not_redirect_to_legacy_flights(client, app, monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    itinerary_id = _create_itinerary_with_preferences(app, {
        "departure": "Kuala Lumpur",
        "departure_date": "2026-12-09",
        "selected_transport_kind": "flight",
        "selected_transport_confirmed": False,
    })
    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        lambda *args: [],
    )

    response = client.get(f"/itinerary/{itinerary_id}/flight-booking")

    assert response.status_code == 302
    assert response.location == f"/itinerary/{itinerary_id}"
    assert "/flights" not in response.location


def test_empty_api_results_show_no_booking_redirect(client, app, monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    itinerary_id = _create_itinerary_with_preferences(app, {
        "departure": "Kuala Lumpur",
        "departure_date": "2026-12-09",
        "selected_transport_kind": "flight",
    })
    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        lambda *args: [],
    )

    response = client.get(f"/itinerary/{itinerary_id}/flight-booking")

    assert response.status_code == 302
    assert response.location == f"/itinerary/{itinerary_id}"


def test_multiple_api_results_are_not_auto_selected(client, app, monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com/search"
    )
    itinerary_id = _create_itinerary_with_preferences(app, {
        "departure": "Kuala Lumpur",
        "departure_date": "2026-12-09",
        "selected_transport_kind": "flight",
    })
    offers = [
        {
            "ticket_link": "/KUL0912PEN1?t=one",
            "booking_url": "https://www.aviasales.com/search/KUL0912PEN1?t=one",
            "departure_at": "2026-12-09T08:00:00+08:00",
        },
        {
            "ticket_link": "/KUL0912PEN2?t=two",
            "booking_url": "https://www.aviasales.com/search/KUL0912PEN2?t=two",
            "departure_at": "2026-12-09T10:00:00+08:00",
        },
    ]
    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        lambda *args: offers,
    )

    response = client.get(f"/itinerary/{itinerary_id}/flight-booking")

    assert response.status_code == 302
    assert response.location == f"/itinerary/{itinerary_id}"
    assert "/KUL0912PEN1" not in response.location
    with app.app_context():
        saved = json.loads(Itinerary.query.get(itinerary_id).preferences_json)
    assert "selected_transport_ticket_link" not in saved


def test_saved_ticket_link_mismatch_is_rejected(client, app, monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com/search"
    )
    itinerary_id = _create_itinerary_with_preferences(app, {
        "departure": "Kuala Lumpur",
        "departure_date": "2026-12-09",
        "selected_transport_kind": "flight",
        "selected_transport_confirmed": True,
        "selected_transport_origin": "Johor",
        "selected_transport_destination": "Pulau Pinang",
        "selected_transport_departure_date": "2026-12-09",
        "selected_transport_ticket_link": "/JHB0912PEN1?t=wrong-route",
        "selected_transport_booking_url": "https://www.aviasales.com/search/JHB0912PEN1?t=wrong-route",
    })
    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        lambda *args: (_ for _ in ()).throw(AssertionError("mismatched saved link must not query API")),
    )

    response = client.get(f"/itinerary/{itinerary_id}/flight-booking")

    assert response.status_code == 302
    assert response.location == f"/itinerary/{itinerary_id}"


def test_single_live_result_can_redirect_without_fabricating_link(client, app, monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    monkeypatch.setenv(
        "TRAVELPAYOUTS_AVIASALES_BASE_URL", "https://www.aviasales.com/search"
    )
    itinerary_id = _create_itinerary_with_preferences(app, {
        "departure": "Kuala Lumpur",
        "departure_date": "2026-12-09",
        "selected_transport_kind": "flight",
    })
    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        lambda *args: [{
            "ticket_link": "/KUL0912PEN1?t=real",
            "booking_url": "https://www.aviasales.com/search/KUL0912PEN1?t=real",
            "departure_at": "2026-12-09T08:00:00+08:00",
        }],
    )

    response = client.get(f"/itinerary/{itinerary_id}/flight-booking")

    assert response.status_code == 302
    assert response.location == "https://www.aviasales.com/search/KUL0912PEN1?t=real"


def test_travelpayouts_empty_response_keeps_page_without_flights(client, app, monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        lambda *args: [],
    )

    response = _get_flight_page(client, app)

    assert b"Travelpayouts" not in response.data
    assert b"booking_url" not in response.data
    assert b"Tiada harga penerbangan tersedia pada 2026-12-09" in response.data
    assert b"Flight service is temporarily unavailable" not in response.data


def test_travelpayouts_service_error_keeps_page_available_and_is_distinct(
    client, app, monkeypatch, caplog
):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")

    def raise_provider_error(*args):
        raise RuntimeError("Travelpayouts unavailable")

    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        raise_provider_error,
    )

    with caplog.at_level("ERROR", logger="routes.user_routes"):
        response = _get_flight_page(client, app)

    assert response.status_code == 200
    assert b"Pilih pengangkutan anda" in response.data
    assert b"Perkhidmatan penerbangan tidak tersedia buat sementara waktu" in response.data
    assert b"Tiada harga penerbangan tersedia" not in response.data
    assert "Travelpayouts flight search failed" in caplog.text
    assert "RuntimeError" in caplog.text
    assert "Travelpayouts unavailable" not in caplog.text


def test_existing_flightapi_provider_still_renders_results(client, app, monkeypatch):
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "flightapi")
    monkeypatch.setattr(
        user_routes,
        "get_flightapi_transport_options",
        lambda *args: [{
            "airline": "Existing FlightAPI Airline",
            "price": 150.0,
            "budget": "RM 100-200",
            "flight_number": "FA123",
            "departure_airport": "KUL",
            "departure_time": "2026-12-09T10:00:00",
            "arrival_airport": "PEN",
            "arrival_time": "2026-12-09T11:00:00",
            "stops": 0,
            "is_direct": True,
            "_metadata": {"update_status": "current"},
        }],
    )

    response = _get_flight_page(client, app)

    assert b"Existing FlightAPI Airline" in response.data
    assert b"150.0" in response.data
