from models import db
from models.admin import Admin
from models.user import User
from services.auth_service import authenticate_user, register_user


def test_register_user_hashes_password(app):
    with app.app_context():
        user, errors = register_user(
            "Test User", "test@example.com", "password123", "password123"
        )

        stored = User.query.filter_by(email="test@example.com").first()

    assert errors == []
    assert user is not None
    assert stored.password_hash != "password123"


def test_failed_login_locks_account_after_five_attempts(app):
    with app.app_context():
        register_user("Test User", "test@example.com", "password123", "password123")
        for _ in range(5):
            user, error = authenticate_user("test@example.com", "wrong-password")
        stored = User.query.filter_by(email="test@example.com").first()

    assert user is None
    assert error == "Invalid email or password."
    assert stored.account_status == "locked"


def test_legacy_plaintext_password_is_upgraded_on_login(app):
    with app.app_context():
        legacy_user = User(
            full_name="Legacy User",
            email="legacy@example.com",
            password_hash="legacy-password-123",
        )
        db.session.add(legacy_user)
        db.session.commit()

        user, error = authenticate_user("legacy@example.com", "legacy-password-123")
        stored = User.query.filter_by(email="legacy@example.com").first()

    assert error is None
    assert user is not None
    assert stored.password_hash != "legacy-password-123"


def test_admin_credentials_are_rejected_with_clear_message(app):
    with app.app_context():
        admin = Admin(
            name="System Administrator",
            email="admin@example.com",
            password_hash="dummy-hash",
        )
        db.session.add(admin)
        db.session.commit()

        user, error = authenticate_user("admin@example.com", "admin12345")

    assert user is None
    assert error == "Please use the admin login page to sign in as an administrator."
