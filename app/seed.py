"""Database bootstrap: create missing tables and seed the first admin from the environment.

There is no committed/default admin password. Seeding only succeeds when the
ADMIN_USERNAME / ADMIN_PASSWORD / ADMIN_NAME environment variables are present and
strong enough; otherwise it is skipped with a clear message.
"""
import os

from flask import current_app
from sqlalchemy import select

from app import db
from app.models import User

PLACEHOLDER_VALUES = {"replace-me", "changeme", "change-me", "changeme123"}
MIN_ADMIN_PASSWORD_LENGTH = 12


def _read_admin_settings():
    return {
        "username": (os.getenv("ADMIN_USERNAME") or "").strip(),
        "password": os.getenv("ADMIN_PASSWORD") or "",
        "name": (os.getenv("ADMIN_NAME") or "").strip(),
    }


def validate_admin_settings(username, password, name):
    """Return a list of human-readable problems with the ADMIN_* environment values."""
    problems = []
    if not username:
        problems.append("ADMIN_USERNAME is not set")
    elif username.lower() in PLACEHOLDER_VALUES:
        problems.append("ADMIN_USERNAME is still a placeholder/default value")
    if not name:
        problems.append("ADMIN_NAME is not set")
    elif name.lower() in PLACEHOLDER_VALUES:
        problems.append("ADMIN_NAME is still a placeholder/default value")
    if not password:
        problems.append("ADMIN_PASSWORD is not set")
    elif len(password) < MIN_ADMIN_PASSWORD_LENGTH:
        problems.append(f"ADMIN_PASSWORD must be at least {MIN_ADMIN_PASSWORD_LENGTH} characters long")
    elif password.lower() in PLACEHOLDER_VALUES:
        problems.append("ADMIN_PASSWORD is still a placeholder/default value")
    return problems


def seed_admin():
    """Create the first admin from ADMIN_* env vars; skip with a clear message if weak.

    Returns True when an admin already exists or was created, False when refused.
    """
    existing_admin = db.session.scalar(select(User).where(User.role == "admin"))
    if existing_admin:
        return True

    settings = _read_admin_settings()
    problems = validate_admin_settings(**settings)
    if problems:
        message = (
            "Admin user was NOT created: "
            + "; ".join(problems)
            + ". Set strong ADMIN_USERNAME / ADMIN_PASSWORD / ADMIN_NAME values in .env, "
            "then run: flask --app main init-db"
        )
        current_app.logger.warning(message)
        print(message)
        return False

    clash = db.session.scalar(select(User).where(User.username == settings["username"]))
    if clash:
        message = (
            f"Admin user was NOT created: username {settings['username']!r} already exists "
            "without the admin role. Choose a different ADMIN_USERNAME in .env."
        )
        current_app.logger.warning(message)
        print(message)
        return False

    admin = User(
        username=settings["username"],
        role="admin",
        name=settings["name"],
        status="active",
    )
    admin.set_password(settings["password"])
    db.session.add(admin)
    db.session.commit()
    message = f"Created first admin user {settings['username']!r} from environment."
    current_app.logger.info(message)
    print(message)
    return True


def init_db():
    """Create any missing tables and seed the admin. Safe to run repeatedly."""
    db.create_all()
    return seed_admin()
