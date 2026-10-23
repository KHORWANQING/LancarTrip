from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_babel import gettext as _

from models import db
from models.place import TourismPlace
from services.admin_service import save_place
from services.auth_service import authenticate_admin


admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            flash(_("Please log in as administrator."), "warning")
            return redirect(url_for("admin.login"))
        return view(*args, **kwargs)

    return wrapped


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        admin = authenticate_admin(request.form.get("email"), request.form.get("password"))
        if admin:
            session["admin_id"] = admin.id
            session["admin_name"] = admin.name
            flash(_("Admin login successful."), "success")
            return redirect(url_for("admin.dashboard"))
        flash(_("Invalid admin email or password."), "danger")
    return render_template("admin/login.html")


@admin_bp.route("/logout")
def logout():
    session.pop("admin_id", None)
    session.pop("admin_name", None)
    flash(_("Admin session ended."), "info")
    return redirect(url_for("admin.login"))


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    active_count = TourismPlace.query.filter_by(status="active").count()
    destination_count = (
        TourismPlace.query.with_entities(TourismPlace.destination).distinct().count()
    )
    return render_template(
        "admin/dashboard.html",
        active_count=active_count,
        destination_count=destination_count,
    )


@admin_bp.route("/places")
@admin_required
def places():
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    query = TourismPlace.query
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            db.or_(
                TourismPlace.place_name.ilike(pattern),
                TourismPlace.destination.ilike(pattern),
            )
        )
    if category:
        query = query.filter(TourismPlace.category == category)
    places = query.order_by(TourismPlace.destination, TourismPlace.place_name).all()
    categories = [
        row.category
        for row in TourismPlace.query.with_entities(TourismPlace.category).distinct()
    ]
    return render_template(
        "admin/places.html",
        places=places,
        categories=sorted(categories),
        search=search,
        selected_category=category,
    )


@admin_bp.route("/place/add", methods=["GET", "POST"])
@admin_required
def add_place():
    place = TourismPlace(status="active")
    if request.method == "POST":
        errors = save_place(place, request.form)
        if not errors:
            flash(_("Tourism place added successfully."), "success")
            return redirect(url_for("admin.places"))
        for error in errors:
            flash(error, "danger")
    return render_template("admin/place_form.html", place=place, title="Add Place")


@admin_bp.route("/place/edit/<int:place_id>", methods=["GET", "POST"])
@admin_required
def edit_place(place_id):
    place = TourismPlace.query.get_or_404(place_id)
    if request.method == "POST":
        errors = save_place(place, request.form)
        if not errors:
            flash(_("Tourism place updated successfully."), "success")
            return redirect(url_for("admin.places"))
        for error in errors:
            flash(error, "danger")
    return render_template("admin/place_form.html", place=place, title="Edit Place")


@admin_bp.route("/place/delete/<int:place_id>", methods=["POST"])
@admin_required
def delete_place(place_id):
    place = TourismPlace.query.get_or_404(place_id)
    place.status = "inactive"
    db.session.commit()
    flash(_("Tourism place marked as inactive."), "success")
    return redirect(url_for("admin.places"))
