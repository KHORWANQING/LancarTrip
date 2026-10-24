import json
from decimal import Decimal

from services.itinerary_service import (
    calculate_itinerary_total_cost,
    domestic_flight_options,
    estimated_domestic_flight_fare,
    generate_itinerary,
    generate_diverse_itineraries,
    get_live_flight_price,
    get_live_bus_options,
    get_transport_search_url,
    has_airport,
    itinerary_option_metadata,
    get_destination_transport_choices,
    get_active_places,
    is_valid_map_coordinate,
    arrange_places,
    itinerary_by_day,
    recommend_transport_options,
    ticket_fee_summary,
)
from models import db
from models.itinerary import Itinerary
from models.place import TourismPlace


class _Place:
    def __init__(self, entrance_fee=None, entrance_fee_ms=None):
        self.entrance_fee = entrance_fee
        self.entrance_fee_ms = entrance_fee_ms


class _Detail:
    def __init__(self, entrance_fee=None):
        self.place = _Place(entrance_fee)


class _Itinerary:
    def __init__(self, *entrance_fees, duration=2):
        self.details = [_Detail(fee) for fee in entrance_fees]
        self.duration = duration
        self.destination = "Pulau Pinang"


def test_calculate_itinerary_total_cost_flight_and_attraction_tickets():
    result = calculate_itinerary_total_cost(
        _Itinerary("RM 20", "RM 15"),
        {"selected_transport_kind": "flight", "selected_transport_estimated_price": 235.57},
    )

    assert result["transport_cost"] == Decimal("235.57")
    assert result["attraction_cost"] == Decimal("35")
    assert result["accommodation_cost"] == Decimal("0")
    assert result["accommodation_status"] == "Belum dianggarkan"
    assert result["total_cost"] == Decimal("270.57")


def test_calculate_itinerary_total_cost_handles_free_attractions():
    result = calculate_itinerary_total_cost(
        _Itinerary("Free", None),
        {"selected_transport_kind": "flight", "selected_transport_estimated_price": 235.57},
    )

    assert result["total_cost"] == Decimal("235.57")


def test_ticket_fee_summary_uses_malaysia_adult_price_and_unknown_conflicts():
    local_and_foreign = _Place(
        "RM 17 adult foreign / RM 12 adult MyKad",
        "RM12 dewasa MyKad / RM17 dewasa asing",
    )
    assert ticket_fee_summary(local_and_foreign) == {
        "status": "paid",
        "amount": Decimal("12"),
        "display": "RM12 dewasa MyKad / RM17 dewasa asing",
        "is_included_in_total": True,
    }

    conflicting = _Place("RM 18", "Berubah; semak pengendali rasmi")
    assert ticket_fee_summary(conflicting)["status"] == "unknown"
    assert ticket_fee_summary(conflicting)["is_included_in_total"] is False

    foreign_only = _Place("RM 17 adult foreign", None)
    assert ticket_fee_summary(foreign_only)["status"] == "unknown"

    free = _Place("Free entry; purchases extra", "Kemasukan percuma; pembelian dibayar berasingan")
    assert ticket_fee_summary(free)["status"] == "free"


def test_unknown_ticket_is_excluded_and_reported_separately():
    item = _Itinerary("RM 12")
    item.details[0].place.entrance_fee_ms = "Berubah; semak pengendali rasmi"

    result = calculate_itinerary_total_cost(item)

    assert result["attraction_cost"] == Decimal("0")
    assert result["unknown_attraction_count"] == 1
    assert result["total_cost"] == Decimal("0")


def test_calculate_itinerary_total_cost_without_flight():
    result = calculate_itinerary_total_cost(_Itinerary("RM 20", "RM 15"), {})

    assert result["total_cost"] == Decimal("35")


def test_calculate_itinerary_total_cost_includes_selected_ground_transport():
    result = calculate_itinerary_total_cost(
        _Itinerary(duration=2),
        {"selected_transport_kind": "ground", "selected_transport_cost": "RM 20-40"},
    )

    assert result["transport_cost"] == Decimal("20")
    assert result["total_cost"] == Decimal("20")


def test_calculate_itinerary_total_cost_without_any_prices():
    result = calculate_itinerary_total_cost(_Itinerary("Free", None), {})

    assert result["accommodation_cost"] == Decimal("0")
    assert result["total_cost"] == Decimal("0")


