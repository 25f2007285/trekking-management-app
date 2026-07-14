from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import datetime
from . import admin
from app.models import Trek
from app import db
from app.decorators import roles_required

@admin.route("/dashboard")
@login_required
@roles_required(["admin"])
def admin_dashboard():
    return render_template("admin/dashboard.html")

@admin.route('trek/create', methods=["GET", "POST"])
def create_trek():
    if request.method == "GET":
        return render_template("admin/create_trek.html")
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        start_date = request.form.get("start_date", "").strip()
        end_date = request.form.get("end_date", "").strip()
        difficulty = request.form.get("diff", "").strip()
        total_slots = request.form.get("slots", "").strip()
        description = request.form.get("desc", "").strip()
        if not total_slots:
            print(total_slots)
            flash("Mention the total slots", "warning")
            return redirect(url_for("admin.create_trek"))
        trek = Trek(title=title,
                    start_date=datetime.fromisoformat(start_date),
                    end_date=datetime.fromisoformat(end_date),
                    difficulty=difficulty,
                    status="pending",
                    total_slots=int(total_slots),
                    description=description,
                    created_by_id = current_user.id)
        db.session.add(trek)
        db.session.commit()
        return redirect(url_for("admin.admin_dashboard"))