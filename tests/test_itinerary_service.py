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
from models.itinerary import Itinerary, ItineraryDetail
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


def test_calculate_itinerary_total_cost_combines_transport_tickets_and_accommodation():
    result = calculate_itinerary_total_cost(
        _Itinerary("RM 20", "Free"),
        {
            "selected_transport_kind": "ground",
            "selected_transport_cost": "RM 50",
            "selected_accommodation_cost": "RM 640",
            "selected_accommodation_status": "Anggaran sementara",
        },
    )

    assert result["transport_cost"] == Decimal("50")
    assert result["attraction_cost"] == Decimal("20")
    assert result["accommodation_cost"] == Decimal("640")
    assert result["total_cost"] == Decimal("710")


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


def test_itinerary_recommends_live_melaka_flight(monkeypatch):
    monkeypatch.setattr(
        "services.itinerary_service.get_live_flight_price",
        lambda *args, **kwargs: {
            "price": "MYR 505.93",
            "source": "travelpayouts",
            "url": "https://www.aviasales.com/example",
        },
    )
    itinerary = _Itinerary()
    itinerary.destination = "Melaka"

    result = itinerary_option_metadata(
        itinerary,
        "RM 50-100",
        plan_index=1,
        origin="Kuala Lumpur",
        departure_date="2099-12-24",
    )

    assert result["transport"]["mode"] == "Flight"
    assert result["transport"]["arrival_station"] == "Lapangan Terbang Batu Berendam (MKZ)"
    assert result["transport"]["estimated_cost"] == "MYR 505.93"


def test_fallback_flight_fare_is_not_presented_without_bookable_link(monkeypatch):
    monkeypatch.setattr(
        "services.itinerary_service.get_live_flight_price",
        lambda *args, **kwargs: {
            "price": "RM 150-500",
            "source": "fallback",
            "price_type": "estimated",
            "currency": "MYR",
        },
    )
    choices = get_destination_transport_choices(
        "Kangar", "Selangor", "2026-12-18", "2026-12-20"
    )

    assert all(choice["mode"] != "Flight" for choice in choices)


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


def test_east_malaysia_routes_do_not_fall_back_to_ground_transport():
    for destination in ("Sabah", "Sarawak"):
        assert recommend_transport_options("Kuala Lumpur", destination, "RM 20-500") == []

    assert recommend_transport_options("Sabah", "Kuala Lumpur", "RM 20-500") == []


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


def test_diverse_itineraries_choose_different_style_eligible_subsets(app):
    with app.app_context():
        db.session.add_all([
            TourismPlace(
                place_name=f"Family Theme Park {index}",
                destination="Variant Subset Destination",
                category="Theme Park",
                address=f"Family address {index}",
                operating_hours="Open daily",
                status="active",
            )
            for index in range(5)
        ])
        db.session.commit()

        options = generate_diverse_itineraries(
            "Variant Subset Destination",
            3,
            ["Keluarga"],
            departure_date="2026-12-07",
        )
        option_ids = [
            {detail.place_id for detail in itinerary.details}
            for itinerary, *_ in options
        ]
        option_preferences = [
            json.loads(itinerary.preferences_json) for itinerary, *_ in options
        ]
        all_ids = {
            place.id
            for place in TourismPlace.query.filter_by(
                destination="Variant Subset Destination",
                status="active",
            )
        }

    assert len(options) == 3
    assert all(len(place_ids) == 4 for place_ids in option_ids)
    assert len({frozenset(place_ids) for place_ids in option_ids}) == 3
    assert set.union(*option_ids) == all_ids
    assert all(
        preferences.get("departure_date") == "2026-12-07"
        for preferences in option_preferences
    )
    assert {preferences["style_focus"] for preferences in option_preferences} >= {
        "Keluarga",
        "balanced",
    }


def test_generate_itinerary_subset_fills_from_rank_one_after_rank_zero(app):
    with app.app_context():
        db.session.add_all([
            TourismPlace(
                place_name=f"Culture Heritage {index}",
                destination="Rank Supplement Destination",
                category="Heritage",
                address=f"Heritage address {index}",
                operating_hours="Open daily",
                status="active",
            )
            for index in range(2)
        ] + [
            TourismPlace(
                place_name=f"City Walk {index}",
                destination="Rank Supplement Destination",
                category="City Walk",
                address=f"Promenade {index}",
                operating_hours="Open daily",
                status="active",
            )
            for index in range(2)
        ])
        db.session.commit()

        itinerary, error = generate_itinerary(
            "Rank Supplement Destination",
            3,
            preferences={"travel_styles": ["Budaya"]},
            variant=0,
        )
        selected_places = [detail.place for detail in itinerary.details]

    assert error is None
    assert len(selected_places) == 3
    assert sum(place.category == "Heritage" for place in selected_places) == 2
    assert sum(place.category == "City Walk" for place in selected_places) == 1


