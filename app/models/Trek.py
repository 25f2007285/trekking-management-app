from app import db

class Trek(db.Model):
    __tablename__ = "Trek"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String, nullable=False)
    start_date = db.Column(db.DateTime,nullable=False)
    end_date = db.Column(db.DateTime, nullable=False)
    difficulty = db.Column(
        db.Enum(
            "easy",
            "moderate",
            "hard",
            "extreme",
            name="difficulty",
            validate_strings=True
        )
    )
    status = db.Column(db.Enum(
        "open",
        "close",
        "completed",
        name="trek_status",
        validate_strings=True
    ))
    location_id = db.Column(db.Integer, db.ForeignKey("Address.id"))
    total_slots = db.Column(db.Integer, nullable=False)
    description = db.Column(db.String)
    created_by_id = db.Column(db.Integer, db.ForeignKey("User.id"))
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)
    created_by = db.relationship("User", foreign_keys=[created_by_id])
    location = db.relationship("Address")
    staffs = db.relationship("User", secondary="Trek_Staff")
    bookings = db.relationship("Booking", back_populates="trek", cascade="all, delete-orphan")

    def remaining_slots(self):
        from app.models import Booking
        from sqlalchemy import select, func
        from app import db as _db
        booked = _db.session.scalar(
            select(func.count(Booking.id))
            .where(
                Booking.trek_id == self.id,
                Booking.status.in_(["approved"]),
            )
        )
        return self.total_slots - (booked or 0)