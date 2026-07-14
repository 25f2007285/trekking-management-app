from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import select
from . import trekker
from app.decorators import roles_required
from app.models import Trek, Booking, Address
from app import db

@trekker.route("/dashboard")
@login_required
@roles_required(["trekker", "staff"])
def trekker_dashboard():
    return render_template("trekker/dashboard.html")

@trekker.route("/treks")
@login_required
@roles_required(["trekker", "staff"])
def list_treks():
    treks = db.session.scalars(
        select(Trek).where(Trek.status.in_(["open", "approved"])).order_by(Trek.start_date)
    ).all()
    return render_template("trekker/treks.html", treks=treks)

@trekker.route("/treks/<int:trek_id>/book", methods=["POST"])
@login_required
@roles_required(["trekker"])
def book_trek(trek_id):
    trek = db.session.scalar(select(Trek).where(Trek.id == trek_id))
    if not trek:
        flash("Trek not found", "warning")
        return redirect(url_for("trekker.list_treks"))
    if trek.status not in ("open", "approved"):
        flash("Trek is not accepting bookings", "warning")
        return redirect(url_for("trekker.list_treks"))
    existing = db.session.scalar(
        select(Booking).where(
            Booking.user_id == current_user.id,
            Booking.trek_id == trek_id,
        )
    )
    if existing:
        flash("You already have a booking for this trek", "info")
        return redirect(url_for("trekker.list_treks"))
    booking = Booking(
        user_id=current_user.id,
        trek_id=trek_id,
        status="pending"
    )
    db.session.add(booking)
    db.session.commit()
    flash(f"Booked trek successfully! Waiting for approval.", "success")
    return redirect(url_for("trekker.my_bookings"))

@trekker.route("/bookings")
@login_required
@roles_required(["trekker", "staff"])
def my_bookings():
    bookings = db.session.scalars(
        select(Booking)
        .where(Booking.user_id == current_user.id)
        .order_by(Booking.created_at.desc())
    ).all()
    return render_template("trekker/bookings.html", bookings=bookings)