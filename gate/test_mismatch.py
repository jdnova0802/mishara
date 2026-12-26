"""FDIC high holder vs GLEIF ultimate — not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-mismatch.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import mismatch  # noqa: E402


class MismatchTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/mismatch.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-mismatch-v1")
        self.assertEqual(data["as_of"], "2026-12-18/2026-12-25")
        self.assertEqual(
            data["sources"]["rssd_sha256"],
            "1614cd48cbc786a5588ab73a3db96f519448f29c939943033ba2dc2d1646cfae",
        )
        self.assertEqual(
            data["sources"]["parent_lei_sha256"],
            "1755e23bb514b848d9f4a90daaf1718ca6e9cb4727e45d4ad127dfd685a2bcec",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/mismatch", sm)

    def test_jpm_match_agribank_off_first_national_halt(self):
        jpm = mismatch.lookup("JPMorgan")
        self.assertEqual(jpm["word"], "MATCH")
        self.assertFalse(jpm["halt"])
        self.assertIn("CHASE", (jpm["institution"]["folded_fdic"]))
        agri = mismatch.lookup("Agribank")
        self.assertEqual(agri["word"], "NOT ON BOOK")
        first = mismatch.lookup("First National Bank")
        self.assertEqual(first["word"], "HALT")
        self.assertEqual(first["error"], "ambiguous")
        bny = mismatch.lookup("The Bank of New York Mellon")
        self.assertEqual(bny["word"], "MATCH")
        ameris = mismatch.lookup("Ameris Bank")
        self.assertEqual(ameris["word"], "MATCH")

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/mismatch").get_data(as_text=True)
        self.assertIn("Paste the charter. Read whether the two parents agree.", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/mismatch?q=JPMorgan").get_data(as_text=True)
        self.assertIn("MATCH", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/mismatch/check", json={"q": "JPMorgan"}).get_json()
        self.assertEqual(body["word"], "MATCH")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
