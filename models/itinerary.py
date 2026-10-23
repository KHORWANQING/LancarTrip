from datetime import datetime

from . import db


class Itinerary(db.Model):
    __tablename__ = "itineraries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    destination = db.Column(db.String(120), nullable=False)
    duration = db.Column(db.Integer, nullable=False)
    generated_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    saved_status = db.Column(db.Boolean, default=False, nullable=False)
    preferences_json = db.Column(db.Text, nullable=False, default="{}")
    variant = db.Column(db.Integer, nullable=False, default=0)

    user = db.relationship("User", back_populates="itineraries")
    details = db.relationship(
        "ItineraryDetail",
        back_populates="itinerary",
        cascade="all, delete-orphan",
        order_by="ItineraryDetail.day_number, ItineraryDetail.sequence_number",
    )


class ItineraryDetail(db.Model):
    __tablename__ = "itinerary_details"

    id = db.Column(db.Integer, primary_key=True)
    itinerary_id = db.Column(db.Integer, db.ForeignKey("itineraries.id"), nullable=False)
    day_number = db.Column(db.Integer, nullable=False)
    sequence_number = db.Column(db.Integer, nullable=False)
    place_id = db.Column(db.Integer, db.ForeignKey("tourism_places.id"), nullable=False)
    suggested_time = db.Column(db.String(40), nullable=False)

    itinerary = db.relationship("Itinerary", back_populates="details")
    place = db.relationship("TourismPlace", back_populates="itinerary_details")
