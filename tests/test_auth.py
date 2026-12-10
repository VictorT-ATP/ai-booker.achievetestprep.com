"""Regression tests for the Google sign-in authentication flow.

Run with:  .venv/bin/python -m unittest discover -s tests -v
"""

import unittest
from unittest.mock import patch

from flask import redirect
from flask_login import current_user
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import application
import portal.auth
import portal.urls
import security


class AuthFlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Point the whole auth stack at an in-memory SQLite database so the
        # tests never touch the real MySQL server.
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        security.engine = engine
        security.SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
        application.engine = engine
        portal.auth.ALLOWED_EMAIL_DOMAINS = ["achievetestprep.com"]

        application.app.config["TESTING"] = True
        application.create_app()
        application.app.secret_key = "test-secret"

    @staticmethod
    def _client():
        return application.app.test_client()

    @staticmethod
    def _callback(client, *, email, verified=True, sub="google-sub"):
        token = {
            "userinfo": {
                "email": email,
                "email_verified": verified,
                "sub": sub,
                "name": "Test User",
            }
        }
        with patch.object(
            portal.auth.oauth.google,
            "authorize_access_token",
            return_value=token,
        ):
            return client.get("/auth/google/callback")

    def test_user_model_is_authenticated(self):
        user = security.get_or_create_user(
            email="model@achievetestprep.com", full_name="Model User")
        self.assertTrue(user.is_authenticated)
        self.assertTrue(user.is_active)
        self.assertEqual(user.get_id(), str(user.id))

    def test_anonymous_user_is_not_authenticated(self):
        with application.app.test_request_context("/"):
            self.assertFalse(current_user.is_authenticated)

    def test_user_loader_restores_authenticated_user(self):
        user = security.get_or_create_user(
            email="loader@achievetestprep.com")
        client = self._client()
        with client.session_transaction() as session:
            session["_user_id"] = str(user.id)

        self.assertEqual(client.get("/").status_code, 200)

    def test_protected_route_redirects_anonymous_user(self):
        response = self._client().get("/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_login_page_renders_google_button(self):
        response = self._client().get("/login")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"/auth/google", response.data)

    def test_logout_clears_session(self):
        user = security.get_or_create_user(
            email="logout@achievetestprep.com")
        client = self._client()
        with client.session_transaction() as session:
            session["_user_id"] = str(user.id)

        self.assertEqual(client.get("/logout").status_code, 302)
        with client.session_transaction() as session:
            self.assertNotIn("_user_id", session)

    def test_google_login_redirects_to_provider(self):
        client = self._client()
        with patch.object(
            portal.auth.oauth.google,
            "authorize_redirect",
            side_effect=lambda uri: redirect(uri),
        ):
            response = client.get("/auth/google")

        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth/google/callback", response.headers["Location"])

    def test_allowed_domain_signs_user_in_and_creates_account(self):
        client = self._client()
        response = self._callback(
            client, email="alice@achievetestprep.com")

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/"))
        with client.session_transaction() as session:
            self.assertIn("_user_id", session)

        self.assertIsNotNone(
            security.get_user_by_email("alice@achievetestprep.com"))
        self.assertEqual(client.get("/").status_code, 200)

    def test_disallowed_domain_is_rejected(self):
        client = self._client()
        response = self._callback(client, email="mallory@evil.com")

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])
        with client.session_transaction() as session:
            self.assertNotIn("_user_id", session)
        self.assertIsNone(security.get_user_by_email("mallory@evil.com"))

    def test_unverified_email_is_rejected(self):
        client = self._client()
        response = self._callback(
            client, email="alice@achievetestprep.com", verified=False)

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])
        with client.session_transaction() as session:
            self.assertNotIn("_user_id", session)

    def test_is_allowed_email(self):
        self.assertTrue(
            portal.auth.is_allowed_email("Person@AchieveTestPrep.com"))
        self.assertFalse(portal.auth.is_allowed_email("person@evil.com"))
        self.assertFalse(portal.auth.is_allowed_email("not-an-email"))


if __name__ == "__main__":
    unittest.main()
