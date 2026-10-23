import sqlite3
from pathlib import Path

from app import create_app
from config import Config
from models import db
from models.restaurant_dietary_evidence import RestaurantDietaryEvidence
from models.place import TourismPlace
from models.accommodation import Accommodation
from sqlalchemy import text


def test_create_app_backfills_users_language_column(tmp_path):
    db_path = tmp_path / "legacy.db"
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            full_name VARCHAR(120) NOT NULL,
            email VARCHAR(255) NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            failed_attempts INTEGER NOT NULL DEFAULT 0,
            account_status VARCHAR(20) NOT NULL DEFAULT 'active',
            created_at DATETIME NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()

    class LegacyConfig(Config):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{Path(db_path)}"
        TESTING = True

    app = create_app(LegacyConfig)
    with app.app_context():
        columns = {row[1] for row in db.session.execute(text("PRAGMA table_info(users)")).all()}

    assert "language" in columns


def test_dietary_evidence_table_migration_is_idempotent(tmp_path):
    db_path = tmp_path / "evidence.db"

    class EvidenceConfig(Config):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{Path(db_path)}"
        TESTING = True

    app = create_app(EvidenceConfig)
    with app.app_context():
        db.create_all()
        before_places = db.session.query(TourismPlace).count()
        before_accommodations = db.session.query(Accommodation).count()
        assert db.session.query(RestaurantDietaryEvidence).count() == 0

    # Recreating the app runs the compatibility migration again and must not
    # duplicate or remove the new table.
    app = create_app(EvidenceConfig)
    with app.app_context():
        assert db.session.query(RestaurantDietaryEvidence).count() == 0
        assert db.session.query(TourismPlace).count() == before_places
        assert db.session.query(Accommodation).count() == before_accommodations
