from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text


db = SQLAlchemy()


def ensure_schema_compatibility():
    """Backfill required columns for existing databases created by older versions."""
    inspector = inspect(db.engine)
    tables = set(inspector.get_table_names())
    if "users" in tables:
        user_columns = {column["name"] for column in inspector.get_columns("users")}
        if "language" not in user_columns:
            db.session.execute(
                text(
                    "ALTER TABLE users "
                    "ADD COLUMN language VARCHAR(10) NOT NULL DEFAULT 'en'"
                )
            )
            db.session.commit()

    if "tourism_places" not in tables:
        return

    place_columns = {column["name"] for column in inspector.get_columns("tourism_places")}
    additions = {
        "place_name_ms": "VARCHAR(180)",
        "category_ms": "VARCHAR(80)",
        "address_ms": "VARCHAR(255)",
        "latitude": "FLOAT",
        "longitude": "FLOAT",
        "dietary_status": "VARCHAR(30)",
        "operating_hours_ms": "VARCHAR(120)",
        "description_ms": "TEXT",
        "entrance_fee_ms": "VARCHAR(80)",
    }
    for column, definition in additions.items():
        if column not in place_columns:
            db.session.execute(text(f"ALTER TABLE tourism_places ADD COLUMN {column} {definition}"))
    db.session.commit()

    # This project does not use Alembic/Flask-Migrate. Create only the new
    # evidence table, leaving every existing table and row untouched.
    RestaurantDietaryEvidence.__table__.create(bind=db.engine, checkfirst=True)

    if "itineraries" in tables:
        itinerary_columns = {column["name"] for column in inspector.get_columns("itineraries")}
        for column, definition in {
            "preferences_json": "TEXT NOT NULL DEFAULT '{}'",
            "variant": "INTEGER NOT NULL DEFAULT 0",
        }.items():
            if column not in itinerary_columns:
                db.session.execute(text(f"ALTER TABLE itineraries ADD COLUMN {column} {definition}"))
        db.session.commit()

from .admin import Admin  # noqa: E402,F401
from .itinerary import Itinerary, ItineraryDetail  # noqa: E402,F401
from .place import TourismPlace  # noqa: E402,F401
from .restaurant_dietary_evidence import RestaurantDietaryEvidence  # noqa: E402,F401
from .accommodation import Accommodation  # noqa: E402,F401
from .user import User  # noqa: E402,F401
