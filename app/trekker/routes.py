from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import select
from . import trekker
from app.decorators import roles_required
from app.models import Trek, Booking, Address, Trek_Staff
from app import db

@trekker.route("/dashboard")
@login_required
@roles_required(["trekker", "staff"])
def trekker_dashboard():
    booked_trek_ids = (
        select(Booking.trek_id)
        .where(Booking.user_id == current_user.id, Booking.status != "cancelled")
        .subquery()
    )
    staff_trek_ids = (
        select(Trek_Staff.trek_id)
        .where(Trek_Staff.user_id == current_user.id)
        .subquery()
    )
    stmt = (
        select(Trek)
        .where(Trek.status == "open", Trek.id.notin_(booked_trek_ids), Trek.id.notin_(staff_trek_ids))
    )
    treks = db.session.scalars(stmt.order_by(Trek.start_date)).all()
    return render_template("trekker/dashboard.html", treks=treks)

@trekker.route("/treks")
@login_required
@roles_required(["trekker", "staff"])
def list_treks():
    booked_trek_ids = (
        select(Booking.trek_id)
        .where(Booking.user_id == current_user.id, Booking.status != "cancelled")
        .subquery()
    )
    staff_trek_ids = (
        select(Trek_Staff.trek_id)
        .where(Trek_Staff.user_id == current_user.id)
        .subquery()
    )
    stmt = (
        select(Trek)
        .where(Trek.status == "open", Trek.id.notin_(booked_trek_ids), Trek.id.notin_(staff_trek_ids)))
    diff_q = request.args.get("difficulty", "").strip()
    loc_q = request.args.get("location", "").strip()
    if diff_q and diff_q not in {"easy", "moderate", "hard", "extreme"}:
        flash("Invalid difficulty filter", "danger")
        return redirect(url_for("trekker.list_treks"))
    if diff_q:
        stmt = stmt.where(Trek.difficulty == diff_q)
    if loc_q:
        stmt = stmt.join(Trek.location).where(
            Address.town_city.ilike(f"%{loc_q}%")
        )
    treks = db.session.scalars(stmt.order_by(Trek.start_date)).all()
    return render_template("trekker/treks.html", treks=treks,
                           diff_q=diff_q, loc_q=loc_q)

@trekker.route("/treks/<int:trek_id>/book", methods=["POST"])
@login_required
@roles_required(["trekker", "staff"])
def book_trek(trek_id):
    trek = db.session.scalar(select(Trek).where(Trek.id == trek_id))
    if not trek:
        flash("Trek not found", "warning")
        return redirect(url_for("trekker.list_treks"))
    if trek.status != "open":
        flash("Trek is not accepting bookings", "warning")
        return redirect(url_for("trekker.list_treks"))
    if trek.remaining_slots() <= 0:
        flash("This trek is fully booked", "warning")
        return redirect(url_for("trekker.list_treks"))
    existing = db.session.scalar(
        select(Booking).where(
            Booking.user_id == current_user.id,
            Booking.trek_id == trek_id,
            Booking.status != "cancelled"
        )
    )
    if existing:
        flash("You already have a booking for this trek", "info")
        return redirect(url_for("trekker.list_treks"))
    staff_assignment = db.session.scalar(
        select(Trek_Staff).where(
            Trek_Staff.trek_id == trek_id,
            Trek_Staff.user_id == current_user.id
        )
    )
    if staff_assignment:
        flash("You are assigned as staff to this trek and cannot register as a trekker", "warning")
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

@trekker.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
@login_required
@roles_required(["trekker", "staff"])
def cancel_booking(booking_id):
    booking = db.session.scalar(
        select(Booking).where(Booking.id == booking_id)
    )
    if not booking:
        flash("Booking not found", "warning")
        return redirect(url_for("trekker.my_bookings"))
    if booking.user_id != current_user.id:
        flash("You can only cancel your own bookings", "warning")
        return redirect(url_for("trekker.my_bookings"))
    if booking.status not in ("pending", "approved"):
        flash("This booking cannot be cancelled", "info")
        return redirect(url_for("trekker.my_bookings"))
    booking.status = "cancelled"
    db.session.commit()
    flash("Booking cancelled successfully", "success")
    return redirect(url_for("trekker.my_bookings"))