def test_longer_trip_fills_culture_selection_with_unrelated_nature_as_fallback(app):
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
    assert len(candidates) == 3
    assert [len(days[day]) for day in (1, 2, 3)] == [3, 3, 2]
    assert any(
        detail.place.category == "Nature"
        for detail in itinerary.details
    )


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


def test_diverse_option_cap_uses_style_eligible_candidates(app, monkeypatch):
    with app.app_context():
        family_places = [
            TourismPlace(
                place_name=f"Family Theme Park {index}",
                destination="Candidate Cap Destination",
                category="Theme Park",
                address=f"Family address {index}",
                operating_hours="Open daily",
                status="active",
            )
            for index in range(5)
        ]
        unrelated_places = [
            TourismPlace(
                place_name=f"Historic Landmark {index}",
                destination="Candidate Cap Destination",
                category="Heritage",
                address=f"Historic address {index}",
                operating_hours="Open daily",
                status="active",
            )
            for index in range(15)
        ]
        db.session.add_all(family_places + unrelated_places)
        db.session.commit()
        family_ids = [place.id for place in family_places]
        assert TourismPlace.query.filter_by(
            destination="Candidate Cap Destination", status="active"
        ).count() == 20
        assert len(get_active_places(
            "Candidate Cap Destination",
            preferences={"travel_styles": ["Keluarga"]},
        )) == 5

        variants = {
            0: family_ids[:3],
            1: [family_ids[0], family_ids[1], family_ids[3]],
            2: [family_ids[0], family_ids[2], family_ids[4]],
        }
        generated_variants = []

        def fake_generate_itinerary(
            destination, duration, user_id=None, saved=False, preferences=None, variant=0
        ):
            generated_variants.append(variant)
            itinerary = Itinerary(
                user_id=user_id,
                destination=destination,
                duration=duration,
                saved_status=saved,
                preferences_json=json.dumps(preferences or {}),
                variant=variant,
            )
            db.session.add(itinerary)
            db.session.flush()
            for sequence, place_id in enumerate(variants[variant], start=1):
                db.session.add(
                    ItineraryDetail(
                        itinerary_id=itinerary.id,
                        day_number=1,
                        sequence_number=sequence,
                        place_id=place_id,
                        suggested_time="Morning",
                    )
                )
            db.session.commit()
            return itinerary, None

        monkeypatch.setattr(
            "services.itinerary_service.generate_itinerary", fake_generate_itinerary
        )
        options = generate_diverse_itineraries(
            "Candidate Cap Destination", 1, ["Keluarga"]
        )

    assert len(options) == 3
    assert generated_variants == [0, 1, 2]


def test_diverse_options_keep_different_daily_routes_when_attractions_are_limited(app):
    with app.app_context():
        db.session.add_all([
            TourismPlace(
                place_name=f"Culture Landmark {index}",
                destination="Schedule Options Destination",
                category="Heritage",
                address=f"Culture address {index}",
                operating_hours="Open daily",
                status="active",
            )
            for index in range(2)
        ])
        db.session.commit()

        options = generate_diverse_itineraries(
            "Schedule Options Destination", 2, ["Budaya"]
        )
        signatures = {
            frozenset(detail.place_id for detail in itinerary.details)
            for itinerary, *_ in options
        }
        stored_itineraries = Itinerary.query.filter_by(
            destination="Schedule Options Destination"
        ).all()

        routes = {
            tuple((detail.day_number, detail.place_id) for detail in item.details)
            for item in stored_itineraries
        }

    assert len(signatures) == 1
    assert len(routes) == len(options) == len(stored_itineraries) == 2
    assert all(len(route) == 2 for route in routes)


