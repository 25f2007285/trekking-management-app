from app import db


class Trek_Staff(db.Model):
    __tablename__ = "Trek_Staff"
    __table_args__ = (
        db.UniqueConstraint("trek_id", "user_id", name="uq_trek_staff_trek_user"),
    )
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("User.id"), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey("Trek.id"), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)
