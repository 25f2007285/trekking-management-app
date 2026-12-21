"""Targeted security regression tests (stdlib unittest + Flask test client).

Run from the project root:
    uv run python -m unittest discover -s tests -v
"""
import os
import re
import unittest

# Configure an isolated test environment BEFORE importing the app/config.
os.environ["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
os.environ["SECRET_KEY"] = "unit-test-secret-key-not-for-production-0123456789abcdef"
os.environ["ADMIN_USERNAME"] = "unittest-admin"
os.environ["ADMIN_PASSWORD"] = "unittest-strong-password-123"
os.environ["ADMIN_NAME"] = "Unit Test Admin"
os.environ["FLASK_DEBUG"] = "0"
os.environ["SESSION_COOKIE_SECURE"] = "0"

from sqlalchemy import func, select  # noqa: E402

from app import create_app, db  # noqa: E402
from app.models import Staff_Profile, User  # noqa: E402

CSRF_RE = re.compile(r'name="csrf_token"[^>]*value="([^"]+)"')


class SecurityRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app({"TESTING": True})
        with cls.app.app_context():
            db.create_all()

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.session.remove()
            db.drop_all()

    def setUp(self):
        self.client = self.app.test_client()
        with self.app.app_context():
            db.session.query(Staff_Profile).delete()
            db.session.query(User).delete()
            db.session.commit()

    def _csrf(self, url="/auth/login"):
        html = self.client.get(url).get_data(as_text=True)
        match = CSRF_RE.search(html)
        self.assertIsNotNone(match, "no csrf_token input found on " + url)
        return match.group(1)

    # --- P0-3: decorator-order auth bypass regression -------------------------
    def test_anonymous_get_staff_application_redirects_to_login(self):
        resp = self.client.get("/auth/staff_application")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/auth/login", resp.headers["Location"])

    def test_anonymous_post_staff_application_without_csrf_is_rejected(self):
        resp = self.client.post("/auth/staff_application", data={"bio": "x", "yoe": "1"})
        self.assertEqual(resp.status_code, 400)
        with self.app.app_context():
            self.assertIsNone(db.session.scalar(select(Staff_Profile)))

    def test_anonymous_post_staff_application_with_csrf_redirects_and_creates_nothing(self):
        token = self._csrf("/auth/login")
        resp = self.client.post(
            "/auth/staff_application",
            data={"bio": "x", "yoe": "1", "csrf_token": token},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/auth/login", resp.headers["Location"])
        with self.app.app_context():
            self.assertIsNone(db.session.scalar(select(Staff_Profile)))
            self.assertEqual(db.session.scalar(select(func.count()).select_from(User)), 0)

    # --- P0-4: CSRF -----------------------------------------------------------
    def test_post_without_csrf_token_is_400(self):
        resp = self.client.post("/auth/login", data={"username": "x", "password": "y"})
        self.assertEqual(resp.status_code, 400)

    # --- login guards ---------------------------------------------------------
    def test_anonymous_protected_routes_redirect_to_login(self):
        for url in ("/admin/dashboard", "/trekker/dashboard", "/staff/dashboard"):
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302, url)
            self.assertIn("/auth/login", resp.headers["Location"])

    def test_inactive_user_cannot_login(self):
        with self.app.app_context():
            user = User(username="disabled-user", name="Disabled", role="trekker", status="disabled")
            user.set_password("correct-password-123")
            db.session.add(user)
            db.session.commit()
        token = self._csrf("/auth/login")
        resp = self.client.post(
            "/auth/login",
            data={"username": "disabled-user", "password": "correct-password-123", "csrf_token": token},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/auth/login", resp.headers["Location"])
        # Still anonymous: protected page redirects to login.
        self.assertEqual(self.client.get("/trekker/dashboard").status_code, 302)

    # --- misc -----------------------------------------------------------------
    def test_healthz_returns_200(self):
        resp = self.client.get("/healthz")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()["status"], "ok")

    def test_login_page_loads_with_csrf_token(self):
        resp = self.client.get("/auth/login")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("csrf_token", resp.get_data(as_text=True))

    def test_session_cookie_has_httponly_and_samesite_lax(self):
        token = self._csrf("/auth/login")
        resp = self.client.post(
            "/auth/login",
            data={"username": "nobody", "password": "wrong", "csrf_token": token},
        )
        cookie = resp.headers.get("Set-Cookie", "")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie.replace(" ", ""))

    def test_security_headers_present(self):
        resp = self.client.get("/auth/login")
        self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(resp.headers.get("X-Frame-Options"), "DENY")


if __name__ == "__main__":
    unittest.main()
