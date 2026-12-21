"""Atomic booking approval helper (fixes the read-then-write overbooking race)."""
from sqlalchemy import func, select, update

from app import db
from app.models import Booking, Trek


def approve_booking_atomic(booking_id):
    """Approve a pending booking only while its trek is open and has a free slot.

    The capacity check and the status change run as ONE SQL UPDATE statement:

        UPDATE "Booking" SET status = 'approved'
        WHERE id = :id AND status = 'pending'
          AND (SELECT total_slots FROM "Trek" WHERE id = :trek)
            - (SELECT COUNT(*) FROM "Booking" WHERE trek_id = :trek AND status = 'approved') > 0

    SQLite serialises writers and PostgreSQL re-checks the condition under its row
    lock, so two approvals racing for the last slot cannot both succeed: the second
    UPDATE matches zero rows. "Close the trek when full" happens in the same
    transaction.

    Returns (result, trek_id, trek_closed) where result is one of:
      "approved", "not_found", "not_pending", "trek_closed", "full".
    """
    booking = db.session.scalar(select(Booking).where(Booking.id == booking_id))
    if booking is None:
        return "not_found", None, False
    trek_id = booking.trek_id
    if booking.status != "pending":
        return "not_pending", trek_id, False

    trek = db.session.scalar(select(Trek).where(Trek.id == trek_id))
    if trek is None:
        return "not_found", None, False
    if trek.status != "open":
        return "trek_closed", trek_id, False

    slots_left = (
        select(Trek.total_slots).where(Trek.id == trek_id).scalar_subquery()
        - select(func.count(Booking.id))
        .where(Booking.trek_id == trek_id, Booking.status == "approved")
        .scalar_subquery()
    )
    result = db.session.execute(
        update(Booking)
        .where(Booking.id == booking_id, Booking.status == "pending", slots_left > 0)
        .values(status="approved")
    )

    if result.rowcount != 1:
        db.session.rollback()
        fresh = db.session.scalar(select(Booking).where(Booking.id == booking_id))
        if fresh is None:
            return "not_found", None, False
        if fresh.status != "pending":
            return "not_pending", fresh.trek_id, False
        return "full", fresh.trek_id, False

    closed = False
    trek = db.session.scalar(select(Trek).where(Trek.id == trek_id))
    if trek.remaining_slots() <= 0 and trek.status == "open":
        trek.status = "close"
        closed = True
    db.session.commit()
    return "approved", trek_id, closed
