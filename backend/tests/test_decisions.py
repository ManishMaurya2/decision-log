"""
Tests for Decision Log.

Run with: python -m unittest discover tests/

Uses only Python stdlib unittest + Flask built-in test client.
Each test class creates a fresh in-memory SQLite connection for isolation.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import json
import sqlite3
import unittest
from datetime import datetime, timedelta

from app import create_app
from app.db import init_db_connection


def make_app():
    """Create a test app with a fresh in-memory DB per test."""
    conn = sqlite3.connect(":memory:")
    init_db_connection(conn)
    app = create_app({
        "TESTING": True,
        "DATABASE": ":memory:",
        "DB_CONNECTION": conn,
    })
    return app, conn


def make_token(app, user_id=1, email="test@example.com", role="admin"):
    """Generate a test JWT token."""
    import jwt
    payload = {
        "user_id": user_id,
        "email": email,
        "role": role,
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(days=7),
    }
    return jwt.encode(
        payload,
        app.config.get("JWT_SECRET", "dev-secret-change-in-prod"),
        algorithm="HS256",
    )


SAMPLE = {
    "title": "Use PostgreSQL",
    "context": "We need a relational database.",
    "decision": "Use PostgreSQL 15 on RDS.",
    "consequences": "Managed service cost; team is already familiar.",
}


class TestModelTransitions(unittest.TestCase):
    """Domain logic tested independently of HTTP — no Flask context needed."""

    def setUp(self):
        from app.models import validate_transition
        self.validate = validate_transition

    def test_proposed_to_accepted(self):
        self.assertIsNone(self.validate("proposed", "accepted"))

    def test_proposed_to_rejected(self):
        self.assertIsNone(self.validate("proposed", "rejected"))

    def test_accepted_to_deprecated(self):
        self.assertIsNone(self.validate("accepted", "deprecated"))

    def test_rejected_is_terminal(self):
        with self.assertRaises(ValueError) as ctx:
            self.validate("rejected", "proposed")
        self.assertIn("terminal", str(ctx.exception))

    def test_deprecated_is_terminal(self):
        with self.assertRaises(ValueError):
            self.validate("deprecated", "accepted")

    def test_proposed_cannot_skip_to_deprecated(self):
        with self.assertRaises(ValueError):
            self.validate("proposed", "deprecated")

    def test_invalid_target_status(self):
        with self.assertRaises(ValueError):
            self.validate("proposed", "banana")


class TestCreateDecision(unittest.TestCase):

    def setUp(self):
        self.app, self.conn = make_app()
        self.client = self.app.test_client()
        self.token = make_token(self.app, role="admin")

    def tearDown(self):
        self.conn.close()

    def _post(self, payload):
        return self.client.post(
            "/api/decisions",
            data=json.dumps(payload),
            content_type="application/json",
            headers={"Authorization": f"Bearer {self.token}"},
        )

    def test_happy_path_returns_201(self):
        resp = self._post(SAMPLE)
        self.assertEqual(resp.status_code, 201)
        body = resp.get_json()
        self.assertEqual(body["status"], "proposed")
        self.assertIn("id", body)
        self.assertIn("allowed_transitions", body)
        self.assertEqual(sorted(body["allowed_transitions"]), ["accepted", "rejected"])

    def test_missing_title_returns_422(self):
        payload = {**SAMPLE}
        del payload["title"]
        resp = self._post(payload)
        self.assertEqual(resp.status_code, 422)
        self.assertIn("title", resp.get_json()["details"])

    def test_blank_title_returns_422(self):
        resp = self._post({**SAMPLE, "title": "   "})
        self.assertEqual(resp.status_code, 422)

    def test_title_too_long_returns_422(self):
        resp = self._post({**SAMPLE, "title": "x" * 201})
        self.assertEqual(resp.status_code, 422)

    def test_empty_body_returns_422(self):
        resp = self.client.post(
            "/api/decisions",
            content_type="application/json",
            data="",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(resp.status_code, 422)

    def test_missing_all_fields_returns_422(self):
        resp = self._post({})
        self.assertEqual(resp.status_code, 422)
        details = resp.get_json()["details"]
        for field in ("title", "context", "decision", "consequences"):
            self.assertIn(field, details)


class TestListAndGet(unittest.TestCase):

    def setUp(self):
        self.app, self.conn = make_app()
        self.client = self.app.test_client()
        self.token = make_token(self.app, role="admin")

    def tearDown(self):
        self.conn.close()

    def _create(self):
        return self.client.post(
            "/api/decisions",
            data=json.dumps(SAMPLE),
            content_type="application/json",
            headers={"Authorization": f"Bearer {self.token}"},
        ).get_json()

    def test_empty_list(self):
        resp = self.client.get(
            "/api/decisions",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json(), [])

    def test_returns_created(self):
        self._create()
        resp = self.client.get(
            "/api/decisions",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(len(resp.get_json()), 1)

    def test_filter_by_status_proposed(self):
        self._create()
        resp = self.client.get(
            "/api/decisions?status=proposed",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(len(resp.get_json()), 1)

    def test_filter_by_status_accepted_empty(self):
        self._create()
        resp = self.client.get(
            "/api/decisions?status=accepted",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(resp.get_json(), [])

    def test_invalid_status_filter_returns_400(self):
        resp = self.client.get(
            "/api/decisions?status=banana",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(resp.status_code, 400)

    def test_get_single_404(self):
        resp = self.client.get(
            "/api/decisions/9999",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(resp.status_code, 404)

    def test_get_single_happy(self):
        created = self._create()
        resp = self.client.get(
            f"/api/decisions/{created['id']}",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()["id"], created["id"])


class TestStatusTransition(unittest.TestCase):

    def setUp(self):
        self.app, self.conn = make_app()
        self.client = self.app.test_client()
        self.token = make_token(self.app, role="admin")

    def tearDown(self):
        self.conn.close()

    def _create(self):
        return self.client.post(
            "/api/decisions",
            data=json.dumps(SAMPLE),
            content_type="application/json",
            headers={"Authorization": f"Bearer {self.token}"},
        ).get_json()

    def _patch(self, decision_id, status):
        return self.client.patch(
            f"/api/decisions/{decision_id}/status",
            data=json.dumps({"status": status}),
            content_type="application/json",
            headers={"Authorization": f"Bearer {self.token}"},
        )

    def test_proposed_to_accepted(self):
        d = self._create()
        resp = self._patch(d["id"], "accepted")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()["status"], "accepted")

    def test_accepted_allowed_transitions_is_deprecated_only(self):
        d = self._create()
        self._patch(d["id"], "accepted")
        resp = self.client.get(
            f"/api/decisions/{d['id']}",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(resp.get_json()["allowed_transitions"], ["deprecated"])

    def test_illegal_transition_returns_409(self):
        d = self._create()
        resp = self._patch(d["id"], "deprecated")  # can't skip accepted
        self.assertEqual(resp.status_code, 409)

    def test_invalid_status_value_returns_422(self):
        d = self._create()
        resp = self._patch(d["id"], "limbo")
        self.assertEqual(resp.status_code, 422)

    def test_transition_on_missing_decision_returns_404(self):
        resp = self._patch(9999, "accepted")
        self.assertEqual(resp.status_code, 404)

    def test_full_lifecycle(self):
        """proposed → accepted → deprecated (terminal)"""
        d = self._create()
        self._patch(d["id"], "accepted")
        resp = self._patch(d["id"], "deprecated")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertEqual(body["status"], "deprecated")
        self.assertEqual(body["allowed_transitions"], [])


class TestDelete(unittest.TestCase):

    def setUp(self):
        self.app, self.conn = make_app()
        self.client = self.app.test_client()
        self.token = make_token(self.app, role="admin")

    def tearDown(self):
        self.conn.close()

    def _create(self):
        return self.client.post(
            "/api/decisions",
            data=json.dumps(SAMPLE),
            content_type="application/json",
            headers={"Authorization": f"Bearer {self.token}"},
        ).get_json()

    def test_delete_proposed(self):
        d = self._create()
        resp = self.client.delete(
            f"/api/decisions/{d['id']}",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(resp.status_code, 204)
        get_resp = self.client.get(
            f"/api/decisions/{d['id']}",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(get_resp.status_code, 404)

    def test_cannot_delete_accepted(self):
        d = self._create()
        self.client.patch(
            f"/api/decisions/{d['id']}/status",
            data=json.dumps({"status": "accepted"}),
            content_type="application/json",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        resp = self.client.delete(
            f"/api/decisions/{d['id']}",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(resp.status_code, 409)

    def test_delete_missing_returns_404(self):
        resp = self.client.delete(
            "/api/decisions/9999",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(resp.status_code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
