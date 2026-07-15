from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import select, func
from datetime import datetime
from . import staff
from app.decorators import roles_required
from app import db
from app.models import Staff_Profile, Trek, Trek_Staff, Booking

@staff.route("/dashboard")
@login_required
@roles_required(["staff"])
def staff_dashboard():
    profile = db.session.scalar(select(Staff_Profile).where(Staff_Profile.user_id == current_user.id))
    treks = db.session.scalars(
        select(Trek)
        .join(Trek_Staff, Trek.id == Trek_Staff.trek_id)
        .where(Trek_Staff.user_id == current_user.id)
        .order_by(Trek.start_date.desc())
    ).all()

    if treks:
        counts = dict(
            db.session.execute(
                select(Booking.trek_id, func.count(Booking.id))
                .where(Booking.trek_id.in_([t.id for t in treks]), Booking.status=="approved")
                .group_by(Booking.trek_id)
            ).all()
        )
        for trek in treks:
            trek.registered_count = counts.get(trek.id, 0)

    now = datetime.now()
    n_upcoming = sum(1 for t in treks if t.start_date > now)
    n_completed = sum(1 for t in treks if t.status == "completed")
    return render_template("staff/dashboard.html",
                           is_approved=profile.approval_status,
                           treks=treks,
                           n_upcoming=n_upcoming,
                           n_completed=n_completed)

@staff.route("/booking/<int:booking_id>/approve", methods=["POST"])
@login_required
@roles_required(["staff"])
def staff_approve_booking(booking_id):
    booking = db.session.scalar(select(Booking).where(Booking.id == booking_id))
    if not booking:
        flash("Booking not found", "warning")
        return redirect(url_for("staff.staff_dashboard"))

    assignment = db.session.scalar(
        select(Trek_Staff).where(
            Trek_Staff.trek_id == booking.trek_id,
            Trek_Staff.user_id == current_user.id,
        )
    )
    if not assignment:
        flash("You are not assigned to this trek", "warning")
        return redirect(url_for("staff.staff_dashboard"))

    if booking.status != "pending":
        flash("Booking is not in pending status", "info")
        return redirect(url_for("staff.trek_details", trek_id=booking.trek_id))

    if booking.trek.status != "open":
        flash("Cannot approve - trek is not accepting bookings", "warning")
        return redirect(url_for("staff.trek_details", trek_id=booking.trek_id))

    if booking.trek.remaining_slots() <= 0:
        flash("Cannot approve - trek is fully booked", "warning")
        return redirect(url_for("staff.trek_details", trek_id=booking.trek_id))

    booking.status = "approved"
    db.session.commit()

    if booking.trek.remaining_slots() <= 0:
        booking.trek.status = "close"
        db.session.commit()
        flash(f"All slots filled - trek closed", "info")

    flash(f"Approved booking for {booking.user.name}", "success")
    return redirect(url_for("staff.trek_details", trek_id=booking.trek_id))

@staff.route("/booking/<int:booking_id>/cancel", methods=["POST"])
@login_required
@roles_required(["staff"])
def staff_cancel_booking(booking_id):
    booking = db.session.scalar(select(Booking).where(Booking.id == booking_id))
    if not booking:
        flash("Booking not found", "warning")
        return redirect(url_for("staff.staff_dashboard"))

    assignment = db.session.scalar(
        select(Trek_Staff).where(
            Trek_Staff.trek_id == booking.trek_id,
            Trek_Staff.user_id == current_user.id,
        )
    )
    if not assignment:
        flash("You are not assigned to this trek", "warning")
        return redirect(url_for("staff.staff_dashboard"))

    if booking.status not in ("pending", "approved"):
        flash("Booking is not in pending or approved status", "info")
        return redirect(url_for("staff.trek_details", trek_id=booking.trek_id))

    booking.status = "cancelled"
    db.session.commit()
    flash(f"Cancelled booking for {booking.user.name}", "info")
    return redirect(url_for("staff.trek_details", trek_id=booking.trek_id))

@staff.route("/trek/<int:trek_id>/details", methods=["GET", "POST"])
@login_required
@roles_required(["staff"])
def trek_details(trek_id):
    trek = db.session.scalar(
        select(Trek)
        .join(Trek_Staff, Trek.id == Trek_Staff.trek_id)
        .where(Trek.id == trek_id, Trek_Staff.user_id == current_user.id)
    )
    if not trek:
        flash("Trek not found or you are not assigned to it", "warning")
        return redirect(url_for("staff.staff_dashboard"))

    bookings = db.session.scalars(
        select(Booking)
        .where(Booking.trek_id == trek.id, Booking.status != "cancelled")
        .order_by(Booking.created_at.desc())
    ).all()

    if request.method == "GET":
        return render_template("staff/trek_details.html", trek=trek, bookings=bookings)

    if request.method == "POST":
        new_status = request.form.get("status", "").strip()
        if new_status in {"open", "close", "completed"}:
            trek.status = new_status
            if new_status == "completed":
                bookings = db.session.scalars(
                    select(Booking).where(
                        Booking.trek_id == trek.id,
                        Booking.status.in_(["approved", "pending"])
                    )
                ).all()
                for b in bookings:
                    b.status = "completed" if b.status == "approved" else "cancelled"
        else:
            flash("Invalid status", "error")
            return redirect(url_for("staff.trek_details", trek_id=trek.id))

        total_slots = request.form.get("slots", "").strip()
        if not total_slots:
            flash("Mention the total slots", "warning")
            return redirect(url_for("staff.trek_details", trek_id=trek.id))
        if int(total_slots) < 1:
            flash("Total slots must be at least 1", "error")
            return redirect(url_for("staff.trek_details", trek_id=trek.id))

        trek.total_slots = int(total_slots)
        db.session.commit()
        flash(f'Updated trek', "success")
        return redirect(url_for("staff.staff_dashboard"))