def test_itinerary_option_metadata_includes_accommodation_in_total():
    result = itinerary_option_metadata(_Itinerary("RM 20", duration=3), "RM 20-50")

    assert result["accommodation_available"] is True
    assert result["accommodation"]["nights"] == 2
    assert result["accommodation"]["booking_url"].startswith(
        "https://www.booking.com/searchresults.html?"
    )
    assert result["accommodation_status"].startswith("Anggaran sementara")
    assert result["accommodation_cost"] == Decimal("640")
    assert result["transport_accommodation_total"] == [Decimal("690"), Decimal("850")]
    assert result["total_cost"] == Decimal("710")


def test_domestic_flight_links_prefill_kuala_lumpur_to_penang():
    options = domestic_flight_options("Kuala Lumpur", "Pulau Pinang", "RM 100-500")

    assert len(options) == 6
    assert options[0]["url"] == "https://www.airasia.com/flights/"
    assert {option["airline"] for option in options} >= {
        "AirAsia", "Malaysia Airlines", "Firefly", "Batik Air Malaysia", "AirBorneo (formerly MASwings)", "Scoot"
    }


def test_estimated_domestic_flight_fare_uses_malaysia_ranges():
    assert estimated_domestic_flight_fare("Pulau Pinang") == "RM 120-350"
    assert estimated_domestic_flight_fare("Unknown destination") == "RM 150-500"


def test_locations_without_airports_do_not_recommend_flights():
    choices = get_destination_transport_choices(
        "Kuala Lumpur", "Cameron Highlands"
    )

    assert choices
    assert all(choice["mode"] != "Flight" for choice in choices)
    assert has_airport("Kuala Lumpur")
    assert has_airport("ipoh")
    assert not has_airport("Cameron Highlands")


def test_get_live_flight_price_uses_env_config_and_falls_back_cleanly(monkeypatch):
    monkeypatch.delenv("FLIGHT_API_KEY", raising=False)
    monkeypatch.delenv("FLIGHT_API_SECRET", raising=False)
    result = get_live_flight_price("Kuala Lumpur", "Pulau Pinang")
    assert result["source"] in {"fallback", "estimated"}
    assert "RM" in result["price"]

    monkeypatch.setenv("FLIGHT_API_KEY", "demo-key")
    monkeypatch.setenv("FLIGHT_API_SECRET", "demo-secret")
    result = get_live_flight_price("Kuala Lumpur", "Pulau Pinang")
    assert result["source"] in {"fallback", "estimated", "amadeus"}


def test_recommend_transport_options_matchs_budget_range():
    low_budget = recommend_transport_options("Kuala Lumpur", "Pulau Pinang", "RM 20-50")
    mid_budget = recommend_transport_options("Kuala Lumpur", "Pulau Pinang", "RM 50-100")
    high_budget = recommend_transport_options("Kuala Lumpur", "Pulau Pinang", "RM 100-200")

    assert any(option["mode"] == "Bus" for option in low_budget)
    assert any(option["mode"] == "KTM" for option in low_budget)
    assert any("redbus.my" in option["url"] for option in low_budget)
    assert any("online.ktmb.com.my" in option["url"] for option in low_budget)
    assert any(option["mode"] == "Bus" for option in mid_budget)
    assert any(option["mode"] == "ETS" for option in mid_budget)
    assert any(option["mode"] == "ETS" for option in high_budget)


def test_get_live_bus_options_uses_configured_api(monkeypatch):
    class Response:
        def read(self):
            return b'{"offers": [{"operator": "Rapid Express", "price": 35, "currency": "MYR", "departure_time": "08:00"}]}'

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setenv("BUS_API_KEY", "test-key")
    monkeypatch.setenv("BUS_API_BASE_URL", "https://bus.example.test")
    monkeypatch.setattr("services.itinerary_service.urlopen", lambda request, timeout: Response())

    options = get_live_bus_options("Kuala Lumpur", "Pulau Pinang", "2026-09-20", "2026-09-22", 2)

    assert options[0]["mode"] == "Bus"
    assert options[0]["estimated_cost"] == "MYR 35"
    assert options[0]["source"] == "bus_api"


def test_bus_booking_url_prefills_trip_details():
    url = get_transport_search_url(
        "Kuala Lumpur", "Pulau Pinang", "Bus", "2026-09-20", "2026-09-22", 3
    )

    assert "from=Kuala+Lumpur" in url
    assert "to=Pulau+Pinang" in url
    assert "onward=2026-09-20" in url
    assert "return=2026-09-22" in url
    assert "passengers=3" in url


