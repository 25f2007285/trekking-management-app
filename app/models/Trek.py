from app import db

class Trek(db.Model):
    __tablename__ = "Trek"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String, nullable=False)
    start_date = db.Column(db.DateTime)
    end_date = db.Column(db.DateTime)
    difficulty = db.Column(
        db.Enum(
            "easy",
            "moderate",
            "hard",
            "extreme",
            name="difficulty",
            validate_strings=True
        )
    ),
    status = db.Column(db.Enum(
        "pending",
        "approved",
        "open",
        "close",
        "completed",
        name="trek_status",
        validate_strings=True
    ))
    location_id = db.Column(db.Integer, db.ForeignKey("Address.id"))
    available_slots = db.Column(db.Integer)
    description = db.Column(db.String)
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)
    location = db.relationship("Address")
    staffs = db.relationship("User", secondary="Trek_Staff")