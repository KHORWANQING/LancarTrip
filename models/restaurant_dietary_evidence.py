from . import db


class RestaurantDietaryEvidence(db.Model):
    """Auditable dietary evidence for a food venue or a specific dish."""

    __tablename__ = "restaurant_dietary_evidence"
    __table_args__ = (
        db.CheckConstraint("scope IN ('venue', 'dish')", name="ck_dietary_evidence_scope"),
        db.CheckConstraint(
            "scope != 'dish' OR (dish_name IS NOT NULL AND length(trim(dish_name)) > 0)",
            name="ck_dietary_evidence_dish_name",
        ),
        db.CheckConstraint(
            "halal_status IN ('unknown', 'unverified', 'restaurant_claim', 'official_certified', 'not_halal')",
            name="ck_dietary_evidence_halal_status",
        ),
        db.CheckConstraint(
            "halal_evidence_type IN ('none', 'restaurant_statement', 'official_certificate', 'official_directory', 'other')",
            name="ck_dietary_evidence_halal_type",
        ),
        db.CheckConstraint(
            "allergen_status IN ('unknown', 'verified_contains', 'verified_free', 'not_applicable')",
            name="ck_dietary_evidence_allergen_status",
        ),
        db.CheckConstraint(
            "cross_contact_status IN ('unknown', 'controlled', 'possible', 'not_controlled')",
            name="ck_dietary_evidence_cross_contact",
        ),
        db.CheckConstraint(
            "halal_status != 'official_certified' OR "
            "(halal_source_url IS NOT NULL AND length(trim(halal_source_url)) > 0 "
            "AND halal_verified_at IS NOT NULL)",
            name="ck_dietary_evidence_certification_source",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    place_id = db.Column(
        db.Integer,
        db.ForeignKey("tourism_places.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    scope = db.Column(
        db.String(10), nullable=False, default="venue", server_default=db.text("'venue'"),
    )
    dish_name = db.Column(db.String(180))

    halal_status = db.Column(
        db.String(24), nullable=False, default="unknown", server_default=db.text("'unknown'"),
    )
    halal_evidence_type = db.Column(
        db.String(28), nullable=False, default="none", server_default=db.text("'none'"),
    )
    halal_source_url = db.Column(db.String(500))
    halal_verified_at = db.Column(db.Date)
    halal_valid_until = db.Column(db.Date)

    allergen_status = db.Column(
        db.String(24), nullable=False, default="unknown", server_default=db.text("'unknown'"),
    )
    # JSON object keyed by a normalized allergen name. Each value must carry
    # its own status, source_url, verified_at and cross_contact_status.
    allergen_evidence_json = db.Column(db.Text)
    cross_contact_status = db.Column(
        db.String(20), nullable=False, default="unknown", server_default=db.text("'unknown'"),
    )

    source_url = db.Column(db.String(500))
    verified_at = db.Column(db.Date)
    reverification_due_at = db.Column(db.Date)
    notes_ms = db.Column(db.Text)

    place = db.relationship("TourismPlace", back_populates="dietary_evidence")
