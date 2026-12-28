import pytest

from services.ai_dialog_service import (
    AIDialogError,
    STYLE_CATEGORIES,
    continue_dialog,
    normalize_dialog_data,
    validate_selection,
)
from services.query_service import extract_destination
from services.itinerary_service import STYLE_TO_CATEGORIES


def test_normalize_dialog_accepts_duration_with_malay_unit(app):
    with app.app_context():
        normalized = normalize_dialog_data(
            {
                "destination": "Pulau Pinang",
                "duration": "3 hari",
                "travel_styles": [],
            }
        )

    assert normalized["destination"] == "Pulau Pinang"
    assert normalized["duration"] == 3


def test_normalize_dialog_accepts_duration_with_english_unit(app):
    with app.app_context():
        normalized = normalize_dialog_data(
            {
                "destination": "Pulau Pinang",
                "duration": "3 days",
                "travel_styles": [],
            }
        )

    assert normalized["duration"] == 3


def test_dialog_styles_cover_unrepresented_attraction_categories():
    assert STYLE_CATEGORIES["Jalan Bandar"] == ["City Walk"]
    assert STYLE_CATEGORIES["Taman Tema & Hiburan"] == ["Theme Park"]
    assert STYLE_TO_CATEGORIES["Jalan Bandar"] == ["City Walk"]
    assert "Theme Park" in STYLE_TO_CATEGORIES["Taman Tema & Hiburan"]


def test_explicit_ipoh_destination_is_not_replaced_by_penang(app):
    with app.app_context():
        assert extract_destination("ipoh") == "Ipoh"


def test_dialog_recovers_when_duration_and_departure_are_out_of_order(app):
    with app.app_context():
        result = continue_dialog(
            [
                {"role": "assistant", "content": "Hai!"},
                {"role": "user", "content": "pulau pinang"},
                {"role": "assistant", "content": "Dari bandar manakah anda akan berlepas?"},
                {"role": "user", "content": "3 hari"},
                {"role": "assistant", "content": "Dari bandar manakah anda akan berlepas?"},
                {"role": "user", "content": "ipoh"},
            ],
            language="ms",
        )

    assert result["destination"] == "Pulau Pinang"
    assert result["duration"] == 3
    assert result["departure"] == "ipoh"


def test_dialog_does_not_treat_text_before_destination_as_departure(app):
    with app.app_context():
        result = continue_dialog(
            [
                {"role": "assistant", "content": "Hai!"},
                {"role": "user", "content": "p"},
                {"role": "assistant", "content": "Ke manakah anda ingin melancong?"},
                {"role": "user", "content": "pulau pinang"},
            ],
            language="ms",
        )

    assert result["destination"] == "Pulau Pinang"
    assert result["departure"] is None
    assert "Dari mana anda akan bertolak" in result["message"]


def test_validation_rejects_duration_as_departure(app):
    with app.app_context():
        with pytest.raises(AIDialogError):
            validate_selection(
                {
                    "destination": "Pulau Pinang",
                    "departure": "3 hari",
                    "duration": 3,
                    "departure_date": "2099-10-23",
                    "travel_styles": ["Keluarga"],
                }
            )


def test_validation_accepts_city_alias_and_multiple_styles(app):
    with app.app_context():
        result = validate_selection(
            {
                "destination": "Pulau Pinang",
                "departure": "kangar",
                "duration": "3",
                "departure_date": "2099-12-18",
                "travel_styles": ["Makanan", "Percutian Keluarga", "Membeli-belah"],
            }
        )

    assert result["destination"] == "Pulau Pinang"
    assert result["departure"] == "kangar"
    assert result["travel_styles"] == ["Makanan", "Keluarga", "Membeli-belah"]
