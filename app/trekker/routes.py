from flask import render_template
from flask_login import login_required
from . import trekker

@trekker.route("/dashboard")
@login_required
def trekker_dashboard():
    return render_template("trekker/dashboard.html")