"""GLEIF LEI clock vs QUSFI — not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-lei.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import lei  # noqa: E402


class LeiTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/lei.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-lei-v1")
        self.assertEqual(data["as_of"], "2026-12-25/2026-11-30")
        self.assertEqual(data["count"], 60)
        self.assertEqual(
            data["sources"]["lei_sha256"],
            "925c0c3cb7f96cff1d098c4cfd83d1f217fd9738329c09c96794ff65732e3bb0",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/lei", sm)

    def test_jpm_issued_peapack_lapsed_fnb_halt(self):
        jpm = lei.lookup("JPMorgan")
        self.assertEqual(jpm["word"], "ISSUED")
        self.assertFalse(jpm["halt"])
        self.assertEqual(jpm["institution"]["registration_status"], "ISSUED")
        pea = lei.lookup("Peapack Private Bank")
        self.assertEqual(pea["word"], "LAPSED")
        self.assertTrue(pea["halt"])
        self.assertEqual(pea["institution"]["lei"], "549300FZJCP0WM3QJH15")
        agri = lei.lookup("Agribank")
        self.assertEqual(agri["word"], "ISSUED")
        self.assertEqual(lei.lookup("First National Bank")["word"], "HALT")
        self.assertEqual(lei.lookup("0002")["word"], "NOT ON BOOK")
        lapsed = [n for n in lei.load().get("nodes") or [] if n.get("registration_status") == "LAPSED"]
        self.assertEqual(len(lapsed), 1)
        self.assertEqual(lapsed[0]["lei"], "549300FZJCP0WM3QJH15")

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/lei").get_data(as_text=True)
        self.assertIn("Paste the issuer. Read whether the LEI is still ISSUED.", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/lei?q=Peapack+Private+Bank").get_data(as_text=True)
        self.assertIn("LAPSED", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/lei/check", json={"q": "JPMorgan"}).get_json()
        self.assertEqual(body["word"], "ISSUED")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
