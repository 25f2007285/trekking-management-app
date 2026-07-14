from app import db

class Staff_Profile(db.Model):
    __tablename__ = "Staff_Profile"
    id = db.Column(db.Integer, primary_key=True)
    bio = db.Column(db.String, nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("User.id"), unique=True)
    approval_status = db.Column(db.Boolean, default=False)
    user = db.relationship("User")
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)