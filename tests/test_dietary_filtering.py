from collections import Counter
from datetime import date, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from services.ai_dialog_service import normalize_dialog_data
from services.itinerary_service import (
    dietary_plan_notice,
    dietary_restriction_message,
    food_plan_for_destination,
)
from models import db
from models.place import TourismPlace
from models.restaurant_dietary_evidence import RestaurantDietaryEvidence


def _food(name, dietary_status=None):
    return TourismPlace(
        place_name=name,
        place_name_ms=name,
        destination="Pulau Pinang",
        category="Food",
        category_ms="Makanan",
        address="George Town",
        address_ms="George Town",
        operating_hours="Open daily",
        operating_hours_ms="Buka setiap hari",
        description="Tempat makanan tempatan.",
        description_ms="Tempat makanan tempatan.",
        dietary_status=dietary_status,
        status="active",
    )


def _food_for(destination, name):
    place = _food(name)
    place.destination = destination
    return place


def _meal_ids(plan, places):
    by_name = {place.place_name: place.id for place in places}
    return [
        [by_name[meal["name"]] for meal in day["meals"]]
        for day in plan
    ]


def test_food_plan_balances_reuse_across_days_when_candidates_are_available(app):
    with app.app_context():
        places = [_food_for("Food Diversity", f"Restaurant {index}") for index in range(10)]
        db.session.add_all(places)
        db.session.commit()

        plan, _, _ = food_plan_for_destination("Food Diversity", 3, {})
        ids = _meal_ids(plan, places)
        flat = [place_id for day in ids for place_id in day]

    assert len(flat) == 9
    assert len(flat) == len(set(flat))
    assert all(len(day) == len(set(day)) for day in ids)


def test_food_plan_reuses_only_after_pool_is_exhausted(app):
    with app.app_context():
        places = [_food_for("Small Food Pool", f"Restaurant {index}") for index in range(5)]
        db.session.add_all(places)
        db.session.commit()

        plan, _, _ = food_plan_for_destination("Small Food Pool", 3, {})
        flat = [meal["name"] for day in plan for meal in day["meals"]]

    assert len(flat) == 9
    assert len(set(flat)) == 5
    assert sum(count - 1 for count in Counter(flat).values()) == 4


def test_food_plan_rotation_changes_option_combinations(app):
    with app.app_context():
        places = [_food_for("Rotating Food", f"Restaurant {index}") for index in range(10)]
        db.session.add_all(places)
        db.session.commit()

        first, _, _ = food_plan_for_destination("Rotating Food", 3, {}, rotation=0)
        second, _, _ = food_plan_for_destination("Rotating Food", 3, {}, rotation=1)
        first_ids = set(place_id for day in _meal_ids(first, places) for place_id in day)
        second_ids = set(place_id for day in _meal_ids(second, places) for place_id in day)

    assert first_ids != second_ids


def test_halal_requirement_rejects_unverified_halal_text(app):
    with app.app_context():
        db.session.add(_food("Restoran Dakwaan Halal", "Halal; semak status semasa"))
        db.session.commit()

        plan, low, high = food_plan_for_destination(
            "Pulau Pinang", 1, {"halal_required": True, "allergies": []}
        )

        assert plan == []
        assert low == high == 0
        assert "bukti halal" in dietary_restriction_message(
            {"halal_required": True, "allergies": []}
        )


def test_unknown_allergen_evidence_is_not_treated_as_safe(app):
    with app.app_context():
        db.session.add(_food("Restoran Tanpa Maklumat Bahan", "Halal"))
        db.session.commit()

        plan, _, _ = food_plan_for_destination(
            "Pulau Pinang", 1, {"halal_required": False, "allergies": ["kacang"]}
        )

        assert len(plan) == 1
        assert plan[0]["meals"][0]["dietary_match_status"] == "unverified"
        assert "Status alahan belum disahkan" in dietary_plan_notice(
            plan, {"halal_required": False, "allergies": ["kacang"]}
        )


