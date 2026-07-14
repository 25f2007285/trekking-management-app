from flask import render_template
from flask_login import login_required, current_user
from sqlalchemy import select, func
from datetime import datetime
from . import staff
from app.decorators import roles_required
from app import db
from app.models import Staff_Profile, Trek, Trek_Staff

@staff.route("/dashboard")
@login_required
@roles_required(["staff"])
def staff_dashboard():
    profile = db.session.scalar(select(Staff_Profile).where(Staff_Profile.user_id == current_user.id))
    treks = db.session.scalars(
        select(Trek)
        .join(Trek_Staff, Trek.id == Trek_Staff.trek_id)
        .where(Trek_Staff.user_id == current_user.id)
        .order_by(Trek.start_date.desc())
    ).all()
    now = datetime.now()
    n_upcoming = sum(1 for t in treks if t.start_date > now)
    n_completed = sum(1 for t in treks if t.status == "completed")
    return render_template("staff/dashboard.html",
                           is_approved=profile.approval_status,
                           treks=treks,
                           n_upcoming=n_upcoming,
                           n_completed=n_completed)