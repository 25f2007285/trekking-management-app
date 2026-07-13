from app import db

class Booking(db.Model):
    __tablename__ = "Booking"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("User.id"), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey("Trek.id"), nullable=False)
    status = db.Column(
        db.Enum(
            "pending",
            "approved",
            "completed",
            name="booking_status",
            validate_strings=True
        )
    )
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)