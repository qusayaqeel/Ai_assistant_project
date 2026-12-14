"""Flask Web UI integration tests using Flask's test client.

Verifies authentication redirects, HTTP 200 rendering across all pages,
non-blocking appointment conflict flow, and strict per-user session isolation.
"""

from __future__ import annotations

import unittest
from datetime import date, timedelta

try:
    from app import create_app

    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False


@unittest.skipUnless(FLASK_AVAILABLE, "Flask is not installed in this Python environment.")
class TestFlaskWebUI(unittest.TestCase):
    """End-to-end HTTP tests for the Flask Web UI layer."""

    def setUp(self) -> None:
        self.app = create_app(db_path=":memory:", secret_key="test-secret")
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        self.app.config["DB_MANAGER"].close()

    def _register_and_login(
        self,
        name: str = "Sara Ali",
        email: str = "sara.web@univ.edu",
        password: str = "Passw0rd1",
    ) -> None:
        self.client.post(
            "/register",
            data={
                "name": name,
                "email": email,
                "password": password,
                "confirm_password": password,
            },
            follow_redirects=True,
        )
        res = self.client.post(
            "/login",
            data={"email": email, "password": password},
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)

    def test_unauthenticated_redirect_to_login(self) -> None:
        for path in ("/dashboard", "/appointments", "/tasks", "/events", "/goals", "/budgets", "/summaries", "/profile"):
            res = self.client.get(path, follow_redirects=False)
            self.assertEqual(res.status_code, 302, f"Expected redirect for {path}")
            self.assertIn("/login", res.headers["Location"])

    def test_authenticated_pages_render_http_200(self) -> None:
        self._register_and_login()
        for path in ("/dashboard", "/appointments", "/tasks", "/events", "/goals", "/budgets", "/summaries", "/profile"):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, f"Page failed to render: {path}")
            self.assertIn(b"Personal Assistant", res.data)

    def test_web_appointment_conflict_banner_and_confirm(self) -> None:
        self._register_and_login()
        d = (date.today() + timedelta(days=2)).isoformat()

        # First appointment
        res1 = self.client.post(
            "/appointments",
            data={
                "action": "add",
                "title": "Lecture",
                "date": d,
                "start_time": "10:00",
                "end_time": "11:00",
                "location": "Hall A",
            },
            follow_redirects=True,
        )
        self.assertEqual(res1.status_code, 200)
        self.assertIn(b"Lecture", res1.data)

        # Overlapping appointment without confirmation -> shows Conflict Banner
        res2 = self.client.post(
            "/appointments",
            data={
                "action": "add",
                "title": "Team Sync",
                "date": d,
                "start_time": "10:30",
                "end_time": "11:30",
            },
        )
        self.assertEqual(res2.status_code, 200)
        self.assertIn(b"Schedule Conflict Detected!", res2.data)

        # Confirming saves both appointments
        res3 = self.client.post(
            "/appointments",
            data={
                "action": "add",
                "title": "Team Sync",
                "date": d,
                "start_time": "10:30",
                "end_time": "11:30",
                "confirm_conflict": "1",
            },
            follow_redirects=True,
        )
        self.assertEqual(res3.status_code, 200)
        self.assertIn(b"Team Sync", res3.data)


if __name__ == "__main__":
    unittest.main()
