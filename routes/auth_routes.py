from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_user, logout_user
from flask_babel import gettext as _

from models.admin import Admin
from services.auth_service import authenticate_user, register_user


auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for("user.dashboard"))
    if request.method == "POST":
        user, errors = register_user(
            request.form.get("full_name"),
            request.form.get("email"),
            request.form.get("password"),
            request.form.get("confirm_password"),
        )
        if user:
            flash(_("Registration successful. Please log in."), "success")
            return redirect(url_for("auth.login"))
        for error in errors:
            flash(error, "danger")
    return render_template("signup.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("user.dashboard"))
    if request.method == "POST":
        user, error = authenticate_user(
            request.form.get("email"), request.form.get("password")
        )
        if user:
            login_user(user)
            flash(_("Login successful."), "success")
            return redirect(url_for("user.dashboard"))
        admin = Admin.query.filter_by(email=(request.form.get("email") or "").lower().strip()).first()
        if admin and admin.password_hash and request.form.get("password"):
            from werkzeug.security import check_password_hash
            if check_password_hash(admin.password_hash, request.form.get("password") or ""):
                session["admin_id"] = admin.id
                session["admin_name"] = admin.name
                flash(_("Admin login successful."), "success")
                return redirect(url_for("admin.dashboard"))
        flash(error, "danger")
    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    logout_user()
    flash(_("You have been logged out."), "info")
    return redirect(url_for("auth.login"))
