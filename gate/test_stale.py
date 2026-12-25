"""QUSFI vs keep pulse — not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-stale.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import stale  # noqa: E402


class StaleTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/stale.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-stale-v1")
        self.assertEqual(data["as_of"], "2026-11-30")
        self.assertEqual(
            data["sources"]["pdf_sha256"],
            "5d796da1b18c8a9fb8be679467fae9d171f53c96d948c98b1e81a3c7762f706f",
        )
        self.assertFalse(data["pulse"]["probed"])
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/stale", sm)

    def test_jpm_unprobed_stale_when_pulse_moves_0002_off(self):
        jpm = stale.lookup("JPMorgan")
        self.assertEqual(jpm["word"], "UNPROBED")
        self.assertFalse(jpm["halt"])
        moved = stale.lookup(
            "JPMorgan",
            beat={
                "probed": True,
                "pdf_match": False,
                "current_as_of": "2026-11-30",
                "word": "PDF moved",
            },
        )
        self.assertEqual(moved["word"], "STALE")
        self.assertTrue(moved["halt"])
        current = stale.lookup(
            "JPMorgan",
            beat={
                "probed": True,
                "pdf_match": True,
                "current_as_of": "2026-11-30",
                "word": "PDF hash matches",
            },
        )
        self.assertEqual(current["word"], "CURRENT")
        self.assertEqual(stale.lookup("0002")["word"], "NOT ON BOOK")
        self.assertEqual(stale.lookup("First National Bank")["word"], "HALT")
        agri = stale.lookup("Agribank")
        self.assertEqual(agri["word"], "UNPROBED")

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/stale").get_data(as_text=True)
        self.assertIn("Paste the issuer. Read whether the book is still the live PDF.", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/stale?q=JPMorgan").get_data(as_text=True)
        self.assertIn("UNPROBED", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/stale/check", json={"q": "JPMorgan"}).get_json()
        self.assertEqual(body["word"], "UNPROBED")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
