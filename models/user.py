from datetime import datetime

from flask_login import UserMixin

from . import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    failed_attempts = db.Column(db.Integer, default=0, nullable=False)
    account_status = db.Column(db.String(20), default="active", nullable=False)
    language = db.Column(db.String(10), default="en", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    itineraries = db.relationship("Itinerary", back_populates="user", lazy=True)

    @property
    def is_active(self):
        return self.account_status == "active"