def test_obvious_seafood_specialist_is_excluded_for_seafood_allergy(app):
    with app.app_context():
        seafood = _food("Welcome Seafood Restaurant", "Status halal perlu disahkan")
        seafood.description = "Restoran makanan laut terkenal."
        ordinary = _food("Restoran Tempatan", "Status halal perlu disahkan")
        db.session.add_all([seafood, ordinary])
        db.session.commit()

        plan, _, _ = food_plan_for_destination(
            "Pulau Pinang", 1, {"halal_required": False, "allergies": ["makanan laut"]}
        )

        names = {meal["name"] for meal in plan[0]["meals"]}
        assert "Welcome Seafood Restaurant" not in names
        assert "Restoran Tempatan" in names


def test_ambiguous_peanut_keyword_does_not_exclude_venue(app):
    with app.app_context():
        place = _food("Kedai Kacang", "Status halal perlu disahkan")
        place.description = "Tempat makanan tempatan."
        db.session.add(place)
        db.session.commit()

        plan, _, _ = food_plan_for_destination(
            "Pulau Pinang", 1, {"halal_required": False, "allergies": ["kacang"]}
        )

        assert plan[0]["meals"][0]["name"] == "Kedai Kacang"
        assert plan[0]["meals"][0]["dietary_match_status"] == "unverified"


def test_explicit_conflict_is_not_restored_by_fallback(app):
    with app.app_context():
        seafood = _food("Pusat Makanan Laut", "Status halal perlu disahkan")
        seafood.description = "Pusat makanan laut dan ikan bakar."
        db.session.add(seafood)
        db.session.commit()

        plan, _, _ = food_plan_for_destination(
            "Pulau Pinang", 1, {"halal_required": False, "allergies": ["makanan laut"]}
        )

        assert plan == []
        assert "Tiada tempat makanan" in dietary_restriction_message(
            {"halal_required": False, "allergies": ["makanan laut"]}
        )


def test_multiple_allergens_are_preserved_from_dialog_data(app):
    with app.app_context():
        result = normalize_dialog_data({
            "destination": "Pulau Pinang",
            "duration": 3,
            "travel_styles": ["Santai"],
            "dietary_preferences": {
                "halal_required": True,
                "allergies": ["kacang", "makanan laut"],
            },
        })

        assert result["dietary_preferences"] == {
            "halal_required": True,
            "allergies": ["kacang", "makanan laut"],
        }


def test_users_without_dietary_restrictions_still_receive_food_plan(app):
    with app.app_context():
        db.session.add(_food("Restoran Umum", "Status halal perlu disahkan"))
        db.session.commit()

        plan, low, high = food_plan_for_destination("Pulau Pinang", 1, {})

        assert len(plan) == 1
        assert len(plan[0]["meals"]) == 3
        assert low > 0
        assert high > low


def test_evidence_defaults_are_unknown_and_scope_is_validated(app):
    with app.app_context():
        place = _food("Restoran Bukti", "Halal")
        db.session.add(place)
        db.session.flush()
        evidence = RestaurantDietaryEvidence(place_id=place.id)
        db.session.add(evidence)
        db.session.commit()

        assert evidence.scope == "venue"
        assert evidence.halal_status == "unknown"
        assert evidence.halal_evidence_type == "none"
        assert evidence.allergen_status == "unknown"
        assert evidence.cross_contact_status == "unknown"

        invalid = RestaurantDietaryEvidence(place_id=place.id, scope="dish")
        db.session.add(invalid)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_expired_official_halal_evidence_is_not_current(app):
    with app.app_context():
        place = _food("Restoran Sijil Tamat", "Halal")
        db.session.add(place)
        db.session.flush()
        db.session.add(RestaurantDietaryEvidence(
            place_id=place.id,
            halal_status="official_certified",
            halal_evidence_type="official_certificate",
            halal_source_url="https://example.test/certificate",
            halal_verified_at=date.today() - timedelta(days=30),
            halal_valid_until=date.today() - timedelta(days=1),
        ))
        db.session.commit()

        plan, _, _ = food_plan_for_destination(
            "Pulau Pinang", 1, {"halal_required": True, "allergies": []}
        )
        assert plan == []


