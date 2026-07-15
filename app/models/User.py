from flask_login import UserMixin
from app import db
from app import bcrypt
class User(db.Model, UserMixin):
    __tablename__ = 'User'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String, nullable=False, unique=True)
    name = db.Column(db.String)
    role = db.Column(db.Enum(
        "admin",
        "staff",
        "trekker",
        name="user_role",
        validate_strings=True
    ), nullable=False, server_default="trekker")
    email = db.Column(db.String, unique=True, nullable=True)
    password_hash = db.Column(db.String, nullable=False)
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
    blacklisted = db.Column(db.Boolean, default=False)
    address = db.relationship("Address")
    staff_profile = db.relationship("Staff_Profile", back_populates="user", uselist=False, foreign_keys="Staff_Profile.user_id")
    bookings = db.relationship("Booking", back_populates="user")
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)

    def set_password(self, pswd):
        self.password_hash = bcrypt.generate_password_hash(pswd).decode("utf-8")
    
    def check_password(self, pswd):
        return bcrypt.check_password_hash(self.password_hash, pswd)