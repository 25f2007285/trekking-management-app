import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

# Load the real .env file (never .env.example). Resolve it relative to this file so
# the app works no matter which directory it is started from.
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _env_bool(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    # No committed defaults for the secret key or the database URL: they come from
    # the environment (loaded from .env) and are validated in create_app().
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.getenv("SQLALCHEMY_DATABASE_URI", "sqlite:///database.db")

    # The Werkzeug debugger is OFF by default; set FLASK_DEBUG=1 locally if needed.
    DEBUG = _env_bool("FLASK_DEBUG", False)

    # Session / remember-me cookie flags. Secure is opt-in via env because local
    # development runs over plain http://127.0.0.1.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _env_bool("SESSION_COOKIE_SECURE", False)
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = _env_bool("REMEMBER_COOKIE_SECURE", False)
    PERMANENT_SESSION_LIFETIME = timedelta(hours=int(os.getenv("SESSION_LIFETIME_HOURS", "8")))

    TRUST_PROXY = _env_bool("TRUST_PROXY", False)
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
