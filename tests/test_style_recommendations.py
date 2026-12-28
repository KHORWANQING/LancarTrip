from types import SimpleNamespace

import pytest

from models import db
from models.itinerary import Itinerary
from models.place import TourismPlace
from services.ai_dialog_service import normalize_dialog_data, validate_selection
from services.itinerary_service import arrange_places, generate_itinerary, get_active_places
from services.place_style_service import classify_place_styles


@pytest.mark.parametrize("style", ["Alam Semula Jadi", "alam"])
def test_nature_selection_survives_dialog_and_validation(app, style):
    payload = {
        "destination": "Pulau Pinang", "departure": "Kuala Lumpur",
        "duration": 1, "departure_date": "2099-10-23", "travel_styles": [style],
    }
    with app.app_context():
        assert normalize_dialog_data(payload)["travel_styles"] == ["Alam Semula Jadi"]
        assert validate_selection(payload)["travel_styles"] == ["Alam Semula Jadi"]


@pytest.mark.parametrize("name,category,description,expected", [
    ("Penang State Museum @ Farquhar Street", "Museum", "Muzium di pusat bandar Pulau Pinang", {"Budaya"}),
    ("Seni Jalanan Pulau Pinang", "Heritage", "Street art in George Town", {"Budaya"}),
    ("Penang Hill", "Nature", "Views of the city centre and Jalan Bandar below", {"Alam Semula Jadi"}),
    ("SkyAvenue", "Shopping", "Near a theme park in the highlands", {"Membeli-belah"}),
    ("Armenian Street", "Heritage", "Historic street", {"Budaya", "Jalan Bandar"}),
    ("Water Park", "Theme Park", "Family water slides", {"Keluarga"}),
    ("3D Trick Art Museum", "Museum", "Interactive optical illusion scenes", {"Budaya", "Keluarga"}),
    ("Forest Sanctuary", "Nature", "Hiking trails in a wildlife sanctuary", {"Alam Semula Jadi", "Pengembaraan"}),
    ("Unknown Place", "Other", "Located in a city centre near a mall", set()),
])
def test_classification_uses_attraction_identity_not_surroundings(name, category, description, expected):
    place = SimpleNamespace(place_name=name, category=category, description=description)
    assert set(classify_place_styles(place)) == expected


def seed_style_places():
    places = [
        TourismPlace(place_name=name, destination="Style Destination", category=category,
                     address=name, operating_hours="10:00-22:00", status="active")
        for name, category in [
            ("Armenian Street", "Heritage"), ("Historic Square", "Heritage"),
            ("History Museum", "Museum"), ("Hill Forest", "Nature"),
            ("Night Market", "Shopping"), ("City Mall", "Shopping"),
        ]
    ]
    # A coordinate must not promote a related street above an unmapped mall.
    places[0].latitude, places[0].longitude = 3.1, 101.6
    db.session.add_all(places)
    db.session.commit()
    return places


@pytest.mark.parametrize("variant", [0, 1, 2, 5])
def test_shopping_options_keep_both_shops_and_only_related_supplements(app, variant):
    with app.app_context():
        seed_style_places()
        prefs = {"travel_styles": ["Membeli-belah"]}
        candidates = get_active_places("Style Destination", preferences=prefs)
        assert {p.place_name for p in candidates[:2]} == {"Night Market", "City Mall"}
        itinerary, error = generate_itinerary("Style Destination", 1, preferences=prefs, variant=variant)
        assert error is None
        names = {d.place.place_name for d in itinerary.details}
        assert {"Night Market", "City Mall"} <= names
        assert len(names) == 3


@pytest.mark.parametrize("focus", ["Budaya", "Membeli-belah"])
def test_multiple_styles_are_represented_and_focus_changes_balance(app, focus):
    with app.app_context():
        seed_style_places()
        prefs = {"travel_styles": ["Budaya", "Membeli-belah"], "style_focus": focus}
        candidates = get_active_places("Style Destination", preferences=prefs)
        schedule = arrange_places(candidates, 1, prefs)
        tags = [set(classify_place_styles(entry["place"])) for entry in schedule[1]]
        assert sum(focus in tag for tag in tags) == 2
        other = "Budaya" if focus == "Membeli-belah" else "Membeli-belah"
        assert sum(other in tag for tag in tags) == 1


