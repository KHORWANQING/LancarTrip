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
    ("9:00 PG–5:00 PTG", 14 * 60, "within_hours"),
    ("9:00 PG–5:00 PTG", 17 * 60, "conflict"),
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


def test_schedule_checks_the_same_hours_source_that_the_card_displays():
    place = SimpleNamespace(
        place_name="Khoo Kongsi",
        category="Heritage",
        operating_hours="Approx. 9:00 AM–5:00 PM",
        operating_hours_ms="9:00 PG–5:00 PTG",
    )
    item = SimpleNamespace(
        duration=1,
        details=[SimpleNamespace(day_number=1, suggested_time="Evening", place=place)],
    )
    entry = itinerary_schedule_by_day(item)[1][0]
    assert entry["operating_hours"] == "9:00 PG–5:00 PTG"
    assert entry["opening_hours_check"]["status"] == "conflict"


def _detail(name, slot, day=1, hours="9 AM-5 PM"):
    return SimpleNamespace(
        day_number=day, suggested_time=slot,
        place=SimpleNamespace(place_name=name, place_name_ms=None,
                              category="Museum", entrance_fee="RM 12",
                              operating_hours=hours),
    )


def test_candidates_report_free_and_all_occupied_slots_only_on_same_day():
    target = _detail("Target", "Evening")
    occupants = [_detail("A", "Afternoon"), _detail("B", "Afternoon")]
    other_day = _detail("Other day", "Morning", day=2)
    item = SimpleNamespace(duration=2, details=[target, *occupants, other_day])
    before = [(d.day_number, d.suggested_time, d.place.place_name) for d in item.details]
    costs = calculate_itinerary_total_cost(item)
    schedule = itinerary_schedule_by_day(item)
    candidates = next(e for e in schedule[1] if e["detail"] is target)["opening_candidates"]
    assert [c["slot"] for c in candidates] == ["Morning", "Afternoon"]
    assert candidates[0]["clock"] == "10:00"
    assert candidates[0]["occupied"] is False
    assert candidates[0]["occupants"] == []
    assert candidates[1]["occupied"] is True
    assert [p["name"] for p in candidates[1]["occupants"]] == ["A", "B"]
    assert [(d.day_number, d.suggested_time, d.place.place_name) for d in item.details] == before
    assert calculate_itinerary_total_cost(item) == costs
    assert itinerary_schedule_by_day(item) == schedule


@pytest.mark.parametrize("hours,slot,status,expected", [
    ("9 AM-5 PM", "Evening", "conflict", ["Morning", "Afternoon"]),
    ("11:00-18:00", "Morning", "conflict", ["Afternoon", "Evening"]),
    ("11:00-13:00", "Evening", "conflict", []),
    ("Check official website", "Evening", "unknown", None),
    ("Approx. 9 AM-5 PM", "Evening", "unknown", None),
    ("Mon-Fri 9 AM-5 PM", "Evening", "unknown", None),
    ("9 AM-12 PM / 2 PM-5 PM", "Evening", "unknown", None),
    ("8 PM-2 AM", "Evening", "unknown", None),
    (None, "Evening", "unknown", None),
    ("9 AM-5 PM", "Unspecified", "unknown", None),
    ("9 AM-5 PM", "Morning", "within_hours", None),
    ("Open 24 hours", "Evening", "within_hours", None),
])
def test_candidate_generation_requires_known_conflict(hours, slot, status, expected):
    item = SimpleNamespace(duration=1, details=[_detail("Target", slot, hours=hours)])
    entry = itinerary_schedule_by_day(item)[1][0]
    assert entry["opening_hours_check"]["status"] == status
    if expected is None:
        assert "opening_candidates" not in entry
    else:
        assert [c["slot"] for c in entry["opening_candidates"]] == expected


@pytest.mark.parametrize("suffix", ["", "/final"])
@pytest.mark.parametrize("hours,status", [
    ("9:00 AM–5:00 PM", "conflict"),
    ("11:00–13:00", "no_candidates"),
    ("Approx. 9 AM-5 PM", "unknown"),
])
def test_pages_render_gallery_conflict_and_unknown_hours(app, client, monkeypatch, suffix, hours, status):
    # No flight API calls and no access to the business database.
    monkeypatch.setattr("routes.user_routes.get_live_flight_price",
                        lambda *a, **k: {"price": 0, "price_type": "estimated"})
    with app.app_context():
        gallery = TourismPlace(
            place_name="Penang State Art Gallery", destination="Pulau Pinang",
            category="Museum", address="Penang", operating_hours=hours,
            entrance_fee="RM 12", status="active",
        )
        unknown = TourismPlace(
            place_name="Unverified museum", place_name_ms="Muzium Belum Disahkan", destination="Pulau Pinang",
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
        if status == "unknown":
            assert "Waktu cadangan: 17:00" not in body
            assert 'class="opening-hours-candidates' not in body
            assert 'data-opening-status="conflict"' not in body
        else:
            assert "Waktu cadangan: 17:00" in body
            assert 'data-opening-status="conflict"' in body
            assert "Waktu lawatan bertindih dengan waktu tutup." in body
            # Only the conflicting attraction receives suggestions, not the unknown one.
            assert body.count('class="opening-hours-candidates') == 1
            assert "Masa perjalanan dan tempoh lawatan masih perlu disemak." in body
            if status == "no_candidates":
                assert "Tiada cadangan dalam slot pagi, tengah hari atau malam" in body
                assert "Belum diperuntukkan kepada tarikan lain." not in body
            else:
                assert "Pagi (10:00)" in body
                assert "Tengah hari (14:00)" in body
                assert "Belum diperuntukkan kepada tarikan lain." in body
                assert "Sudah diperuntukkan kepada:" in body
                assert "Muzium Belum Disahkan." in body
        db.session.expire_all()
        saved = db.session.get(Itinerary, item_id)
        assert saved.preferences_json == "{}"
        assert [(d.day_number, d.suggested_time) for d in saved.details] == [
            (2, "Afternoon"), (2, "Evening")]
        assert saved.details[1].place.entrance_fee == "RM 12"


def test_pages_hide_normal_and_unknown_opening_statuses(app, client, monkeypatch):
    monkeypatch.setattr(
        "routes.user_routes.get_live_flight_price",
        lambda *a, **k: {"price": 0, "price_type": "estimated"},
    )
    with app.app_context():
        normal = TourismPlace(
            place_name="Normal museum", destination="Pulau Pinang",
            category="Museum", address="Penang",
            operating_hours="9:00 AM–5:00 PM",
            operating_hours_ms="9:00 PG–5:00 PTG", status="active",
        )
        unknown = TourismPlace(
            place_name="Unknown museum", destination="Pulau Pinang",
            category="Museum", address="Penang",
            operating_hours="Check official website",
            operating_hours_ms="Semak laman web rasmi", status="active",
        )
        item = Itinerary(destination="Pulau Pinang", duration=1, preferences_json="{}")
        item.details = [
            ItineraryDetail(day_number=1, sequence_number=1, suggested_time="Afternoon", place=normal),
            ItineraryDetail(day_number=1, sequence_number=2, suggested_time="Morning", place=unknown),
        ]
        db.session.add_all([normal, unknown, item])
        db.session.commit()
        body = client.get(f"/itinerary/{item.id}").get_data(as_text=True)
        assert 'data-opening-status="within_hours"' not in body
        assert 'data-opening-status="unknown"' not in body
        assert "Waktu cadangan berada dalam waktu operasi" not in body
        assert "Waktu operasi belum disahkan" not in body
