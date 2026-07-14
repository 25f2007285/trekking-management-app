from flask import render_template
from flask_login import login_required
from . import admin

@admin.route("/dashboard")
@login_required
def admin_dashboard():
    return render_template("admin/dashboard.html")