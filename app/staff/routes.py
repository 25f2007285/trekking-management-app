from flask import render_template
from flask_login import login_required
from . import staff

@staff.route("/dashboard")
@login_required
def staff_dashboard():
    return render_template("staff/dashboard.html")