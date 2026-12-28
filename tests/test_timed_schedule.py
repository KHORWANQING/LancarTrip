import json
from datetime import date
from types import SimpleNamespace as NS

import pytest

from services.schedule_service import build_timed_schedule, opening_window, visit_duration, schedule_map_points
from services.itinerary_service import schedule_operating_hours


def detail(name="Museum", slot="Morning", duration="2 hours", hours="9 AM-5 PM", day=1, lat=5.4, lng=100.3):
    return NS(day_number=day, suggested_time=slot, place=NS(
        category="Museum", place_name=name, place_name_ms=None, address="Penang", address_ms=None,
        operating_hours=hours, estimated_visit_duration=duration, latitude=lat, longitude=lng))


def item(*details, days=1, departure="2026-10-26"):
    return NS(duration=days, details=list(details), preferences_json=json.dumps({"departure_date": departure}))


@pytest.mark.parametrize("raw,expected", [
    ("1.5 hours", (90, False)), ("1-2 hours", (120, False)),
    ("30–45 minit", (45, False)), ("2 jam", (120, False)),
    (None, (90, True)), ("0 hours", (90, True)), ("all day", (90, True)),
])
def test_durations(raw, expected):
    assert visit_duration(raw) == expected


def test_whole_visit_must_fit_and_can_move_earlier_without_overlap():
    entry = build_timed_schedule(item(detail(slot="Evening")))[1][0]
    assert (entry["start_minutes"], entry["end_minutes"]) == (540, 660)
    assert entry["opening_hours_check"]["status"] == "within_hours"
    entries = build_timed_schedule(item(detail(duration="6 hours"), detail(slot="Evening")))[1]
    assert entries[1]["opening_hours_check"]["status"] == "conflict"
    assert entries[1]["start_minutes"] >= entries[0]["end_minutes"] + 20


def test_waits_for_opening_and_includes_complete_visit():
    entry = build_timed_schedule(item(detail(hours="11 AM-1 PM")))[1][0]
    assert entry["time"] == "11:00–13:00"
    assert entry["waiting_minutes"] == 60
    assert not entry["schedule_conflict"]
    entry = build_timed_schedule(item(detail(hours="11 AM-1 PM", duration="3 hours")))[1][0]
    assert entry["schedule_conflict"]


def test_tour_schedule_attraction_uses_full_day_only_for_recommendation():
    place = NS(operating_hours_ms="Mengikut jadual lawatan", operating_hours="By Tour Schedule")
    assert schedule_operating_hours(place) == "Buka 24 jam"
    fixed = NS(operating_hours_ms="Dengan tempahan / aktiviti berpandu", operating_hours="By Appointment")
    assert schedule_operating_hours(fixed) == "Dengan tempahan / aktiviti berpandu"


def test_meals_and_travel_push_following_stops_and_reset_each_day():
    meal = dict(name="Lunch", address="Penang", sort_time=750, time="Lunch",
                latitude=5.5, longitude=100.4, operating_hours="Open 24 hours")
    schedule = build_timed_schedule(item(detail(duration="4 hours"), detail(slot="Afternoon"),
                                         detail(day=2), days=2), {1: {"meals": [meal]}})
    assert schedule[1][1]["kind"] == "food"
    for previous, following in zip(schedule[1], schedule[1][1:]):
        assert following["start_minutes"] >= previous["end_minutes"] + following["travel_minutes"] + 15
    assert schedule[2][0]["travel_minutes"] == 0
    assert schedule[2][0]["start_minutes"] == 600
    assert schedule[2][0]["travel_date"] == "2026-10-27"
    map_points = schedule_map_points(schedule)
    assert [p["name"] for p in map_points] == ["Museum", "Museum", "Museum"]
    assert [(p["day"], p["sequence"]) for p in map_points] == [(1, 1), (1, 2), (2, 1)]
    assert meal["sort_time"] == 750


def test_timed_schedule_marks_food_on_an_unlisted_weekday_closed():
    meal = dict(
        name="Weekday-only Restaurant",
        address="Penang",
        sort_time=750,
        time="Lunch",
        latitude=5.5,
        longitude=100.4,
        operating_hours="Monday-Friday 9:00 AM-5:00 PM",
        operating_hours_ms="Isnin-Jumaat 9:00 PG-5:00 PTG",
    )

    entry = build_timed_schedule(
        item(departure="2026-10-31"),
        {1: {"meals": [meal]}},
    )[1][0]

    assert entry["opening_hours_check"]["status"] == "conflict"
    assert "tutup pada tarikh" in entry["schedule_warnings"][0]


