import os

# Set before importing app.py so even an accidental create_app() call in a
# test module receives TestingConfig instead of the production Config.
os.environ["LANCATRIP_TEST_MODE"] = "1"

import pytest

from app import create_app
from config import TestingConfig
from models import db
from models.place import TourismPlace
from services.auth_service import create_default_admin


@pytest.fixture
def app(tmp_path):
    class IsolatedTestingConfig(TestingConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'test.db'}"

    app = create_app(IsolatedTestingConfig)
    with app.app_context():
        db.create_all()
        create_default_admin()
        db.session.add_all(
            [
                TourismPlace(
                    place_name="George Town",
                    destination="Pulau Pinang",
                    category="Heritage",
                    address="George Town",
                    operating_hours="Open daily",
                    status="active",
                ),
                TourismPlace(
                    place_name="Penang Hill",
                    destination="Pulau Pinang",
                    category="Nature",
                    address="Air Itam",
                    operating_hours="6:30 AM - 11:00 PM",
                    status="active",
                ),
                TourismPlace(
                    place_name="Jonker Street",
                    destination="Melaka",
                    category="Shopping",
                    address="Jalan Hang Jebat",
                    operating_hours="10:00 AM - 10:00 PM",
                    status="active",
                ),
            ]
        )
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()
