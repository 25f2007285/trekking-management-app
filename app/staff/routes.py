from flask import render_template
from flask_login import login_required
from . import staff
from app.decorators import role_required

@staff.route("/dashboard")
@login_required
@role_required("staff")
def staff_dashboard():
    return render_template("staff/dashboard.html")