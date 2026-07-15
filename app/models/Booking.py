from app import db

class Booking(db.Model):
    __tablename__ = "Booking"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("User.id"), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey("Trek.id"), nullable=False)
    status = db.Column(
        db.Enum(
            "cancelled",
            "pending",
            "approved",
            "completed",
            name="booking_status",
            validate_strings=True
        )
    )
    user = db.relationship("User", back_populates="bookings")
    trek = db.relationship("Trek", back_populates="bookings")
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)