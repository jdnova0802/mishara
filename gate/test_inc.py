"""Stripe, Inc. vs Stripe, LLC — not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-inc.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import inc  # noqa: E402


class IncTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/inc.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-inc-v1")
        self.assertEqual(data["as_of"], "2026-12-25")
        self.assertEqual(data["count"], 2)
        self.assertEqual(
            data["sources"]["join_sha256"],
            "3d7baa338689ed97e10b007d4b6198ed276275ba6ff474bd9c52e68dc7c4e89a",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/inc", sm)

    def test_connections_mismatch_link_match_stripe_halt(self):
        fc = inc.lookup("Financial Connections")
        self.assertEqual(fc["word"], "MISMATCH")
        self.assertTrue(fc["halt"])
        self.assertEqual(fc["institution"]["page_entity"], "Stripe, Inc.")
        self.assertEqual(fc["institution"]["book_entity"], "Stripe, LLC")
        self.assertEqual(inc.lookup("Stripe, Inc.")["word"], "MISMATCH")
        link = inc.lookup("Link")
        self.assertEqual(link["word"], "MATCH")
        self.assertFalse(link["halt"])
        self.assertEqual(link["institution"]["page_entity"], "Stripe, LLC")
        self.assertEqual(inc.lookup("Stripe")["word"], "HALT")
        self.assertEqual(inc.lookup("Agribank")["word"], "NOT ON BOOK")
        self.assertTrue(inc.entities_same("Stripe, LLC.", "Stripe, LLC"))
        self.assertFalse(inc.entities_same("Stripe, Inc.", "Stripe, LLC"))

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/inc").get_data(as_text=True)
        self.assertIn("Paste the product. Read whether the consumer page still names Stripe, Inc.", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/inc?q=Financial+Connections").get_data(as_text=True)
        self.assertIn("MISMATCH", html)
        self.assertIn("Stripe, Inc.", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/inc/check", json={"q": "Link"}).get_json()
        self.assertEqual(body["word"], "MATCH")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
