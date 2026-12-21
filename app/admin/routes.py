from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import datetime
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from . import admin
from app.models import Trek, User, Staff_Profile, Address, Trek_Staff, Booking
from app import db
from app.booking_ops import approve_booking_atomic
from app.decorators import roles_required

DIFFICULTIES = {"easy", "moderate", "hard", "extreme"}


def _parse_int(value):
    """Return int(value) or None instead of raising on bad user input."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None

@admin.route("/dashboard")
@login_required
@roles_required(["admin"])
def admin_dashboard():
    n_users = db.session.scalar(select(func.count()).select_from(User))
    n_staffs = db.session.scalar(select(func.count()).select_from(Staff_Profile).where(Staff_Profile.approval_status == True))
    n_treks = db.session.scalar(select(func.count()).select_from(Trek))
    n_bookings = db.session.scalar(select(func.count()).select_from(Booking))
    return render_template("admin/dashboard.html", n_users=n_users, 
                           n_staffs=n_staffs,
                           n_treks=n_treks,
                           n_bookings=n_bookings)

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
        if not title:
            flash("Title should not be empty", "warning")
            return redirect(url_for("admin.create_trek"))
        if difficulty not in DIFFICULTIES:
            flash("Invalid difficulty selected", "danger")
            return redirect(url_for("admin.create_trek"))
        try:
            start_date = datetime.fromisoformat(start_date)
            end_date = datetime.fromisoformat(end_date)
        except ValueError:
            flash("Start and end dates must be valid dates", "danger")
            return redirect(url_for("admin.create_trek"))
        if start_date < datetime.now():
            flash("Start date can't be earlier than current time", "danger")
            return redirect(url_for("admin.create_trek"))
        if start_date > end_date:
            flash("Start date can't be later than end date", "danger")
            return redirect(url_for("admin.create_trek"))
        if not total_slots:
            flash("Mention the total slots", "warning")
            return redirect(url_for("admin.create_trek"))
        slots = _parse_int(total_slots)
        if slots is None or slots < 1 or slots > 1000:
            flash("Total slots must be a whole number between 1 and 1000", "danger")
            return redirect(url_for("admin.create_trek"))
        street = request.form.get("street", "").strip()
        town_city = request.form.get("town_city", "").strip()
        state = request.form.get("state", "").strip()
        country = request.form.get("country", "").strip()
        location = Address(
            street=street,
            town_city=town_city,
            state=state,
            country=country,
        )
        db.session.add(location)
        db.session.flush()
        trek = Trek(title=title,
                    start_date=start_date,
                    end_date=end_date,
                    difficulty=difficulty,
                    status="open",
                    total_slots=slots,
                    description=description,
                    location_id=location.id,
                    created_by_id = current_user.id)
        db.session.add(trek)
        db.session.commit()
        flash(f'Created trek "{trek.title}"', "success")
        return redirect(url_for("admin.admin_dashboard"))

@admin.route("/trek/all")
@login_required
@roles_required(["admin"])
def admin_treks():
    name_q = request.args.get("search_name", "").strip()
    id_q = request.args.get("search_id", "").strip()
    stmt = select(Trek).order_by(Trek.created_at.desc())

    if name_q:
        stmt = stmt.where(Trek.title.ilike(f"%{name_q}%"))
    if id_q:
        trek_id = _parse_int(id_q)
        if trek_id is None:
            flash("Trek ID must be a whole number", "danger")
            return redirect(url_for("admin.admin_treks"))
        stmt = stmt.where(Trek.id == trek_id)
    treks = db.session.scalars(stmt).all()
    return render_template("admin/treks.html", treks=treks, name_q=name_q, id_q=id_q)

@admin.route("/trek/<int:trek_id>/edit", methods=["GET", "POST"])
@login_required
@roles_required(["admin"])
def edit_trek(trek_id):
    trek = db.session.scalar(select(Trek).where(Trek.id == trek_id))
    if not trek:
        flash("Trek not found", "warning")
        return redirect(url_for("admin.admin_treks"))
    if request.method == "GET":
        return render_template("admin/edit_trek.html", trek=trek)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        start_date = request.form.get("start_date", "").strip()
        end_date = request.form.get("end_date", "").strip()
        difficulty = request.form.get("diff", "").strip()
        total_slots = request.form.get("slots", "").strip()
        description = request.form.get("desc", "").strip()
        if not title:
            flash("Title should not be empty", "warning")
            return redirect(url_for("admin.edit_trek", trek_id=trek.id))
        if difficulty not in DIFFICULTIES:
            flash("Invalid difficulty selected", "danger")
            return redirect(url_for("admin.edit_trek", trek_id=trek.id))
        if not total_slots:
            flash("Mention the total slots", "warning")
            return redirect(url_for("admin.edit_trek", trek_id=trek.id))
        slots = _parse_int(total_slots)
        if slots is None or slots < 1 or slots > 1000:
            flash("Total slots must be a whole number between 1 and 1000", "danger")
            return redirect(url_for("admin.edit_trek", trek_id=trek.id))
        new_start = trek.start_date
        new_end = trek.end_date
        try:
            if start_date:
                new_start = datetime.fromisoformat(start_date)
            if end_date:
                new_end = datetime.fromisoformat(end_date)
        except ValueError:
            flash("Start and end dates must be valid dates", "danger")
            return redirect(url_for("admin.edit_trek", trek_id=trek.id))
        if new_start and new_end and new_start > new_end:
            flash("Start date can't be later than end date", "danger")
            return redirect(url_for("admin.edit_trek", trek_id=trek.id))
        trek.title = title
        trek.difficulty = difficulty
        trek.description = description
        trek.total_slots = slots
        trek.start_date = new_start
        trek.end_date = new_end
        if not trek.location:
            trek.location = Address()
            db.session.add(trek.location)
        trek.location.street = request.form.get("street", "").strip()
        trek.location.town_city = request.form.get("town_city", "").strip()
        trek.location.state = request.form.get("state", "").strip()
        trek.location.country = request.form.get("country", "").strip()
        db.session.commit()
        flash(f'Updated trek "{trek.title}"', "success")
        return redirect(url_for("admin.admin_treks"))

@admin.route("/trek/<int:trek_id>/delete", methods=["POST"])
@login_required
@roles_required(["admin"])
def delete_trek(trek_id):
    trek = db.session.scalar(select(Trek).where(Trek.id == trek_id))
    if not trek:
        flash("Trek not found", "warning")
        return redirect(url_for("admin.admin_treks"))
    db.session.delete(trek)
    db.session.commit()
    flash(f'Deleted trek "{trek.title}"', "info")
    return redirect(url_for("admin.admin_treks"))

@admin.route("/user/all")
@login_required
@roles_required(["admin"])
def admin_users():
    uname_q = request.args.get("search_uname", "").strip()
    id_q = request.args.get("search_id", "").strip()
    stmt = select(User)
    if uname_q:
        stmt = stmt.where(User.username.ilike(f"%{uname_q}%"))
    if id_q:
        user_id = _parse_int(id_q)
        if user_id is None:
            flash("User ID must be a whole number", "danger")
            return redirect(url_for("admin.admin_users"))
        stmt = stmt.where(User.id == user_id)
    users = db.session.scalars(stmt).all()
    staff_profiles = db.session.scalars(select(Staff_Profile)).all()
    staff_approval = {sp.user_id: sp.approval_status for sp in staff_profiles}
    for user in users:
        user.staff_approval_status = staff_approval.get(user.id)
    return render_template("admin/users.html", users=users, uname_q=uname_q, id_q=id_q)

@admin.route("/staff/all")
@login_required
@roles_required(["admin"])
def admin_staffs():
    uname_q = request.args.get("search_uname", "").strip()
    id_q = request.args.get("search_id", "").strip()

    pending_stmt = select(Staff_Profile).where(Staff_Profile.approval_status == 0)
    staff_stmt = select(Staff_Profile).where(Staff_Profile.approval_status == 1)

    if uname_q or id_q:
        pending_stmt = pending_stmt.join(Staff_Profile.user)
        staff_stmt = staff_stmt.join(Staff_Profile.user)
    if uname_q:
        pending_stmt = pending_stmt.where(User.username.ilike(f"%{uname_q}%"))
        staff_stmt = staff_stmt.where(User.username.ilike(f"%{uname_q}%"))
    if id_q:
        user_id = _parse_int(id_q)
        if user_id is None:
            flash("User ID must be a whole number", "danger")
            return redirect(url_for("admin.admin_staffs"))
        pending_stmt = pending_stmt.where(User.id == user_id)
        staff_stmt = staff_stmt.where(User.id == user_id)

    pendings = db.session.scalars(pending_stmt).all()
    staffs = db.session.scalars(staff_stmt).all()
    return render_template("admin/staffs.html", pendings=pendings, staffs=staffs,
                           uname_q=uname_q, id_q=id_q)

@admin.route("/staff/<int:profile_id>")
@login_required
@roles_required(["admin"])
def staff_detail(profile_id):
    profile = db.session.scalar(select(Staff_Profile).where(Staff_Profile.id == profile_id))
    if not profile:
        flash("Staff profile not found", "warning")
        return redirect(url_for("admin.admin_staffs"))
    return render_template("admin/staff_detail.html", profile=profile)

@admin.route("/staff/<int:profile_id>/approve", methods=["POST"])
@login_required
@roles_required(["admin"])
def approve_staff(profile_id):
    profile = db.session.scalar(select(Staff_Profile).where(Staff_Profile.id == profile_id))
    if not profile:
        flash("Staff profile not found", "warning")
        return redirect(url_for("admin.admin_staffs"))
    profile.approval_status = True
    profile.approved_by = current_user.id
    profile.user.role = "staff"
    db.session.commit()
    flash(f"Approved {profile.user.name} as staff", "success")
    return redirect(url_for("admin.admin_staffs"))

@admin.route("/staff/<int:profile_id>/reject", methods=["POST"])
@login_required
@roles_required(["admin"])
def reject_staff(profile_id):
    profile = db.session.scalar(select(Staff_Profile).where(Staff_Profile.id == profile_id))
    if not profile:
        flash("Staff profile not found", "warning")
        return redirect(url_for("admin.admin_staffs"))
    user = profile.user
    user.role = "trekker"
    db.session.delete(profile)
    db.session.commit()
    flash(f"Rejected {user.name}'s staff application", "info")
    return redirect(url_for("admin.admin_staffs"))

@admin.route("/user/<int:user_id>/blacklist", methods=["POST"])
@login_required
@roles_required(["admin"])
def blacklist_user(user_id):
    user = db.session.scalar(select(User).where(User.id == user_id))
    if not user:
        flash("User not found", "warning")
        return redirect(url_for("admin.admin_users"))
    if user.role == "admin":
        flash("Cannot blacklist an admin", "warning")
        return redirect(url_for("admin.admin_users"))
    user.blacklisted = True
    db.session.commit()
    flash(f"Blacklisted {user.name}", "warning")
    return redirect(url_for("admin.admin_users"))

@admin.route("/user/<int:user_id>/unblacklist", methods=["POST"])
@login_required
@roles_required(["admin"])
def unblacklist_user(user_id):
    user = db.session.scalar(select(User).where(User.id == user_id))
    if not user:
        flash("User not found", "warning")
        return redirect(url_for("admin.admin_users"))
    user.blacklisted = False
    db.session.commit()
    flash(f"Removed blacklist for {user.name}", "success")
    return redirect(url_for("admin.admin_users"))

@admin.route("/trek/<int:trek_id>/staff")
@login_required
@roles_required(["admin"])
def trek_staff(trek_id):
    trek = db.session.scalar(select(Trek).where(Trek.id == trek_id))
    if not trek:
        flash("Trek not found", "warning")
        return redirect(url_for("admin.admin_treks"))
    staff_profiles = db.session.scalars(
        select(Staff_Profile).where(Staff_Profile.approval_status == True)
    ).all()
    assigned_ids = {ts.user_id for ts in db.session.scalars(
        select(Trek_Staff).where(Trek_Staff.trek_id == trek_id)
    ).all()}
    assigned_staff = [sp for sp in staff_profiles if sp.user.id in assigned_ids]
    available_staff = [sp for sp in staff_profiles if sp.user.id not in assigned_ids]
    return render_template("admin/trek_staff.html", trek=trek,
                           assigned_staff=assigned_staff,
                           available_staff=available_staff)

@admin.route("/trek/<int:trek_id>/staff/assign/<int:user_id>", methods=["POST"])
@login_required
@roles_required(["admin"])
def assign_trek_staff(trek_id, user_id):
    trek = db.session.scalar(select(Trek).where(Trek.id == trek_id))
    if not trek:
        flash("Trek not found", "warning")
        return redirect(url_for("admin.admin_treks"))
    user = db.session.scalar(select(User).where(User.id == user_id))
    if not user:
        flash("User not found", "warning")
        return redirect(url_for("admin.trek_staff", trek_id=trek_id))
    staff_profile = db.session.scalar(
        select(Staff_Profile).where(
            Staff_Profile.user_id == user.id,
            Staff_Profile.approval_status == True,
        )
    )
    if user.role != "staff" or staff_profile is None:
        flash(f"{user.name} is not an approved staff member and cannot be assigned", "warning")
        return redirect(url_for("admin.trek_staff", trek_id=trek_id))
    existing = db.session.scalar(
        select(Trek_Staff).where(
            Trek_Staff.trek_id == trek_id,
            Trek_Staff.user_id == user_id
        )
    )
    if existing:
        flash(f"{user.name} is already assigned to this trek", "info")
        return redirect(url_for("admin.trek_staff", trek_id=trek_id))
    existing_booking = db.session.scalar(
        select(Booking).where(
            Booking.trek_id == trek_id,
            Booking.user_id == user_id,
            Booking.status != "cancelled"
        )
    )
    if existing_booking:
        existing_booking.status = "cancelled"
        flash(f"Cancelled {user.name}'s trekker booking on this trek (reassigned as staff)", "info")
    assignment = Trek_Staff(trek_id=trek_id, user_id=user_id)
    db.session.add(assignment)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash(f"{user.name} is already assigned to this trek", "info")
        return redirect(url_for("admin.trek_staff", trek_id=trek_id))
    flash(f"Assigned {user.name} to {trek.title}", "success")
    return redirect(url_for("admin.trek_staff", trek_id=trek_id))

@admin.route("/trek/<int:trek_id>/staff/unassign/<int:user_id>", methods=["POST"])
@login_required
@roles_required(["admin"])
def unassign_trek_staff(trek_id, user_id):
    trek = db.session.scalar(select(Trek).where(Trek.id == trek_id))
    if not trek:
        flash("Trek not found", "warning")
        return redirect(url_for("admin.admin_treks"))
    assignment = db.session.scalar(
        select(Trek_Staff).where(
            Trek_Staff.trek_id == trek_id,
            Trek_Staff.user_id == user_id
        )
    )
    if not assignment:
        flash("Assignment not found", "warning")
        return redirect(url_for("admin.trek_staff", trek_id=trek_id))
    user = db.session.scalar(select(User).where(User.id == user_id))
    db.session.delete(assignment)
    db.session.commit()
    flash(f"Unassigned {user.name} from {trek.title}", "info")
    return redirect(url_for("admin.trek_staff", trek_id=trek_id))

@admin.route("/booking/all")
@login_required
@roles_required(["admin"])
def admin_bookings():
    bookings = db.session.scalars(
        select(Booking).order_by(Booking.created_at.desc())
    ).all()
    return render_template("admin/bookings.html", bookings=bookings)

@admin.route("/booking/<int:booking_id>/approve", methods=["POST"])
@login_required
@roles_required(["admin"])
def approve_booking(booking_id):
    result, _trek_id, closed = approve_booking_atomic(booking_id)
    if result == "not_found":
        flash("Booking not found", "warning")
    elif result == "not_pending":
        flash("Booking is not in pending status", "info")
    elif result == "trek_closed":
        flash("Cannot approve - trek is not accepting bookings", "warning")
    elif result == "full":
        flash("Cannot approve - trek is fully booked", "warning")
    else:
        if closed:
            flash("All slots filled - trek closed", "info")
        flash("Approved booking", "success")
    return redirect(url_for("admin.admin_bookings"))

@admin.route("/booking/<int:booking_id>/complete", methods=["POST"])
@login_required
@roles_required(["admin"])
def complete_booking(booking_id):
    booking = db.session.scalar(select(Booking).where(Booking.id == booking_id))
    if not booking:
        flash("Booking not found", "warning")
        return redirect(url_for("admin.admin_bookings"))
    if booking.status != "approved":
        flash("Only approved bookings can be completed", "info")
        return redirect(url_for("admin.admin_bookings"))
    booking.status = "completed"
    db.session.commit()
    flash(f"Completed booking", "success")
    return redirect(url_for("admin.admin_bookings"))

@admin.route("/booking/<int:booking_id>/cancel", methods=["POST"])
@login_required
@roles_required(["admin"])
def cancel_booking(booking_id):
    booking = db.session.scalar(select(Booking).where(Booking.id == booking_id))
    if not booking:
        flash("Booking not found", "warning")
        return redirect(url_for("admin.admin_bookings"))
    if booking.status not in ("pending", "approved"):
        flash("Booking is not in pending or approved status", "info")
        return redirect(url_for("admin.admin_bookings"))
    booking.status = "cancelled"
    db.session.commit()
    flash(f"Cancelled booking", "info")
    return redirect(url_for("admin.admin_bookings"))