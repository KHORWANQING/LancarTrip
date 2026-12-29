import html
import json
import re

import pytest

from models import db
from models.itinerary import Itinerary
from models.place import TourismPlace
from services import travelpayouts_booking_service as booking
from services.itinerary_service import generate_itinerary, is_valid_map_coordinate
from services.travelpayouts_graphql_adapter import TravelpayoutsAuthenticationError


@pytest.mark.parametrize("destination,code", [
    ("Pulau Pinang", "PEN"), ("Sabah", "BKI"), ("Kota Kinabalu", "BKI"),
    ("Sarawak", "KCH"), ("Kuching", "KCH"), ("Kuching, Sarawak", "KCH"),
])
def test_plan_flights(client, app, monkeypatch, caplog, destination, code):
    caplog.set_level("INFO", logger=app.logger.getChild("flights").name)
    monkeypatch.setenv("FLIGHT_API_PROVIDER", " travelpayouts ")
    monkeypatch.setenv("TRAVELPAYOUTS_API_TOKEN", "private-test-token")
    item = Itinerary(destination=destination, duration=1, preferences_json=json.dumps({
        "departure": "Kuala Lumpur", "departure_date": "2099-01-11",
    }))
    db.session.add(item)
    db.session.commit()
    url = f"/itinerary-options?ids={item.id}"
    queries = []

    def request(query, api_token=None):
        queries.append(query)
        return {"data": {"prices_one_way": [
            {"departure_at": "2099-01-11T10:00:00+08:00", "value": 123.45},
            {"departure_at": "2099-01-12T10:00:00+08:00", "value": 99},
        ]}}

    monkeypatch.setattr(booking, "request_travelpayouts_prices_one_way", request)
    page = client.get(url).get_data(as_text=True)
    assert len(queries) == 1
    assert f"provider=travelpayouts token_present=True route=KUL-{code} date=2099-01-11 action=lookup" in caplog.text
    assert f"Travelpayouts KUL-{code} offers=1" in caplog.text
    assert "Flight card=1 flight_available=True selected=Flight" in caplog.text
    assert 'origin: "KUL"' in queries[0] and f'destination: "{code}"' in queries[0]
    assert 'depart_dates: "2099-01-11"' in queries[0]
    assert "MYR 123.45" in page
    assert "Harga rujukan Travelpayouts" not in page
    assert "Harga masa nyata" not in page
    assert "Pautan tempahan tidak tersedia" not in page
    assert "Pilihan pengangkutan tersedia" not in page
    assert page.count("transport-primary") == 1
    assert "KLIA / KLIA2" in page and f"({code})" in page
    assert "Bas Ekspres" not in page
    assert "Kereta Api Laju ETS" not in page

    monkeypatch.setattr(booking, "request_travelpayouts_prices_one_way",
                        lambda *args, **kwargs: {"data": {"prices_one_way": []}})
    page = client.get(url).get_data(as_text=True)
    assert "Tiada penerbangan masa nyata" not in page
    assert "MYR 123.45" not in page
    assert f"Travelpayouts KUL-{code} offers=0" in caplog.text
    assert "Flight card=1 flight_available=False" in caplog.text
    assert "Bas Ekspres" not in page

    def fail(*args, **kwargs):
        raise TravelpayoutsAuthenticationError("private response")

    monkeypatch.setattr(booking, "request_travelpayouts_prices_one_way", fail)
    page = client.get(url).get_data(as_text=True)
    assert "Tiada penerbangan masa nyata" not in page
    assert "TravelpayoutsAuthenticationError" in caplog.text
    assert "private response" not in caplog.text
    assert "private-test-token" not in caplog.text
    assert "Bas Ekspres" not in page
    assert ("Kereta Api Laju ETS" in page) == (code == "PEN")


