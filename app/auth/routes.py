from flask import request, render_template, redirect, url_for, flash
from sqlalchemy import select
from flask_login import login_user, login_required, logout_user, current_user
from app import db
from app.models import User, Staff_Profile, Address
from . import auth

@auth.route("/register", methods=["GET","POST"])
def register():
    if request.method=="GET":
        return render_template("auth/register.html")
    if request.method=="POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone_number = request.form.get("phone_number", "").strip()
        street = request.form.get("street", "").strip()
        town_city = request.form.get("town_city", "").strip()
        state = request.form.get("state", "").strip()
        country = request.form.get("country", "").strip()
        if not username:
            flash("Username should not be empty", "warning")
            return redirect(url_for("auth.register"))
        if not password:
            flash("Password should not be empty", "warning")
            return redirect(url_for("auth.register"))
        if not name:
            flash("Name should not be empty", "warning")
            return redirect(url_for("auth.register"))
        username_exists = db.session.scalar(select(User).where(User.username==username))
        email_exists = db.session.scalar(select(User).where(User.email==email))
        if username_exists:
            flash("Username already in use", "warning")
            return redirect(url_for("auth.register"))
        if email_exists:
            flash("Email already in use", "warning")
            return redirect(url_for("auth.register"))
        address = Address(
            street=street,
            town_city=town_city,
            state=state,
            country=country,
        )
        db.session.add(address)
        db.session.flush()
        user = User(username=username,
                    name=name,
                    role="trekker",
                    email=email,
                    phone_number=phone_number,
                    status="active",
                    address_id=address.id
                )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash("Registered successfully", "success")
        return redirect(url_for("auth.login"))
    
@auth.route("/login", methods=["GET","POST"])
def login():
    if request.method == "GET":
        return render_template("auth/login.html")
    if request.method == "POST":
        username = request.form.get("username").strip()
        password = request.form.get("password")
        if not username:
            flash("Username should not be empty", "warning")
            return redirect(url_for("auth.login"))
        if not password:
            flash("Password should not be empty", "warning")
            return redirect(url_for("auth.login"))
        user = db.session.scalar(select(User).where(User.username==username))
        if not user:
            flash("Incorrect username", "warning")
            return redirect(url_for("auth.register"))
        if not user.check_password(password):
            flash("Incorrect password", "warning")
            return redirect(url_for("auth.login"))
        if user.blacklisted:
            flash("Your account has been blacklisted. Contact admin.", "warning")
            return redirect(url_for("auth.login"))
        login_user(user)
        flash("Logged in", "success")
        if user.role == "trekker":
            return redirect(url_for("trekker.trekker_dashboard"))
        if user.role == "admin":
            return redirect(url_for("admin.admin_dashboard"))
        if user.role == "staff":
            return redirect(url_for("staff.staff_dashboard"))

@login_required
@auth.route("/staff_application", methods=["GET", "POST"])
def staff_application():
    if request.method == "GET":
        return render_template("auth/staff_application.html")
    if request.method == "POST":
        bio = request.form.get("bio", "").strip()
        yoe = request.form.get("yoe", "").strip()
        if not yoe:
            yoe = 0
        else:
            yoe = int(yoe)
        emergency_contact = request.form.get("emergency_contact", "").strip()
        profile = db.session.scalar(select(Staff_Profile).where(Staff_Profile.user_id == current_user.id))
        if profile:
            flash("You have already applied")
            return redirect(url_for("staff.staff_dashboard"))
        new_profile = Staff_Profile(bio=bio, yoe=yoe, emergency_contact=emergency_contact, user_id=current_user.id,)
        db.session.add(new_profile)
        user = db.session.scalar(select(User).where(User.id==current_user.id))
        user.role = "staff"
        db.session.commit()

        login_user(user)
        return redirect(url_for("staff.staff_dashboard"))

@auth.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    staff_profile = None
    if current_user.role == "staff":
        staff_profile = db.session.scalar(
            select(Staff_Profile).where(Staff_Profile.user_id == current_user.id)
        )

    if request.method == "GET":
        return render_template("auth/profile.html", staff_profile=staff_profile)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone_number = request.form.get("phone_number", "").strip()

        if not name:
            flash("Name should not be empty", "warning")
            return redirect(url_for("auth.profile"))

        email_exists = db.session.scalar(
            select(User).where(User.email == email, User.id != current_user.id)
        )
        if email_exists:
            flash("Email already in use", "warning")
            return redirect(url_for("auth.profile"))

        user = db.session.scalar(select(User).where(User.id == current_user.id))
        user.name = name
        user.email = email
        user.phone_number = phone_number

        if not user.address:
            user.address = Address()
            db.session.add(user.address)
        user.address.street = request.form.get("street", "").strip()
        user.address.town_city = request.form.get("town_city", "").strip()
        user.address.state = request.form.get("state", "").strip()
        user.address.country = request.form.get("country", "").strip()

        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")
        if new_password or confirm_password:
            if new_password != confirm_password:
                flash("Passwords do not match", "warning")
                return redirect(url_for("auth.profile"))
            if not new_password:
                flash("Password should not be empty", "warning")
                return redirect(url_for("auth.profile"))
            user.set_password(new_password)

        if staff_profile:
            staff_profile.bio = request.form.get("bio", "").strip()
            yoe = request.form.get("yoe", "").strip()
            staff_profile.yoe = int(yoe) if yoe else 0
            staff_profile.emergency_contact = request.form.get("emergency_contact", "").strip()

        db.session.commit()
        flash("Profile updated successfully", "success")
        return redirect(url_for("auth.profile"))


@auth.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))