def test_dish_evidence_does_not_qualify_whole_venue(app):
    with app.app_context():
        place = _food("Restoran Satu Hidangan", "Halal")
        db.session.add(place)
        db.session.flush()
        db.session.add(RestaurantDietaryEvidence(
            place_id=place.id,
            scope="dish",
            dish_name="Nasi putih",
            allergen_status="verified_free",
            allergen_evidence_json='{"kacang": {"status": "verified_free", "source_url": "https://example.test/menu", "verified_at": "2026-10-17", "cross_contact_status": "controlled"}}',
            cross_contact_status="controlled",
            source_url="https://example.test/menu",
            verified_at=date.today(),
        ))
        db.session.commit()

        plan, _, _ = food_plan_for_destination(
            "Pulau Pinang", 1, {"halal_required": False, "allergies": ["kacang"]}
        )
        assert len(plan) == 1
        assert plan[0]["meals"][0]["dietary_match_status"] == "unverified"


def test_each_allergen_requires_its_own_verified_evidence(app):
    with app.app_context():
        place = _food("Restoran Dua Bahan", "Halal")
        db.session.add(place)
        db.session.flush()
        db.session.add(RestaurantDietaryEvidence(
            place_id=place.id,
            scope="venue",
            allergen_status="verified_free",
            allergen_evidence_json=(
                '{"kacang": {"status": "verified_free", "source_url": '
                '"https://example.test/menu", "verified_at": "2026-10-17", '
                '"cross_contact_status": "controlled"}, '
                '"makanan laut": {"status": "unknown", "source_url": '
                '"https://example.test/menu", "verified_at": "2026-10-17", '
                '"cross_contact_status": "unknown"}}'
            ),
            cross_contact_status="controlled",
            source_url="https://example.test/menu",
            verified_at=date.today(),
        ))
        db.session.commit()

        one_allergen, _, _ = food_plan_for_destination(
            "Pulau Pinang", 1, {"halal_required": False, "allergies": ["kacang"]}
        )
        both_allergens, _, _ = food_plan_for_destination(
            "Pulau Pinang", 1, {
                "halal_required": False,
                "allergies": ["kacang", "makanan laut"],
            }
        )
        assert len(one_allergen) == 1
        assert len(both_allergens) == 1
        assert both_allergens[0]["meals"][0]["dietary_match_status"] == "unverified"


def test_verified_supported_candidates_are_prioritised(app):
    with app.app_context():
        supported = _food("Restoran Dengan Bukti", "Status halal perlu disahkan")
        unknown = _food("Restoran Tanpa Bukti", "Status halal perlu disahkan")
        db.session.add_all([supported, unknown])
        db.session.flush()
        db.session.add(RestaurantDietaryEvidence(
            place_id=supported.id,
            scope="venue",
            allergen_status="verified_free",
            allergen_evidence_json=(
                '{"kacang": {"status": "verified_free", '
                '"source_url": "https://example.test/menu", '
                '"verified_at": "2026-10-17", '
                '"cross_contact_status": "controlled"}}'
            ),
            source_url="https://example.test/menu",
            verified_at=date.today(),
        ))
        db.session.commit()

        plan, _, _ = food_plan_for_destination(
            "Pulau Pinang", 1, {"halal_required": False, "allergies": ["kacang"]}
        )

        assert plan[0]["meals"][0]["name"] == "Restoran Dengan Bukti"
        assert plan[0]["meals"][0]["dietary_match_status"] == "verified_supported"
        assert plan[0]["meals"][1]["dietary_match_status"] == "unverified"


def test_venue_evidence_is_required_for_verified_status(app):
    with app.app_context():
        place = _food("Restoran Hidangan Sahaja", "Status halal perlu disahkan")
        db.session.add(place)
        db.session.flush()
        db.session.add(RestaurantDietaryEvidence(
            place_id=place.id,
            scope="dish",
            dish_name="Nasi putih",
            allergen_status="verified_free",
            allergen_evidence_json=(
                '{"kacang": {"status": "verified_free", '
                '"source_url": "https://example.test/menu", '
                '"verified_at": "2026-10-17", '
                '"cross_contact_status": "controlled"}}'
            ),
            source_url="https://example.test/menu",
            verified_at=date.today(),
        ))
        db.session.commit()

        plan, _, _ = food_plan_for_destination(
            "Pulau Pinang", 1, {"halal_required": False, "allergies": ["kacang"]}
        )

        assert plan[0]["meals"][0]["dietary_match_status"] == "unverified"
