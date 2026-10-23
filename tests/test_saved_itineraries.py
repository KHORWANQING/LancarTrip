from werkzeug.security import generate_password_hash

from models import db
from models.itinerary import Itinerary, ItineraryDetail
from models.place import TourismPlace
from models.user import User


def login(client, email, password):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def test_user_can_delete_own_saved_itinerary(app, client):
    with app.app_context():
        user = User(
            full_name="Delete User",
            email="delete@example.com",
            password_hash=generate_password_hash("password123"),
        )
        place = TourismPlace.query.first()
        db.session.add(user)
        db.session.flush()
        itinerary = Itinerary(
            user_id=user.id,
            destination="Pulau Pinang",
            duration=1,
            saved_status=True,
        )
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
        itinerary_id = itinerary.id
        db.session.commit()

    login(client, "delete@example.com", "password123")
    response = client.post(
        f"/saved/{itinerary_id}/delete",
        data={},
        follow_redirects=True,
    )

    with app.app_context():
        deleted = db.session.get(Itinerary, itinerary_id)

    assert response.status_code == 200
    assert deleted is None


def test_user_cannot_delete_another_users_saved_itinerary(app, client):
    with app.app_context():
        owner = User(
            full_name="Owner User",
            email="owner@example.com",
            password_hash=generate_password_hash("password123"),
        )
        other = User(
            full_name="Other User",
            email="other@example.com",
            password_hash=generate_password_hash("password123"),
        )
        db.session.add_all([owner, other])
        db.session.flush()
        itinerary = Itinerary(
            user_id=owner.id,
            destination="Pulau Pinang",
            duration=1,
            saved_status=True,
        )
        db.session.add(itinerary)
        db.session.flush()
        itinerary_id = itinerary.id
        db.session.commit()

    login(client, "other@example.com", "password123")
    response = client.post(
        f"/saved/{itinerary_id}/delete",
        data={},
        follow_redirects=True,
    )

    with app.app_context():
        existing = db.session.get(Itinerary, itinerary_id)

    assert response.status_code == 200
    assert existing is not None