def test_missing_direct_style_uses_destination_fallback(client, app):
    with app.app_context():
        # A promenade is a valid supplement, but cannot substantiate a shopping trip alone.
        db.session.add(TourismPlace(place_name="Esplanade", destination="Pulau Pinang",
                                   category="City Walk", address="Waterfront", operating_hours="24 hours", status="active"))
        db.session.commit()
        count_before = Itinerary.query.count()
    response = client.post("/ai-dialog/generate", json={
        "destination": "Pulau Pinang", "departure": "Kuala Lumpur", "duration": 1,
        "departure_date": "2099-10-23", "travel_styles": ["Membeli-belah"],
    })
    assert response.status_code == 200
    assert response.json["redirect_url"]
    with app.app_context():
        assert Itinerary.query.count() > count_before


def test_generate_route_passes_departure_date_to_dynamic_builder(client, monkeypatch):
    received = {}

    def fake_generate_diverse_itineraries(
        destination,
        duration,
        travel_styles,
        user_id=None,
        dietary_preferences=None,
        departure_date=None,
    ):
        received["departure_date"] = departure_date
        return []

    monkeypatch.setattr(
        "services.itinerary_service.generate_diverse_itineraries",
        fake_generate_diverse_itineraries,
    )
    response = client.post("/ai-dialog/generate", json={
        "destination": "Pulau Pinang",
        "departure": "Kuala Lumpur",
        "duration": 1,
        "departure_date": "2099-12-14",
        "travel_styles": ["Budaya"],
    })

    assert response.status_code == 422
    assert received["departure_date"] == "2099-12-14"


def test_generate_route_fallback_keeps_departure_date_in_preferences(client, monkeypatch):
    received_preferences = []

    def fail_generate_diverse_itineraries(*args, **kwargs):
        raise RuntimeError("force fallback path")

    def fake_generate_itinerary(
        destination, duration, user_id=None, saved=False, preferences=None, variant=0
    ):
        received_preferences.append(preferences)
        return None, "no available attraction"

    monkeypatch.setattr(
        "services.itinerary_service.generate_diverse_itineraries",
        fail_generate_diverse_itineraries,
    )
    monkeypatch.setattr(
        "routes.user_routes.generate_itinerary",
        fake_generate_itinerary,
    )
    response = client.post("/ai-dialog/generate", json={
        "destination": "Pulau Pinang",
        "departure": "Kuala Lumpur",
        "duration": 1,
        "departure_date": "2099-12-14",
        "travel_styles": ["Budaya"],
    })

    assert response.status_code == 422
    assert len(received_preferences) == 3
    assert all(
        preferences["departure_date"] == "2099-12-14"
        for preferences in received_preferences
    )


def test_food_experience_is_sightseeing_while_restaurants_stay_in_meal_plan(app):
    with app.app_context():
        db.session.add_all([
            TourismPlace(place_name="Food Museum", destination="Food Destination", category="Food-themed Museum",
                         address="Museum address", operating_hours="10:00-18:00", status="active"),
            TourismPlace(place_name="Cafe", destination="Food Destination", category="Restaurant",
                         address="Cafe address", operating_hours="10:00-18:00", status="active"),
        ])
        db.session.commit()
        places = get_active_places("Food Destination", {"travel_styles": ["Makanan"]})
        assert [place.place_name for place in places] == ["Food Museum"]


def test_family_and_shopping_trip_keeps_direct_matches_across_all_variants(app):
    with app.app_context():
        seed_style_places()
        db.session.add_all([
            TourismPlace(place_name=name, destination="Style Destination", category=category,
                         address=name, operating_hours="10:00-18:00", status="active")
            for name, category in [("Science Centre", "Science Centre"), ("Water Park", "Theme Park")]
        ])
        db.session.commit()
        for focus in ("Keluarga", "Membeli-belah"):
            for variant in (0, 1, 5):
                prefs = {"travel_styles": ["Keluarga", "Membeli-belah"], "style_focus": focus}
                itinerary, error = generate_itinerary("Style Destination", 3, preferences=prefs, variant=variant)
                assert error is None
                names = {d.place.place_name for d in itinerary.details}
                assert {"Night Market", "City Mall", "Science Centre", "Water Park"} <= names
                # Direct family/shopping matches remain preferred, while
                # unrelated places may fill the remaining multi-day slots.
                assert len(names) >= 7
