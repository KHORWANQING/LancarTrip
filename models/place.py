from . import db


class TourismPlace(db.Model):
    __tablename__ = "tourism_places"

    id = db.Column(db.Integer, primary_key=True)
    place_name = db.Column(db.String(180), nullable=False)
    place_name_ms = db.Column(db.String(180))
    destination = db.Column(db.String(120), nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False, index=True)
    category_ms = db.Column(db.String(80))
    address = db.Column(db.String(255), nullable=False)
    address_ms = db.Column(db.String(255))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    dietary_status = db.Column(db.String(30))
    operating_hours = db.Column(db.String(120), nullable=False)
    operating_hours_ms = db.Column(db.String(120))
    description = db.Column(db.Text)
    description_ms = db.Column(db.Text)
    estimated_visit_duration = db.Column(db.String(80))
    entrance_fee = db.Column(db.String(80))
    entrance_fee_ms = db.Column(db.String(80))
    price_range = db.Column(db.String(40))
    contact_info = db.Column(db.String(160))
    status = db.Column(db.String(20), default="active", nullable=False)

    itinerary_details = db.relationship("ItineraryDetail", back_populates="place")
    dietary_evidence = db.relationship(
        "RestaurantDietaryEvidence",
        back_populates="place",
        lazy=True,
    )
