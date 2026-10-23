import seed
from models.place import TourismPlace


def test_seed_fills_malay_fields_from_english_fallback(app, monkeypatch):
    monkeypatch.setattr(seed, "_read_bilingual_workbooks", lambda: [])
    monkeypatch.setattr(
        seed,
        "SAMPLE_PLACES",
        [
            {
                "place_name": "Test Place",
                "destination": "Melaka",
                "category": "Heritage",
                "address": "Bandar Hilir",
                "operating_hours": "Open daily",
                "description": "English description",
            }
        ],
    )

    with app.app_context():
        seed.seed_places()
        place = TourismPlace.query.filter_by(place_name="Test Place").first()

    assert place is not None
    assert place.description_ms == "English description"
    assert place.place_name_ms == "Test Place"
    assert place.category_ms == "Heritage"