def test_recommend_transport_options_falls_back_when_bus_api_unavailable(monkeypatch):
    monkeypatch.delenv("BUS_API_KEY", raising=False)
    monkeypatch.delenv("BUS_API_BASE_URL", raising=False)

    options = recommend_transport_options("Kuala Lumpur", "Pulau Pinang", "RM 20-50")

    assert any(option["mode"] == "Bus" for option in options)
    assert all(option.get("source") != "bus_api" for option in options)


def test_generate_itinerary_creates_day_details(app):
    with app.app_context():
        itinerary, error = generate_itinerary("Pulau Pinang", 2)
        days = itinerary_by_day(itinerary)

    assert error is None
    assert itinerary.destination == "Pulau Pinang"
    assert set(days) == {1, 2}
    assert sum(len(items) for items in days.values()) == 2


def test_generate_itinerary_does_not_save_an_incomplete_trip(app):
    with app.app_context():
        db.session.add(
            TourismPlace(
                place_name="Single Attraction",
                destination="Single Destination",
                category="Nature",
                address="Single Destination",
                operating_hours="Open daily",
                status="active",
            )
        )
        db.session.commit()

        itinerary, error = generate_itinerary("Single Destination", 2)

        assert itinerary is None
        assert error == "Not enough tourism data for the requested trip duration."
        assert not Itinerary.query.filter_by(
            destination="Single Destination"
        ).first()


def test_generate_itinerary_assigns_each_requested_day_without_repeating_places(app):
    with app.app_context():
        itinerary, error = generate_itinerary("Pulau Pinang", 2)
        days = itinerary_by_day(itinerary)
        place_ids = [detail.place_id for detail in itinerary.details]

    assert error is None
    assert all(days.values())
    assert len(place_ids) == len(set(place_ids))


def test_longer_trip_keeps_unmatched_sightseeing_candidates_available(app):
    with app.app_context():
        places = []
        for index in range(3):
            places.append(TourismPlace(
                place_name=f"Culture Place {index}",
                destination="Regression Destination",
                category="Heritage",
                address=f"Culture {index}",
                operating_hours="Open daily",
                status="active",
            ))
        for index in range(6):
            places.append(TourismPlace(
                place_name=f"Nature Place {index}",
                destination="Regression Destination",
                category="Nature",
                address=f"Nature {index}",
                operating_hours="Open daily",
                status="active",
            ))
        db.session.add_all(places)
        db.session.commit()

        candidates = get_active_places(
            "Regression Destination", preferences={"interests": ["Budaya"]}
        )
        itinerary, error = generate_itinerary(
            "Regression Destination", 3,
            preferences={"interests": ["Budaya"]},
        )
        days = itinerary_by_day(itinerary)

    assert error is None
    assert len(candidates) == 9
    assert [len(days[day]) for day in (1, 2, 3)] == [3, 3, 3]


def test_diverse_options_change_attraction_combinations_when_pool_is_large(app):
    with app.app_context():
        db.session.add_all([
            TourismPlace(
                place_name=f"Option Attraction {index}",
                destination="Options Destination",
                category="Heritage",
                address=f"Option address {index}",
                operating_hours="Open daily",
                status="active",
            )
            for index in range(15)
        ])
        db.session.commit()

        options = generate_diverse_itineraries(
            "Options Destination", 3, ["Budaya"]
        )
        signatures = {
            tuple(sorted(detail.place_id for detail in itinerary.details))
            for itinerary, *_ in options
        }

    assert len(options) >= 2
    assert len(signatures) == len(options)


def test_coordinate_is_final_preference_signal_with_same_category(app):
    with app.app_context():
        db.session.add_all([
            TourismPlace(
                place_name="Mapped Heritage Place",
                destination="Test Destination",
                category="Heritage",
                address="Mapped address",
                operating_hours="Open daily",
                latitude="3.1000",
                longitude="101.6000",
                status="active",
            ),
            TourismPlace(
                place_name="Unmapped Heritage Place",
                destination="Test Destination",
                category="Heritage",
                address="Unmapped address",
                operating_hours="Open daily",
                status="active",
            ),
        ])
        db.session.commit()
        places = get_active_places("Test Destination")

    assert [place.place_name for place in places] == [
        "Mapped Heritage Place", "Unmapped Heritage Place"
    ]


