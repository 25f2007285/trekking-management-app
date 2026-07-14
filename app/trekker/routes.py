from flask import render_template
from flask_login import login_required
from . import trekker
from app.decorators import roles_required

@trekker.route("/dashboard")
@login_required
@roles_required(["trekker", "staff"])
def trekker_dashboard():
    return render_template("trekker/dashboard.html")