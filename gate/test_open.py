"""OCC open vs QUSFI — not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-open.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import open as open_mod  # noqa: E402


class OpenTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/open.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-open-v1")
        self.assertEqual(data["as_of"], "2026-09-21/2026-11-30")
        self.assertEqual(data["count"], 5)
        self.assertEqual(
            data["sources"]["csv_sha256"],
            "295d6ee004e4e13af3bc9f442cf8ef7de9cd5d20645a63260cb54a468f0d9315",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/open", sm)

    def test_citi_open_jpm_clear_fnb_halt_no_invented_open(self):
        citi = open_mod.lookup("Citibank")
        self.assertEqual(citi["word"], "OPEN")
        self.assertTrue(citi["halt"])
        self.assertEqual(citi["institution"]["occ_type"], "REST")
        jpm = open_mod.lookup("JPMorgan")
        self.assertEqual(jpm["word"], "CLEAR")
        self.assertFalse(jpm["halt"])
        self.assertIn("JPMorgan", jpm["institution"]["name"] or "")
        self.assertEqual(open_mod.lookup("First National Bank")["word"], "HALT")
        self.assertEqual(open_mod.lookup("0002")["word"], "NOT ON BOOK")
        agri = open_mod.lookup("Agribank")
        self.assertEqual(agri["word"], "CLEAR")
        omaha = open_mod.lookup("First National Bank of Omaha")
        self.assertEqual(omaha["word"], "OPEN")
        self.assertEqual(open_mod.lookup("City National Bank")["word"], "OPEN")
        self.assertEqual(open_mod.lookup("PNC Bank")["word"], "OPEN")
        self.assertEqual(open_mod.lookup("Santander Bank")["word"], "OPEN")
        ids = {n["qusfi_id"] for n in open_mod.load().get("nodes") or []}
        self.assertEqual(len(ids), 5)

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/open").get_data(as_text=True)
        self.assertIn("Paste the issuer. Read whether an OCC action is still open.", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/open?q=Citibank").get_data(as_text=True)
        self.assertIn("OPEN", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/open/check", json={"q": "Citibank"}).get_json()
        self.assertEqual(body["word"], "OPEN")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
