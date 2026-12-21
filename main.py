"""Local development entry point and Flask CLI host.

Development run:   uv run python main.py
Production run:    uv run python wsgi.py        (waitress, see README.md)
Database/seed:     uv run flask --app main init-db
"""
import os

from app import create_app
from app.seed import init_db

app = create_app()


if __name__ == "__main__":
    # Local development only: create missing tables and seed the first admin from .env.
    with app.app_context():
        init_db()
    app.run(
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=int(os.getenv("FLASK_PORT", "5000")),
        debug=app.config["DEBUG"],  # False unless FLASK_DEBUG=1 is set in the environment
    )
