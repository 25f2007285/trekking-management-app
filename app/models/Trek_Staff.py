from app import db

class Trek_Staff(db.Model):
    __tablename__ = "Trek_Staff"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("User.id"), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey("Trek.id"), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)