def test_coordinate_preference_does_not_override_style_match(app):
    with app.app_context():
        db.session.add_all([
            TourismPlace(
                place_name="Mapped Shopping Place",
                destination="Style Destination",
                category="Shopping",
                address="Mapped address",
                operating_hours="Open daily",
                latitude=3.1,
                longitude=101.6,
                status="active",
            ),
            TourismPlace(
                place_name="Unmapped Nature Place",
                destination="Style Destination",
                category="Nature",
                address="Unmapped address",
                operating_hours="Open daily",
                status="active",
            ),
        ])
        db.session.commit()
        places = get_active_places("Style Destination", style_focus="Santai")

    assert places[0].place_name == "Unmapped Nature Place"


def test_coordinate_preference_does_not_override_budget_group(app):
    with app.app_context():
        db.session.add_all([
            TourismPlace(
                place_name="Mapped Paid Place",
                destination="Budget Destination",
                category="Heritage",
                address="Mapped address",
                operating_hours="Open daily",
                entrance_fee="RM 20",
                latitude=3.1,
                longitude=101.6,
                status="active",
            ),
            TourismPlace(
                place_name="Unmapped Free Place",
                destination="Budget Destination",
                category="Heritage",
                address="Unmapped address",
                operating_hours="Open daily",
                entrance_fee="Free",
                status="active",
            ),
        ])
        db.session.commit()
        places = get_active_places(
            "Budget Destination", preferences={"budget": "low"}
        )

    assert places[0].place_name == "Unmapped Free Place"


def test_coordinate_validation_matches_map_bounds():
    assert is_valid_map_coordinate("5.4148", "100.3377")
    assert is_valid_map_coordinate(1.5, 110.3)
    assert not is_valid_map_coordinate(None, 100)
    assert not is_valid_map_coordinate("", "100")
    assert not is_valid_map_coordinate(0, 0)
    assert not is_valid_map_coordinate(20, 100)
    assert not is_valid_map_coordinate(5, 130)


def test_arrange_places_groups_nearby_mapped_places_by_day(app):
    with app.app_context():
        places = []
        coordinates = [
            ("North A", 3.1000, 101.6000),
            ("North B", 3.1010, 101.6010),
            ("Central A", 3.3000, 101.8000),
            ("Central B", 3.3010, 101.8010),
            ("South A", 3.5000, 102.0000),
            ("South B", 3.5010, 102.0010),
        ]
        for name, latitude, longitude in coordinates:
            place = TourismPlace(
                place_name=name,
                destination="Geo Destination",
                category="Heritage",
                address=name,
                operating_hours="Open daily",
                latitude=latitude,
                longitude=longitude,
                status="active",
            )
            db.session.add(place)
            places.append(place)
        db.session.commit()
        days = arrange_places(places, 3)

    for entries in days.values():
        assert len(entries) == 2
        first, second = entries[0]["place"], entries[1]["place"]
        assert abs(first.latitude - second.latitude) < 0.01
        assert abs(first.longitude - second.longitude) < 0.01


def test_arrange_places_keeps_unmapped_places_without_inventing_coordinates(app):
    with app.app_context():
        places = [
            TourismPlace(
                place_name="Mapped Place",
                destination="No Coordinate Destination",
                category="Heritage",
                address="Mapped",
                operating_hours="Open daily",
                latitude=3.1,
                longitude=101.6,
                status="active",
            ),
            TourismPlace(
                place_name="Unmapped Place",
                destination="No Coordinate Destination",
                category="Heritage",
                address="Unmapped",
                operating_hours="Open daily",
                status="active",
            ),
        ]
        db.session.add_all(places)
        db.session.commit()
        days = arrange_places(places, 1)

    selected = [entry["place"] for entry in days[1]]
    assert len(selected) == 2
    assert any(place.latitude is None and place.longitude is None for place in selected)


def test_regenerated_itinerary_preserves_selected_flight_price(app):
    preferences = {
        "departure": "Johor",
        "departure_date": "2026-09-18",
        "selected_transport_kind": "flight",
        "selected_transport_estimated_price": 235.57,
    }

    with app.app_context():
        itinerary, error = generate_itinerary(
            "Pulau Pinang", 2, preferences=preferences, variant=1
        )
        regenerated, regenerate_error = generate_itinerary(
            "Pulau Pinang", 2, preferences=json.loads(itinerary.preferences_json), variant=2
        )
        saved_preferences = json.loads(regenerated.preferences_json)

    assert error is None
    assert regenerate_error is None
    assert saved_preferences["selected_transport_kind"] == "flight"
    assert saved_preferences["selected_transport_estimated_price"] == 235.57
