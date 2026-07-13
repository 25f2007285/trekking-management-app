from app import db

class User(db.Model):
    __tablename__ = 'User'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String, nullable=False, unique=True)
    first_name = db.Column(db.String)
    last_name = db.Column(db.String)
    role = db.Column(db.Enum(
        "admin",
        "staff",
        "trekker",
        name="user_role",
        validate_strings=True
    ), nullable=False, server_default="trekker")
    email = db.Column(db.String, unique=True)
    password_hash = db.Column(db.String)
    phone_number = db.Column(db.String)
    address_id = db.Column(db.Integer, db.ForeignKey("Address.id"))
    status = db.Column(
        db.Enum(
            "inactive",
            "active",
            "disabled",
            name="user_status",
            validate_strings=True
        ))
    address = db.relationship("Address")
    bookings = db.relationship("Booking")
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)