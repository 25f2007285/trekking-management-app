from flask import render_template
from flask_login import login_required, current_user
from sqlalchemy import select
from . import staff
from app.decorators import roles_required
from app import db
from app.models import Staff_Profile

@staff.route("/dashboard")
@login_required
@roles_required(["staff"])
def staff_dashboard():
    profile = db.session.scalar(select(Staff_Profile).where(Staff_Profile.user_id == current_user.id))
    return render_template("staff/dashboard.html", is_approved = profile.approval_status)