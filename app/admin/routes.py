from flask import render_template
from flask_login import login_required
from . import admin
from app.decorators import roles_required

@admin.route("/dashboard")
@login_required
@roles_required(["admin"])
def admin_dashboard():
    return render_template("admin/dashboard.html")