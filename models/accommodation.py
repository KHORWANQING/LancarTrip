from . import db


class Accommodation(db.Model):
    __tablename__ = "accommodations"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(180), nullable=False, unique=True)
    name_ms = db.Column(db.String(180), nullable=False)
    destination = db.Column(db.String(120), nullable=False, index=True)
    address = db.Column(db.String(255), nullable=False)
    address_ms = db.Column(db.String(255), nullable=False)
    estimated_nightly_price = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default="active", nullable=False)
