"""Bounded GLEIF ultimate parent — not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-parent.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import parent  # noqa: E402


class ParentTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/parent.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-parent-v1")
        self.assertEqual(data["as_of"], "2026-12-25")
        self.assertEqual(data["count"], 48)
        self.assertEqual(
            data["sources"]["parent_lei_sha256"],
            "1755e23bb514b848d9f4a90daaf1718ca6e9cb4727e45d4ad127dfd685a2bcec",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/parent", sm)

    def test_jpm_on_agribank_off_first_national_halt(self):
        jpm = parent.lookup("JPMorgan")
        self.assertEqual(jpm["word"], "ON PARENT")
        self.assertEqual(jpm["institution"]["parent_lei"], "8I5DZWZKVSZI1NUHU748")
        self.assertEqual(parent.lookup("Agribank")["word"], "NOT ON BOOK")
        first = parent.lookup("First National Bank")
        self.assertEqual(first["word"], "ON PARENT")
        self.assertEqual(first["institution"]["parent_lei"], "PCYSKIGYNYFDTBLVZU83")
        halt = parent.lookup("National")
        self.assertEqual(halt["word"], "HALT")
        self.assertEqual(halt["error"], "ambiguous")
        ms = parent.lookup("Morgan Stanley")
        self.assertEqual(ms["word"], "ON PARENT")
        self.assertEqual(ms["institution"]["parent_lei"], "IGJSJL3JD5P30I6NJZ34")

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/parent").get_data(as_text=True)
        self.assertIn("Paste the charter. Read the ultimate parent.", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/parent?q=JPMorgan").get_data(as_text=True)
        self.assertIn("ON PARENT", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/parent/check", json={"q": "JPMorgan"}).get_json()
        self.assertEqual(body["word"], "ON PARENT")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