def test_diverse_options_prefer_new_attractions_and_delete_unused_schedules(
    app, monkeypatch
):
    with app.app_context():
        places = [
            TourismPlace(
                place_name=f"Overlap Culture Place {index}",
                destination="Overlap Options Destination",
                category="Heritage",
                address=f"Overlap address {index}",
                operating_hours="Open daily",
                status="active",
            )
            for index in range(15)
        ]
        db.session.add_all(places)
        db.session.commit()
        place_ids = [place.id for place in places]

        initial = place_ids[:5]
        same_places_reordered_and_rescheduled = [
            (2, place_id) for place_id in reversed(initial)
        ]
        exactly_eighty_percent_overlap = [
            (index % 2 + 1, place_ids[index])
            for index in (0, 1, 2, 3, 5)
        ]
        sixty_percent_overlap = [
            (index % 2 + 1, place_ids[index])
            for index in (0, 1, 2, 5, 6)
        ]
        variants = {
            0: [(index % 2 + 1, place_id) for index, place_id in enumerate(initial)],
            1: same_places_reordered_and_rescheduled,
            2: exactly_eighty_percent_overlap,
            3: sixty_percent_overlap,
        }
        generated_variant_calls = []

        def fake_generate_itinerary(
            destination, duration, user_id=None, saved=False, preferences=None, variant=0
        ):
            generated_variant_calls.append((variant, preferences))
            itinerary = Itinerary(
                user_id=user_id,
                destination=destination,
                duration=duration,
                saved_status=saved,
                preferences_json=json.dumps(preferences or {}),
                variant=variant,
            )
            db.session.add(itinerary)
            db.session.flush()
            selected = variants.get(variant, variants[1])
            for sequence, (day, place_id) in enumerate(selected, start=1):
                db.session.add(
                    ItineraryDetail(
                        itinerary_id=itinerary.id,
                        day_number=day,
                        sequence_number=sequence,
                        place_id=place_id,
                        suggested_time="Morning",
                    )
                )
            db.session.commit()
            return itinerary, None

        monkeypatch.setattr(
            "services.itinerary_service.generate_itinerary", fake_generate_itinerary
        )
        options = generate_diverse_itineraries(
            "Overlap Options Destination", 2, ["Budaya"]
        )
        selected_sets = [
            frozenset(detail.place_id for detail in itinerary.details)
            for itinerary, *_ in options
        ]
        stored_itineraries = Itinerary.query.filter_by(
            destination="Overlap Options Destination"
        ).all()
        stored_detail_counts = [
            len(itinerary.details) for itinerary in stored_itineraries
        ]

    assert len(options) == 3
    assert selected_sets == [
        frozenset(initial),
        frozenset(place_ids[index] for index in (0, 1, 2, 3, 5)),
        frozenset(place_ids[index] for index in (0, 1, 2, 5, 6)),
    ]
    assert len(stored_itineraries) == 3
    assert stored_detail_counts == [5, 5, 5]
    assert len(generated_variant_calls) > len(options)
    assert all(
        preferences["travel_styles"] == ["Budaya"]
        for _, preferences in generated_variant_calls
    )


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
                place_name="Unmapped Botanical Garden",
                destination="Style Destination",
                category="Nature",
                address="Unmapped address",
                operating_hours="Open daily",
                status="active",
            ),
        ])
        db.session.commit()
        places = get_active_places("Style Destination", style_focus="Santai")

    assert places[0].place_name == "Unmapped Botanical Garden"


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


def test_arrange_places_groups_nearby_mapped_places_without_moving_them_between_days(app):
    with app.app_context():
        places = []
        coordinates = [
            ("North A", 3.1000, 101.6000),
            ("South A", 3.5000, 102.0000),
            ("North B", 3.1010, 101.6010),
            ("South B", 3.5010, 102.0010),
        ]
        for name, latitude, longitude in coordinates:
            place = TourismPlace(
                place_name=name,
                destination="Daily Geo Destination",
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
        days = arrange_places(places, 2)

    expected_by_day = {
        1: {"North A", "North B"},
        2: {"South A", "South B"},
    }
    for day, expected_names in expected_by_day.items():
        entries = days[day]
        assert {entry["place"].place_name for entry in entries} == expected_names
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
            TourismPlace(
                place_name="Invalid Coordinate Place",
                destination="No Coordinate Destination",
                category="Heritage",
                address="Outside map bounds",
                operating_hours="Open daily",
                latitude=20,
                longitude=100,
                status="active",
            ),
        ]
        db.session.add_all(places)
        db.session.commit()
        days = arrange_places(places, 1)

    selected = [entry["place"] for entry in days[1]]
    assert len(selected) == 3
    assert any(place.latitude is None and place.longitude is None for place in selected)
    assert any(place.place_name == "Invalid Coordinate Place" for place in selected)


