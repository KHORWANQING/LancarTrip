from services.query_service import parse_travel_query
import json


def test_parse_malay_query_extracts_destination_and_duration(app):
    with app.app_context():
        parsed = parse_travel_query("Saya nak pergi ke Pulau Pinang 3 hari 2 malam")

    assert parsed["destination"] == "Pulau Pinang"
    assert parsed["duration"] == 3
    assert parsed["errors"] == []


def test_parse_english_query_extracts_destination_and_duration(app):
    with app.app_context():
        parsed = parse_travel_query("I want to visit Melaka for 2 days")

    assert parsed["destination"] == "Melaka"
    assert parsed["duration"] == 2
    assert parsed["errors"] == []


def test_parse_query_returns_errors_for_missing_data(app):
    with app.app_context():
        parsed = parse_travel_query("Plan my trip")

    assert parsed["errors"]


def test_query_saves_domestic_flight_choices_on_itinerary(client, app):
    response = client.post(
        "/query",
        data={
            "query_text": "Saya nak pergi ke Pulau Pinang 3 hari 2 malam",
            "departure": "Kuala Lumpur",
            "departure_date": "2026-10-15",
            "return_date": "2026-10-18",
            "flight_budget": "RM 100-500",
            "trip_budget": "RM 2000-3000",
        },
    )

    assert response.status_code == 302
    assert "/flights" in response.location
    flight_response = client.get(response.location)
    assert flight_response.status_code == 200
    assert b"Choose your transport" in flight_response.data
    with app.app_context():
        from models.itinerary import Itinerary

        itinerary = Itinerary.query.order_by(Itinerary.id.desc()).first()
        preferences = json.loads(itinerary.preferences_json)

    assert preferences["departure"] == "Kuala Lumpur"
    assert preferences["departure_date"] == "2026-10-15"
    assert preferences["return_date"] == "2026-10-18"
    assert preferences["trip_budget"] == "RM 2000-3000"
    assert "style" not in preferences


def test_query_requires_a_date_range(client):
    response = client.post(
        "/query",
        data={
            "query_text": "Saya nak pergi ke Pulau Pinang 3 hari 2 malam",
            "departure": "Kuala Lumpur",
            "trip_budget": "RM 100-500",
        },
    )

    assert response.status_code == 200
    assert b"Please select a departure date" in response.data
    assert b"Please select a return date" in response.data


def test_transport_recommendations_use_overall_budget_without_extra_inputs(client, app):
    response = client.post(
        "/query",
        data={
            "query_text": "Saya nak pergi ke Pulau Pinang 3 hari 2 malam",
            "departure": "Kuala Lumpur",
            "departure_date": "2026-10-15",
            "return_date": "2026-10-18",
            "trip_budget": "RM 100-500",
        },
    )

    assert response.status_code == 302
    flight_response = client.get(response.location)
    assert b"Transport recommendations based on your departure location" in flight_response.data
    assert b"transport_budget" not in flight_response.data
    assert b"Number of passengers" not in flight_response.data
    itinerary_id = response.location.rstrip("/").split("/")[-2]
    options_response = client.post(
        f"/itinerary/{itinerary_id}/flights",
        data={},
    )
    flight_response = client.get(options_response.location)
    assert b"Transport recommendations based on your departure location" in flight_response.data
    assert b"AirAsia" not in flight_response.data


def test_transport_recommendations_show_without_budget_or_passenger_form(client, app):
    response = client.post(
        "/query",
        data={
            "query_text": "Saya nak pergi ke Pulau Pinang 3 hari 2 malam",
            "departure": "Kuala Lumpur",
            "departure_date": "2026-10-15",
            "return_date": "2026-10-18",
            "trip_budget": "RM 100-500",
        },
    )

    flight_response = client.get(response.location)
    assert b"Transport recommendations based on your departure location" in flight_response.data
    assert b"Number of passengers" not in flight_response.data


def test_selected_transport_is_saved_and_shown_after_confirmation(client, app):
    response = client.post(
        "/query",
        data={
            "query_text": "Saya nak pergi ke Pulau Pinang 3 hari 2 malam",
            "departure": "Kuala Lumpur",
            "departure_date": "2026-10-15",
            "return_date": "2026-10-18",
            "trip_budget": "RM 100-500",
        },
    )
    flight_response = client.get(response.location)
    assert b"Number of passengers" not in flight_response.data
    itinerary_id = response.location.rstrip("/").split("/")[-2]
    options_response = client.post(
        f"/itinerary/{itinerary_id}/flights",
        data={},
    )
    flight_response = client.get(options_response.location)
    assert b"TBS Kuala Lumpur" in flight_response.data
    assert b"Penang Sentral" in flight_response.data

    select_response = client.post(
        f"/itinerary/{itinerary_id}/flights",
        data={
            "selected_transport_mode": "Bus",
            "selected_transport_cost": "RM 20-40",
        },
    )
    assert select_response.status_code == 302

    confirm_response = client.post(f"/itinerary/{itinerary_id}/confirm")
    final_response = client.get(confirm_response.location)
    assert b"Selected transport" in final_response.data
    assert b"Bus" in final_response.data
    assert b"RM 20-40" in final_response.data


def test_confirm_itinerary_redirects_to_confirmed_view(client, app):
    with app.app_context():
        from models.itinerary import Itinerary
        from models import db

        itinerary = Itinerary(destination="Pulau Pinang", duration=2)
        db.session.add(itinerary)
        db.session.commit()
        itinerary_id = itinerary.id

    response = client.post(f"/itinerary/{itinerary_id}/confirm")

    assert response.status_code == 302
    assert f"/itinerary/{itinerary_id}/final" in response.location


def test_final_itinerary_can_download_pdf(client, app):
    with app.app_context():
        from models import db
        from models.itinerary import Itinerary

        itinerary = Itinerary(destination="Pulau Pinang", duration=2)
        db.session.add(itinerary)
        db.session.commit()
        itinerary_id = itinerary.id

    response = client.get(f"/itinerary/{itinerary_id}/download")

    assert response.status_code == 200
    assert response.mimetype == "application/pdf"
    assert response.data.startswith(b"%PDF")
