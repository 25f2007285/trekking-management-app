from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import datetime
from sqlalchemy import select, func
from . import admin
from app.models import Trek, User, Staff_Profile
from app import db
from app.decorators import roles_required

@admin.route("/dashboard")
@login_required
@roles_required(["admin"])
def admin_dashboard():
    n_users = db.session.scalar(select(func.count()).select_from(User))
    n_staffs = db.session.scalar(select(func.count()).select_from(Staff_Profile))
    n_treks = db.session.scalar(select(func.count()).select_from(Trek))
    return render_template("admin/dashboard.html", n_users=n_users, 
                           n_staffs=n_staffs,
                           n_treks=n_treks)

@admin.route('/trek/create', methods=["GET", "POST"])
@login_required
@roles_required(["admin"])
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

@admin.route("/trek/all")
@login_required
@roles_required(["admin"])
def admin_treks():
    return "Admin_treks"

@admin.route("/user/all")
@login_required
@roles_required(["admin"])
def admin_users():
    users = db.session.scalars(select(User)).all()
    return render_template("admin/users.html", users=users)

@admin.route("/staff/all")
@login_required
@roles_required(["admin"])
def admin_staffs():
    staffs = db.session.scalars(select(Staff_Profile)).all()
    pendings = db.session.scalars(select(Staff_Profile).where(Staff_Profile.approval_status==0)).all()
    return render_template("admin/staffs.html", pendings=pendings, staffs=staffs)

@admin.route("/booking/all")
@login_required
@roles_required(["admin"])
def admin_bookings():
    return "Admin bookings"