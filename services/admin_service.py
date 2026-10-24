from models import db
from models.place import TourismPlace
from services.i18n import ui_text as _


REQUIRED_PLACE_FIELDS = [
    "place_name",
    "destination",
    "category",
    "address",
    "operating_hours",
]


def validate_place_data(data):
    errors = []
    fields = {
        "place_name": ("place_name", "place_name_ms"),
        "destination": ("destination",),
        "category": ("category", "category_ms"),
        "address": ("address", "address_ms"),
        "operating_hours": ("operating_hours", "operating_hours_ms"),
    }
    for field in REQUIRED_PLACE_FIELDS:
        if not any(data.get(option, "").strip() for option in fields[field]):
            errors.append(_(f"{field.replace('_', ' ').title()} is required."))
    return errors


def save_place(place, data):
    errors = validate_place_data(data)
    if errors:
        return errors

    place.place_name = data.get("place_name", "").strip() or data.get("place_name_ms", "").strip()
    place.place_name_ms = data.get("place_name_ms", "").strip() or place.place_name
    place.destination = data["destination"].strip()
    place.category = (data.get("category", "").strip() or data.get("category_ms", "").strip()).title()
    place.category_ms = data.get("category_ms", "").strip() or place.category
    place.address = data.get("address", "").strip() or data.get("address_ms", "").strip()
    place.address_ms = data.get("address_ms", "").strip() or place.address
    for field in ("latitude", "longitude"):
        raw_value = data.get(field, "").strip()
        if not raw_value:
            setattr(place, field, None)
            continue
        try:
            value = float(raw_value)
        except ValueError:
            errors.append(_(f"{field.title()} must be a number."))
            continue
        if field == "latitude" and not -90 <= value <= 90:
            errors.append(_("Latitude must be between -90 and 90."))
        if field == "longitude" and not -180 <= value <= 180:
            errors.append(_("Longitude must be between -180 and 180."))
        setattr(place, field, value)
    if errors:
        return errors
    place.operating_hours = data.get("operating_hours", "").strip() or data.get("operating_hours_ms", "").strip()
    place.operating_hours_ms = data.get("operating_hours_ms", "").strip() or place.operating_hours
    place.description = data.get("description", "").strip()
    place.description_ms = data.get("description_ms", "").strip() or place.description
    place.estimated_visit_duration = data.get("estimated_visit_duration", "").strip()
    place.entrance_fee = data.get("entrance_fee", "").strip()
    place.entrance_fee_ms = data.get("entrance_fee_ms", "").strip()
    place.price_range = data.get("price_range", "").strip() or None
    place.contact_info = data.get("contact_info", "").strip()
    place.dietary_status = data.get("dietary_status", "").strip() or None
    place.status = data.get("status", "active")

    db.session.add(place)
    db.session.commit()
    return []