def test_prepare_places_and_render_map(app, client, monkeypatch):
    monkeypatch.setattr("routes.user_routes.get_live_flight_price", lambda *args: {"price": 0})
    runner = app.test_cli_runner()
    TourismPlace.query.delete()
    db.session.commit()
    assert runner.invoke(args=["prepare-places"]).exit_code == 0
    count = TourismPlace.query.count()
    item, error = generate_itinerary("Pulau Pinang", 3, preferences={"departure_date": "2099-01-11"})
    assert not error
    first, second = [detail.place for detail in item.details[:2]]
    first.latitude = first.longitude = None
    second.latitude, second.longitude = 5.411, 100.311
    db.session.commit()
    assert runner.invoke(args=["prepare-places"]).exit_code == 0
    assert TourismPlace.query.count() == count
    assert (second.latitude, second.longitude) == (5.411, 100.311)
    page = client.get(f"/itinerary/{item.id}").get_data(as_text=True)
    points = json.loads(html.unescape(re.search(r"data-map-points='([^']+)'", page)[1]))
    assert len(points) == 9
    assert all(is_valid_map_coordinate(p["latitude"], p["longitude"]) for p in points)


def test_low_budget_ktm_summary(client, monkeypatch):
    monkeypatch.setattr("services.itinerary_service.get_live_flight_price", lambda *args: {})
    item = Itinerary(destination="Pulau Pinang", duration=1, preferences_json=json.dumps({
        "departure": "Kuala Lumpur", "transport_budget": "RM 20-50",
    }))
    db.session.add(item)
    db.session.commit()
    page = client.get(f"/itinerary-options?ids={item.id}").get_data(as_text=True)
    assert "Kereta Api KTM" in page
    assert "RM 50" in page


def test_penang_three_days_offers_distinct_schedules_and_transport(app, client, monkeypatch):
    TourismPlace.query.delete()
    db.session.commit()
    assert app.test_cli_runner().invoke(args=["prepare-places"]).exit_code == 0
    response = client.post("/ai-dialog/generate", json={
        "departure": "Kuala Lumpur", "destination": "Pulau Pinang",
        "duration": 3, "travel_styles": ["Pengembaraan", "Membeli-belah"],
        "departure_date": "2099-01-05",
    })
    url = response.get_json()["redirect_url"]
    items = Itinerary.query.all()
    routes = {tuple((d.day_number, d.place_id) for d in item.details) for item in items}
    assert len(routes) == len(items) == 3
    assert all(len(route) == 9 for route in routes)

    monkeypatch.setattr("services.itinerary_service.get_live_flight_price", lambda *args: {})
    page = client.get(url).get_data(as_text=True)
    assert page.count("transport-primary") == 3
    assert "Kereta Api Laju ETS" in page and "Bas Ekspres" in page
    assert "Tiada penerbangan masa nyata" not in page

    monkeypatch.setattr("services.itinerary_service.get_live_flight_price", lambda *args: {
        "source": "travelpayouts", "price_type": "cached", "price": "MYR 125.38",
    })
    page = client.get(url).get_data(as_text=True)
    assert page.count("transport-primary") == 3
    assert page.count("MYR 125.38") == 1
    assert page.count("Kereta Api Laju ETS") == page.count("Bas Ekspres") == 1


def test_flight_diagnostics_skipped_route_and_missing_token(app, monkeypatch, caplog):
    from services.itinerary_service import get_destination_transport_choices

    caplog.set_level("INFO", logger=app.logger.getChild("flights").name)
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    monkeypatch.delenv("TRAVELPAYOUTS_API_TOKEN", raising=False)
    get_destination_transport_choices(destination="Cameron Highlands")
    assert "action=skip_unsupported_route" in caplog.text
    assert "missing API credentials" not in caplog.text
    get_destination_transport_choices(destination="Pulau Pinang", departure_date="2099-01-11")
    assert "token_present=False route=KUL-PEN" in caplog.text
    assert "Travelpayouts missing API credentials" in caplog.text
