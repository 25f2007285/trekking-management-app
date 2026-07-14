from flask import request, render_template, redirect, url_for, flash
from sqlalchemy import select
from flask_login import login_user, login_required, logout_user
from app import db
from app.models import User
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
        address = request.form.get("address", "").strip()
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
        user = User(username=username,
                    name=name,
                    role="trekker",
                    email=email,
                    phone_number=phone_number
                )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        print(db.session.scalar(select(User).where(User.username==username)))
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
        login_user(user)
        flash("Logged in", "success")
        if user.role == "trekker":
            return redirect(url_for("trekker.trekker_dashboard"))
        if user.role == "admin":
            return redirect(url_for("admin.admin_dashboard"))
        if user.role == "staff":
            return redirect(url_for("staff.staff_dashboard"))

@auth.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))