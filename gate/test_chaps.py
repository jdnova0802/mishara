"""CHAPS participants — high-value sterling, not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-chaps.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import chaps  # noqa: E402


class ChapsTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/chaps.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-chaps-v1")
        self.assertEqual(data["as_of"], "2026-08-17")
        self.assertEqual(data["count"], 40)
        self.assertEqual(
            data["sources"]["names_sha256"],
            "69f6f5557996b64a13f7616f2e17850303f7867b65867fc721793422f15eaf08",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/chaps", sm)

    def test_modulr_natwest_on_jefferies_halt(self):
        self.assertEqual(chaps.lookup("Modulr")["word"], "ON LIST")
        self.assertEqual(chaps.lookup("NatWest")["word"], "ON LIST")
        self.assertEqual(chaps.lookup("Jefferies")["word"], "HALT")

    def test_barclays_ambiguous_halts(self):
        r = self.client.get("/v1/chaps?q=Barclays")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.get_json()["error"], "ambiguous")

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/chaps").get_data(as_text=True)
        self.assertIn("Paste the CHAPS name", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/chaps?q=Modulr").get_data(as_text=True)
        self.assertIn("ON LIST", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/chaps/check", json={"q": "Modulr"}).get_json()
        self.assertEqual(body["word"], "ON LIST")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
