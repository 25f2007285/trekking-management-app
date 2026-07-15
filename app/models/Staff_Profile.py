from app import db

class Staff_Profile(db.Model):
    __tablename__ = "Staff_Profile"
    id = db.Column(db.Integer, primary_key=True)
    bio = db.Column(db.String)
    yoe = db.Column(db.Integer)
    user_id = db.Column(db.Integer, db.ForeignKey("User.id"), unique=True)
    approval_status = db.Column(db.Boolean, default=False)
    approved_by = db.Column(db.Integer, db.ForeignKey("User.id"))
    user = db.relationship("User", back_populates="staff_profile", foreign_keys=[user_id])
    emergency_contact = db.Column(db.String)
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)