def test_arrange_places_uses_nearest_candidates_within_style_rank(app):
    with app.app_context():
        places = [
            TourismPlace(
                place_name="Heritage Landmark",
                destination="Ranked Geo Destination",
                category="Heritage",
                address="Heritage address",
                operating_hours="Open daily",
                latitude=3.1,
                longitude=101.6,
                status="active",
            ),
            TourismPlace(
                place_name="Nearby Promenade",
                destination="Ranked Geo Destination",
                category="City Walk",
                address="Nearby address",
                operating_hours="Open daily",
                latitude=3.101,
                longitude=101.601,
                status="active",
            ),
            TourismPlace(
                place_name="Second Nearby Promenade",
                destination="Ranked Geo Destination",
                category="City Walk",
                address="Second nearby address",
                operating_hours="Open daily",
                latitude=3.11,
                longitude=101.61,
                status="active",
            ),
            TourismPlace(
                place_name="Distant Promenade",
                destination="Ranked Geo Destination",
                category="City Walk",
                address="Distant address",
                operating_hours="Open daily",
                latitude=4.5,
                longitude=102.5,
                status="active",
            ),
        ]
        db.session.add_all(places)
        db.session.commit()

        days = arrange_places(
            places,
            1,
            preferences={"travel_styles": ["Budaya"]},
        )

    selected_names = {entry["place"].place_name for entry in days[1]}
    assert selected_names == {
        "Heritage Landmark",
        "Nearby Promenade",
        "Second Nearby Promenade",
    }


def test_arrange_places_filters_by_date_and_slot_but_keeps_unknown_hours(app):
    with app.app_context():
        closed = TourismPlace(
            place_name="Closed Monday",
            destination="Date Aware Attractions",
            category="Heritage",
            address="Closed",
            operating_hours="Tuesday-Sunday 9:00 AM-6:00 PM; Monday closed",
            operating_hours_ms="Selasa-Ahad 9:00 PG-6:00 PTG; Isnin tutup",
            status="active",
        )
        afternoon = TourismPlace(
            place_name="Afternoon Attraction",
            destination="Date Aware Attractions",
            category="Heritage",
            address="Afternoon",
            operating_hours="Daily 12:00 PM-6:00 PM",
            operating_hours_ms="Setiap hari 12:00 PTG-6:00 PTG",
            status="active",
        )
        unknown = TourismPlace(
            place_name="Unknown Hours Attraction",
            destination="Date Aware Attractions",
            category="Heritage",
            address="Unknown",
            operating_hours="By Market Schedule",
            operating_hours_ms="By Market Schedule",
            status="active",
        )
        db.session.add_all([closed, afternoon, unknown])
        db.session.commit()

        monday = arrange_places(
            [closed, afternoon, unknown],
            1,
            preferences={"departure_date": "2026-12-07"},
        )
        tuesday = arrange_places(
            [closed],
            1,
            preferences={"departure_date": "2026-12-08"},
        )
        closed_only = arrange_places(
            [closed],
            1,
            preferences={"departure_date": "2026-12-07"},
        )

    assert [(entry["time"], entry["place"].place_name) for entry in monday[1]] == [
        ("Morning", "Unknown Hours Attraction"),
        ("Afternoon", "Afternoon Attraction"),
    ]
    assert [entry["place"].place_name for entry in tuesday[1]] == ["Closed Monday"]
    assert closed_only[1] == []


def test_generate_itinerary_uses_later_slot_compatible_candidates(app):
    with app.app_context():
        closed_places = [
            TourismPlace(
                place_name=f"{letter} Closed Attraction",
                destination="Full Candidate Pool",
                category="Heritage",
                address=letter,
                operating_hours="Tuesday-Sunday 9:00 AM-6:00 PM; Monday closed",
                operating_hours_ms="Selasa-Ahad 9:00 PG-6:00 PTG; Isnin tutup",
                status="active",
            )
            for letter in ("A", "B", "C")
        ]
        afternoon = TourismPlace(
            place_name="Z Afternoon Attraction",
            destination="Full Candidate Pool",
            category="Heritage",
            address="Z",
            operating_hours="Monday 12:00 PM-6:00 PM",
            operating_hours_ms="Isnin 12:00 PTG-6:00 PTG",
            status="active",
        )
        db.session.add_all([*closed_places, afternoon])
        db.session.commit()

        itinerary, error = generate_itinerary(
            "Full Candidate Pool",
            1,
            preferences={"departure_date": "2026-12-07"},
        )
        selected = [
            (detail.place.place_name, detail.suggested_time)
            for detail in itinerary.details
        ] if itinerary else []

    assert error is None
    assert selected == [("Z Afternoon Attraction", "Afternoon")]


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
