from flask import Flask, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user
from flask_bcrypt import Bcrypt
from os import path
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
bcrypt = Bcrypt()

@login_manager.user_loader
def load_user(id):
    from app.models import User
    return User.query.get(int(id))

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    from .admin import admin
    from .auth import auth
    from .trekker import trekker
    from .staff import staff
    app.register_blueprint(admin, url_prefix="/admin")
    app.register_blueprint(auth, url_prefix="/auth")
    app.register_blueprint(trekker, url_prefix="/trekker")
    app.register_blueprint(staff, url_prefix="/staff")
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
    return app