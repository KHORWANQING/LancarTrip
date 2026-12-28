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
    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    monkeypatch.setenv("TRAVELPAYOUTS_API_TOKEN", "test")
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
    assert "Tiada penerbangan masa nyata" in page
    assert "MYR 123.45" not in page
    assert "Bas Ekspres" not in page

    def fail(*args, **kwargs):
        raise TravelpayoutsAuthenticationError("private response")

    monkeypatch.setattr(booking, "request_travelpayouts_prices_one_way", fail)
    page = client.get(url).get_data(as_text=True)
    assert "Tiada penerbangan masa nyata" in page
    assert "TravelpayoutsAuthenticationError" in caplog.text
    assert "private response" not in caplog.text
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
