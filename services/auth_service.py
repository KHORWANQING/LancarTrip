import os
import re

from services.i18n import ui_text as _

from werkzeug.security import check_password_hash, generate_password_hash

from models import db
from models.admin import Admin
from models.user import User


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_registration(full_name, email, password, confirm_password):
    errors = []
    if not full_name or not full_name.strip():
        errors.append(_("Full name is required."))
    if not email or not EMAIL_PATTERN.match(email):
        errors.append(_("A valid email address is required."))
    if not password or len(password) < 8:
        errors.append(_("Password must be at least 8 characters."))
    if password != confirm_password:
        errors.append(_("Password confirmation does not match."))
    if email and User.query.filter_by(email=email.lower()).first():
        errors.append(_("This email has already been registered."))
    return errors


def register_user(full_name, email, password, confirm_password):
    errors = validate_registration(full_name, email, password, confirm_password)
    if errors:
        return None, errors

    user = User(
        full_name=full_name.strip(),
        email=email.lower().strip(),
        password_hash=generate_password_hash(password),
    )
    db.session.add(user)
    db.session.commit()
    return user, []


def authenticate_user(email, password):
    normalized_email = (email or "").lower().strip()
    user = User.query.filter_by(email=normalized_email).first()
    if user:
        if user.account_status == "locked":
            return None, _("This account has been locked after five failed login attempts.")
        candidate_password = password or ""
        password_matches = check_password_hash(user.password_hash, candidate_password)

        # Backward compatibility for legacy rows that stored plaintext passwords.
        if not password_matches and user.password_hash == candidate_password:
            user.password_hash = generate_password_hash(candidate_password)
            password_matches = True

        if not password_matches:
            user.failed_attempts += 1
            if user.failed_attempts >= 5:
                user.account_status = "locked"
            db.session.commit()
            return None, _("Invalid email or password.")

        user.failed_attempts = 0
        db.session.commit()
        return user, None

    admin = Admin.query.filter_by(email=normalized_email).first()
    if admin and check_password_hash(admin.password_hash, password or ""):
        return None, _("Please use the admin login page to sign in as an administrator.")

    return None, _("Invalid email or password.")


def authenticate_admin(email, password):
    admin = Admin.query.filter_by(email=(email or "").lower().strip()).first()
    if admin and check_password_hash(admin.password_hash, password or ""):
        return admin
    return None


def create_default_admin():
    if Admin.query.first():
        return
    admin_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    admin_password = os.environ.get("ADMIN_PASSWORD", "")
    if not admin_email or not admin_password:
        return
    admin = Admin(
        name="System Administrator",
        email=admin_email,
        password_hash=generate_password_hash(admin_password),
    )
    db.session.add(admin)
    db.session.commit()
