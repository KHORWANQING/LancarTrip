from types import SimpleNamespace

import pytest

from models import db
from models.itinerary import Itinerary, ItineraryDetail
from models.place import TourismPlace
from services.itinerary_service import (
    check_attraction_opening_hours,
    calculate_itinerary_total_cost,
    itinerary_schedule_by_day,
)


@pytest.mark.parametrize("hours,minutes,status", [
    ("9:00 AM–5:00 PM", 14 * 60, "within_hours"),
    ("9:00 AM–5:00 PM", 9 * 60, "within_hours"),
    ("9:00 AM–5:00 PM", 17 * 60, "conflict"),
    ("9:00 AM–5:00 PM", 18 * 60, "conflict"),
    ("11 AM - 5 PM", 10 * 60, "conflict"),
    ("09:00 - 17:00", 14 * 60, "within_hours"),
    ("12:00 AM - 12:00 PM", 0, "within_hours"),
    ("12:00 AM - 12:00 PM", 12 * 60, "conflict"),
    ("Open 24 hours / 24 jam", 17 * 60, "within_hours"),
    ("Buka 24 jam", 0, "within_hours"),
    ("Open daily", 14 * 60, "unknown"),
    ("Check official operator website", 14 * 60, "unknown"),
    ("Approx. 9:00 AM–5:00 PM", 14 * 60, "unknown"),
    ("Mon-Fri 9:00 AM–5:00 PM", 14 * 60, "unknown"),
    ("9:00 AM–5:00 PM; closed Monday", 14 * 60, "unknown"),
    ("9 AM-12 PM / 2 PM-5 PM", 14 * 60, "unknown"),
    ("Open 24 hours except Monday", 14 * 60, "unknown"),
    ("8 PM-2 AM", 23 * 60, "unknown"),
    ("09:00-09:00", 10 * 60, "unknown"),
    ("9:60 AM-5 PM", 14 * 60, "unknown"),
    ("25:00-26:00", 14 * 60, "unknown"),
    ("9-5", 14 * 60, "unknown"),
    (None, 14 * 60, "unknown"),
    ("", 14 * 60, "unknown"),
    ("Open 24 hours", None, "unknown"),
])
def test_only_explicit_hours_are_classified(hours, minutes, status):
    assert check_attraction_opening_hours(hours, minutes)["status"] == status


def test_time_check_preserves_places_times_meals_and_costs():
    details = [SimpleNamespace(
        day_number=1, suggested_time=time,
        place=SimpleNamespace(category="Museum", entrance_fee="RM 12",
                              operating_hours="9 AM-5 PM"),
    ) for time in ("Morning", "Afternoon", "Evening")]
    item = SimpleNamespace(duration=1, details=details)
    before = calculate_itinerary_total_cost(item)
    meal = {"sort_time": 750, "time": "Tengah hari"}
    entries = itinerary_schedule_by_day(item, {1: {"meals": [meal]}})[1]
    assert [e["detail"] for e in entries if e["kind"] == "place"] == details
    assert [d.suggested_time for d in details] == ["Morning", "Afternoon", "Evening"]
    assert entries[1]["meal"] is meal
    assert "opening_hours_check" not in entries[1]
    assert entries[-1]["opening_hours_check"]["status"] == "conflict"
    assert calculate_itinerary_total_cost(item) == before
    details[0].suggested_time = "Unspecified"
    assert itinerary_schedule_by_day(item)[1][0]["opening_hours_check"]["status"] == "unknown"


@pytest.mark.parametrize("suffix", ["", "/final"])
def test_pages_render_gallery_conflict_and_unknown_hours(app, client, monkeypatch, suffix):
    # No flight API calls and no access to the business database.
    monkeypatch.setattr("routes.user_routes.get_live_flight_price",
                        lambda *a, **k: {"price": 0, "price_type": "estimated"})
    with app.app_context():
        gallery = TourismPlace(
            place_name="Penang State Art Gallery", destination="Pulau Pinang",
            category="Museum", address="Penang", operating_hours="9:00 AM–5:00 PM",
            entrance_fee="RM 12", status="active",
        )
        unknown = TourismPlace(
            place_name="Unverified museum", destination="Pulau Pinang",
            category="Museum", address="Penang", operating_hours="Check official website",
            status="active",
        )
        item = Itinerary(destination="Pulau Pinang", duration=3, preferences_json="{}")
        item.details = [
            ItineraryDetail(day_number=2, sequence_number=1, suggested_time="Afternoon", place=unknown),
            ItineraryDetail(day_number=2, sequence_number=2, suggested_time="Evening", place=gallery),
        ]
        db.session.add(item)
        db.session.commit()
        item_id = item.id
        response = client.get(f"/itinerary/{item_id}{suffix}")
        assert response.status_code == 200
        body = response.get_data(as_text=True)
        assert 'data-opening-status="conflict"' in body
        assert "Waktu cadangan: 17:00" in body
        assert "Waktu lawatan bertindih dengan waktu tutup." in body
        assert 'data-opening-status="unknown"' in body
        assert "Waktu operasi belum disahkan." in body
        db.session.expire_all()
        saved = db.session.get(Itinerary, item_id)
        assert saved.preferences_json == "{}"
        assert [(d.day_number, d.suggested_time) for d in saved.details] == [
            (2, "Afternoon"), (2, "Evening")]
        assert saved.details[1].place.entrance_fee == "RM 12"
