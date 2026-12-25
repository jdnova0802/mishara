"""CHIPS participants — high-value USD, not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-chips.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import chips  # noqa: E402


class ChipsTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/chips.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-chips-v1")
        self.assertEqual(data["as_of"], "2026-09-28")
        self.assertEqual(data["count"], 43)
        self.assertEqual(
            data["sources"]["names_sha256"],
            "9f44893b3a82983c55a55d3ceb7479d1fea7e8fb487aa09e27e2ec423712710d",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/chips", sm)

    def test_jpm_number_mashreq_on_jefferies_halt(self):
        jpm = chips.lookup("0002")
        self.assertEqual(jpm["word"], "ON LIST")
        self.assertEqual(jpm["institution"]["name"], "JPMorgan Chase Bank, N.A.")
        self.assertEqual(chips.lookup("Mashreq")["word"], "ON LIST")
        self.assertEqual(chips.lookup("Jefferies")["word"], "HALT")

    def test_deutsche_ambiguous_halts(self):
        r = self.client.get("/v1/chips?q=Deutsche")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.get_json()["error"], "ambiguous")

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/chips").get_data(as_text=True)
        self.assertIn("Paste the CHIPS number or bank", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/chips?q=0002").get_data(as_text=True)
        self.assertIn("ON LIST", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/chips/check", json={"q": "0002"}).get_json()
        self.assertEqual(body["word"], "ON LIST")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
