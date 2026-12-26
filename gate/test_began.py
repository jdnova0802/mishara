"""Google Cloud header vs addendum start — not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-began.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import began  # noqa: E402


class BeganTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/began.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-began-v1")
        self.assertEqual(data["as_of"], "2026-12-25")
        self.assertEqual(data["count"], 1)
        self.assertEqual(
            data["sources"]["join_sha256"],
            "017b3156ed29a9bcf6411e43f87d5f4532951c36a8c7fa2f364effdbdca559e7",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/began", sm)

    def test_incident_mismatch_google_halt(self):
        row = began.lookup("J5ia5t9p3g9Q5Wi7r8Ev")
        self.assertEqual(row["word"], "MISMATCH")
        self.assertTrue(row["halt"])
        self.assertEqual(row["institution"]["header_start"], "2026-09-01 07:42")
        self.assertEqual(row["institution"]["addendum_start"], "2026-09-01 07:41")
        url = began.lookup("https://status.cloud.google.com/incidents/J5ia5t9p3g9Q5Wi7r8Ev")
        self.assertEqual(url["word"], "MISMATCH")
        self.assertEqual(began.lookup("Google")["word"], "HALT")
        self.assertEqual(began.lookup("Agribank")["word"], "NOT ON BOOK")
        self.assertFalse(began.clocks_same("2026-09-01 07:42", "2026-09-01 07:41"))
        self.assertTrue(began.clocks_same("2026-09-01 07:41", "2026-09-01 07:41"))

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/began").get_data(as_text=True)
        self.assertIn(
            "Paste the incident. Read whether the header agrees with the addendum on when it began.",
            text,
        )
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/began?q=J5ia5t9p3g9Q5Wi7r8Ev").get_data(as_text=True)
        self.assertIn("MISMATCH", html)
        self.assertIn("07:42", html)
        self.assertIn("07:41", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/began/check", json={"q": "J5ia5t9p3g9Q5Wi7r8Ev"}).get_json()
        self.assertEqual(body["word"], "MISMATCH")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
