from services.i18n import translate_ticket_fee


def test_ticket_descriptions_are_translated_only_for_bahasa_melayu():
    assert translate_ticket_fee("Free", "ms") == "Percuma"
    assert translate_ticket_fee("Check official website", "ms") == "Semak laman web rasmi"
    assert translate_ticket_fee("Free; water activities charged separately", "ms") == (
        "Percuma; aktiviti air dikenakan bayaran secara berasingan"
    )
    assert translate_ticket_fee("Ticket required; check official source", "ms") == (
        "Tiket diperlukan; semak sumber rasmi"
    )
    assert translate_ticket_fee("Free / Percuma", "ms") == "Percuma"
    assert translate_ticket_fee("RM 20", "ms") == "RM 20"
    assert translate_ticket_fee("Free", "en") == "Free"
    assert translate_ticket_fee("Check official website", "en") == "Check official website"


def set_language(client, language):
    with client.session_transaction() as session:
        session["language"] = language


def test_bahasa_melayu_query_page_does_not_show_english_ui(client):
    set_language(client, "ms")

    response = client.get("/query")

    assert response.status_code == 200
    assert b"Rancang Perjalanan Anda di Malaysia" in response.data
    assert b"Tarikh bertolak" in response.data
    assert b"Jana Itinerari Saya" in response.data
    assert b"Plan Your Malaysia Journey" not in response.data
    assert b"Departure date" not in response.data


def test_bahasa_melayu_itinerary_localizes_ticket_description(client, app):
    from models import db
    from models.itinerary import Itinerary, ItineraryDetail
    from models.place import TourismPlace

    with app.app_context():
        place = TourismPlace.query.first()
        place.entrance_fee = "Free / Percuma"
        place.entrance_fee_ms = "Free / Percuma"
        itinerary = Itinerary(destination=place.destination, duration=1)
        db.session.add(itinerary)
        db.session.flush()
        db.session.add(
            ItineraryDetail(
                itinerary_id=itinerary.id,
                day_number=1,
                sequence_number=1,
                place_id=place.id,
                suggested_time="Morning",
            )
        )
        db.session.commit()
        itinerary_id = itinerary.id

    set_language(client, "ms")
    response = client.get(f"/itinerary/{itinerary_id}")

    assert b"Tiket: Percuma" in response.data
    assert b"Free / Percuma" not in response.data
    assert b"Tiket: Free" not in response.data


def test_itinerary_uses_unknown_ticket_for_card_and_budget_summary(client, app, monkeypatch):
    from models import db
    from models.itinerary import Itinerary, ItineraryDetail
    from models.place import TourismPlace

    monkeypatch.setattr(
        "routes.user_routes.get_live_flight_price",
        lambda *args, **kwargs: {"price": 0, "price_type": "estimated"},
    )
    with app.app_context():
        place = TourismPlace(
            place_name="3D Test Museum",
            destination="Pulau Pinang",
            category="Museum",
            address="Penang",
            operating_hours="9:00 AM–5:00 PM",
            entrance_fee="RM 18",
            entrance_fee_ms="Berubah; semak pengendali rasmi",
            status="active",
        )
        itinerary = Itinerary(destination="Pulau Pinang", duration=1)
        db.session.add_all([place, itinerary])
        db.session.flush()
        db.session.add(
            ItineraryDetail(
                itinerary_id=itinerary.id,
                day_number=1,
                sequence_number=1,
                place_id=place.id,
                suggested_time="Morning",
            )
        )
        db.session.commit()
        itinerary_id = itinerary.id

    set_language(client, "ms")
    response = client.get(f"/itinerary/{itinerary_id}")

    assert response.status_code == 200
    assert b"Tiket: Berubah; semak pengendali rasmi" in response.data
    assert b"Tiket tarikan disahkan: RM 0.00" in response.data
    assert b"Tidak termasuk 1 tiket yang belum disahkan." in response.data


def test_bahasa_melayu_dynamic_validation_message_is_translated(client):
    set_language(client, "ms")

    response = client.post(
        "/query",
        data={"query_text": "", "trip_budget": "RM 100-500"},
    )

    assert response.status_code == 200
    assert b"Sila masukkan pertanyaan perjalanan." in response.data
    assert b"Sila pilih tarikh bertolak." in response.data
    assert b"Please enter a travel query." not in response.data


def test_bahasa_melayu_flight_option_labels_are_translated(client, app, monkeypatch):
    from routes import user_routes
    from tests.test_travelpayouts_route import _create_flight_itinerary

    monkeypatch.setenv("FLIGHT_API_PROVIDER", "travelpayouts")
    monkeypatch.setattr(
        user_routes,
        "get_travelpayouts_transport_options",
        lambda *args: [{
            "departure_at": "2026-12-09T12:10:00+08:00",
            "value": 150.0,
            "trip_duration": 0,
            "ticket_link": "/KUL0912PEN1?t=opaque",
            "booking_url": "https://www.aviasales.com/KUL0912PEN1?t=opaque",
            "budget": None,
            "passenger_count": 1,
        }],
    )
    set_language(client, "ms")
    itinerary_id = _create_flight_itinerary(app)

    response = client.get(f"/itinerary/{itinerary_id}/flights")

    assert response.status_code == 200
    assert b"Pilihan Penerbangan" in response.data
    assert b"Pilih" in response.data
    assert b"Tempah penerbangan" in response.data
    assert b"Flight Option" not in response.data
    assert b"Book Flight" not in response.data
