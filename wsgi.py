"""Production WSGI entry point.

Windows-friendly server (waitress):
    uv run python wsgi.py
or:
    uv run waitress-serve --listen=127.0.0.1:8000 wsgi:app

Host/port are read from APP_HOST / APP_PORT (default 127.0.0.1:8000).
Create the tables and seed the first admin once before starting:
    uv run flask --app main init-db
"""
import os

from main import app

if __name__ == "__main__":
    from waitress import serve

    host = os.getenv("APP_HOST", "127.0.0.1")
    port = int(os.getenv("APP_PORT", "8000"))
    serve(app, host=host, port=port)
