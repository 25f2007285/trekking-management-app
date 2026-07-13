from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from os import path

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)
    app.debug = True
    current_dir = path.abspath(path.dirname(__file__))
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + \
        path.join(current_dir, "database.sqlite")
    db.init_app(app)
    from .admin import admin
    app.register_blueprint(admin, url_prefix="/admin")
    return app