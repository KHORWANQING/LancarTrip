import os
try:
    from dotenv import load_dotenv
except ModuleNotFoundError:  # Optional in minimal/local runtime environments.
    def load_dotenv():
        return False

#hi wanqing
load_dotenv()

from flask import Flask, redirect, render_template, url_for, session
from flask_login import LoginManager, current_user

from config import Config, TestingConfig, assert_safe_test_database
from models import db, ensure_schema_compatibility
from models.user import User
from routes.admin_routes import admin_bp
from routes.user_routes import user_bp
from services.auth_service import create_default_admin
from services.i18n import init_babel, translate_ticket_fee
from services.itinerary_service import ticket_fee_summary


login_manager = LoginManager()
login_manager.login_view = "auth.login"


def prepare_places():
    from models.place import TourismPlace
    from seed import backfill_place_coordinates, seed_places
    from services.itinerary_service import is_valid_map_coordinate

    # Serialize the empty-table check across workers sharing the SQLite file.
    if db.engine.dialect.name == "sqlite":
        db.session.connection().exec_driver_sql("BEGIN IMMEDIATE")
    if TourismPlace.query.first() is None:
        seed_places()
        print("Seeded tourism places.")
    else:
        updated = backfill_place_coordinates()
        db.session.commit()
        print(f"Updated {updated} coordinate pairs.")
    places = TourismPlace.query.all()
    mapped = sum(is_valid_map_coordinate(p.latitude, p.longitude) for p in places)
    print(f"Valid coordinates: {mapped}/{len(places)} tourism places (including food).")


def create_app(config_object=Config):
    # pytest's conftest sets this process-local flag before importing app.py.
    # It prevents a hand-written test that calls create_app() without a
    # config object from silently opening the production SQLite database.
    if os.environ.get("LANCATRIP_TEST_MODE") == "1" and config_object is Config:
        config_object = TestingConfig
    app = Flask(__name__)
    app.config.from_object(config_object)
    if os.environ.get("RENDER") == "true":
        app.logger.getChild("flights").setLevel("INFO")
    app.config["ASSET_VERSION"] = os.environ.get("RENDER_GIT_COMMIT", "")[:12] or None
    if os.environ.get("LANCATRIP_TEST_MODE") == "1" and not app.config.get("TESTING"):
        raise RuntimeError(
            "LANCATRIP_TEST_MODE requires a testing configuration; "
            "production database access is blocked."
        )
    assert_safe_test_database(app.config)

    db.init_app(app)
    login_manager.init_app(app)
    init_babel(app)
    app.jinja_env.globals["translate_ticket_fee"] = translate_ticket_fee
    app.jinja_env.globals["ticket_fee_summary"] = ticket_fee_summary

    app.register_blueprint(user_bp)
    app.register_blueprint(admin_bp)

    @app.before_request
    def force_malay_interface():
        # The application is Malay-only. Existing sessions that still contain
        # the old English choice are normalised without touching user data.
        session["language"] = "ms"

    with app.app_context():
        # Render instances may start with an empty ephemeral filesystem.
        # Create missing tables before compatibility checks or requests query them.
        db.create_all()
        create_default_admin()
        ensure_schema_compatibility()
        if os.environ.get("RENDER") == "true" and not app.testing:
            prepare_places()

    @app.route("/")
    def index():
        return render_template("home.html")

    @app.cli.command("init-db")
    def init_db_command():
        db.create_all()
        create_default_admin()
        from seed import seed_accommodations, seed_places

        seed_places()
        seed_accommodations()
        print("Database initialized with default admin and sample tourism data.")

    @app.cli.command("prepare-places")
    def prepare_places_command():
        """Run once before starting web workers, including on ephemeral Render disks."""
        prepare_places()

    @app.cli.command("init-schema")
    def init_schema_command():
        """Create the database schema and initial admin without importing bulk data."""
        db.create_all()
        create_default_admin()
        print("Database schema and administrator initialized.")

    return app


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


app = create_app()
