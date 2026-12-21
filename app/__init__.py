import logging

from flask import Flask, jsonify, redirect, render_template, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user
from flask_bcrypt import Bcrypt
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy import text
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
bcrypt = Bcrypt()
csrf = CSRFProtect()


@login_manager.user_loader
def load_user(id):
    from app.models import User
    try:
        return db.session.get(User, int(id))
    except (TypeError, ValueError):
        return None


def create_app(config_overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    # Fail fast at boot instead of a cryptic runtime error on the first request.
    secret_key = str(app.config.get("SECRET_KEY") or "").strip()
    if not secret_key or secret_key == "replace-me":
        raise RuntimeError(
            "SECRET_KEY is missing or still set to the placeholder. Copy .env.example "
            "to .env and set a strong SECRET_KEY "
            '(python -c "import secrets; print(secrets.token_hex(32))").'
        )
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("SQLALCHEMY_DATABASE_URI is not set. Add it to .env.")

    # Logging: level from LOG_LEVEL, default INFO.
    level = getattr(logging, str(app.config.get("LOG_LEVEL", "INFO")).upper(), logging.INFO)
    logging.basicConfig(level=level)
    app.logger.setLevel(level)

    # Trust X-Forwarded-* headers only when explicitly behind a reverse proxy.
    if app.config.get("TRUST_PROXY"):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "warning"
    bcrypt.init_app(app)
    csrf.init_app(app)

    from .admin import admin
    from .auth import auth
    from .trekker import trekker
    from .staff import staff
    app.register_blueprint(admin, url_prefix="/admin")
    app.register_blueprint(auth, url_prefix="/auth")
    app.register_blueprint(trekker, url_prefix="/trekker")
    app.register_blueprint(staff, url_prefix="/staff")

    from .seed import init_db

    @app.cli.command("init-db")
    def init_db_command():
        """Create missing tables and seed the first admin from ADMIN_* env vars."""
        init_db()
        print("init-db finished.")

    @app.route("/")
    def index():
        if current_user.is_authenticated:
            role = current_user.role
            if role == "admin":
                return redirect(url_for("admin.admin_dashboard"))
            elif role == "staff":
                return redirect(url_for("staff.staff_dashboard"))
            else:
                return redirect(url_for("trekker.trekker_dashboard"))
        return redirect(url_for("auth.login"))

    @app.route("/healthz")
    def healthz():
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify(status="ok"), 200
        except Exception:
            db.session.rollback()
            app.logger.exception("Health check failed: database is not reachable")
            return jsonify(status="error"), 503

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        return response

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        return render_template(
            "errors/400.html",
            reason="The CSRF token is missing or invalid. Please reload the page and try again.",
        ), 400

    @app.errorhandler(400)
    def bad_request(error):
        return render_template(
            "errors/400.html", reason=getattr(error, "description", None)
        ), 400

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        app.logger.exception("Unhandled server error")
        return render_template("errors/500.html"), 500

    return app
