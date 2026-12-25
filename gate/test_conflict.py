"""CHIPS vs FDIC failed — not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-conflict.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import chips  # noqa: E402
import conflict  # noqa: E402
import fail  # noqa: E402


class ConflictTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/conflict.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-conflict-v1")
        self.assertEqual(data["as_of"], "2026-09-28/2026-11-27")
        self.assertEqual(
            data["sources"]["chips_names_sha256"],
            "9f44893b3a82983c55a55d3ceb7479d1fea7e8fb487aa09e27e2ec423712710d",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/conflict", sm)

    def test_jpm_clear_svb_clear_deutsche_halt_no_invented_conflict(self):
        self.assertEqual(conflict.lookup("JPMorgan")["word"], "CLEAR")
        self.assertFalse(conflict.lookup("JPMorgan")["halt"])
        svb = conflict.lookup("Silicon Valley Bank")
        self.assertEqual(svb["word"], "CLEAR")
        self.assertEqual(svb["institution"]["fail_name"], "Silicon Valley Bank")
        self.assertIsNone(svb["institution"]["chips_name"])
        self.assertEqual(conflict.lookup("Deutsche")["word"], "HALT")
        self.assertEqual(conflict.lookup("Agribank")["word"], "NOT ON BOOK")
        for row in chips.load().get("banks") or []:
            name = row["name"]
            if fail.resolve(name).get("match") == "unique" and chips.resolve(name).get("match") == "unique":
                self.fail(f"invented CONFLICT on {name}")

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/conflict").get_data(as_text=True)
        self.assertIn("Paste the name. Read whether both books can be true.", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/conflict?q=JPMorgan").get_data(as_text=True)
        self.assertIn("CLEAR", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/conflict/check", json={"q": "JPMorgan"}).get_json()
        self.assertEqual(body["word"], "CLEAR")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