def test_weekly_closure_requires_date_and_unknown_hours_stay_unknown():
    assert opening_window("9 AM-5 PM; closed Monday", date(2026, 10, 26))[1] == "closed"
    assert opening_window("9 AM-5 PM; tutup Isnin", date(2026, 10, 27))[0] == [(540, 1020)]
    assert opening_window("9 AM-5 PM; closed Monday")[1] == "unknown"
    for hours in ("Approx. 9 AM-5 PM", "9 AM-12 PM / 2 PM-5 PM"):
        assert opening_window(hours, date(2026, 10, 26))[1] == "unknown"
    assert opening_window("Mon-Fri 9 AM-5 PM", date(2026, 10, 26))[1] == "known"
    assert opening_window("Mon-Fri 9 AM-5 PM", date(2026, 10, 31))[1] == "unknown"
    assert opening_window(
        "Mon-Fri 9 AM-5 PM",
        date(2026, 10, 31),
        unlisted_days_closed=True,
    )[1] == "closed"
    assert opening_window("8 PM-2 AM", date(2026, 10, 26))[1] == "known"
    entry = build_timed_schedule(item(detail(hours="9 AM-5 PM; closed Monday")))[1][0]
    assert entry["schedule_conflict"]
    assert "tutup pada tarikh" in entry["schedule_warnings"][0]


def test_unknown_coordinates_duration_and_day_overflow_are_visible():
    schedule = build_timed_schedule(item(detail(duration="12 hours", hours="Open 24 hours"),
                                         detail(slot="Evening", duration=None, lat=None)))
    entry = schedule[1][1]
    assert entry["travel_status"] == "unknown"
    assert entry["travel_minutes"] == 30
    assert entry["duration_default"]
    assert entry["schedule_conflict"]
    assert any("21:00" in w for w in entry["schedule_warnings"])


def test_reading_schedule_does_not_mutate_saved_plan_and_is_repeatable():
    plan = item(detail(slot="Evening"))
    before = (plan.preferences_json, plan.details[0].suggested_time)
    assert build_timed_schedule(plan) == build_timed_schedule(plan)
    assert (plan.preferences_json, plan.details[0].suggested_time) == before


def test_html_final_and_pdf_share_schedule_without_modifying_database(app, client, monkeypatch):
    from models import db
    from models.itinerary import Itinerary, ItineraryDetail
    from models.place import TourismPlace
    import routes.user_routes as routes

    monkeypatch.setattr(routes, "get_live_flight_price", lambda *a, **k: {"price": 0})
    monkeypatch.setattr(routes, "food_plan_for_destination", lambda *a, **k: ([], 0, 0))
    app.config["GOOGLE_MAPS_API_KEY"] = ""
    paragraphs = []
    original_paragraph = routes.Paragraph

    def record_paragraph(text, *args, **kwargs):
        paragraphs.append(text)
        return original_paragraph(text, *args, **kwargs)

    monkeypatch.setattr(routes, "Paragraph", record_paragraph)
    with app.app_context():
        place = TourismPlace(place_name="Early Museum", destination="Penang", category="Museum",
                             address="Penang", operating_hours="9 AM-5 PM", estimated_visit_duration="2 hours")
        plan = Itinerary(destination="Penang", duration=1, preferences_json='{"departure_date":"2026-10-26"}')
        plan.details = [ItineraryDetail(place=place, day_number=1, sequence_number=1, suggested_time="Evening")]
        db.session.add(plan)
        db.session.commit()
        for suffix in ("", "/final"):
            response = client.get(f"/itinerary/{plan.id}{suffix}")
            assert response.status_code == 200
            body = response.get_data(as_text=True)
            assert "09:00–11:00" in body
            assert "2026-10-26" in body
        response = client.get(f"/itinerary/{plan.id}/download")
        assert response.status_code == 200
        assert response.data.startswith(b"%PDF")
        assert any("09:00–11:00: Early Museum" in p for p in paragraphs)
        db.session.expire_all()
        assert plan.details[0].suggested_time == "Evening"
