"""Thera-Play payable check — disbursements, not a fraud finding."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-theraplay.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import theraplay  # noqa: E402


class TheraplayTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/theraplay.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-theraplay-v1")
        self.assertEqual(data["as_of"], "2026-12-26")
        self.assertEqual(data["score"], 8)
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["headline_paid"], "7936421.78")
        self.assertTrue(data["not_a_fraud_finding"])
        self.assertEqual(
            data["sources"]["join_sha256"],
            "a1ebb3a3586bcf8dbbf0a7db4a138cb91db7e98d96efcd2495d77bf650e4f105",
        )
        self.assertEqual(
            data["sources"]["parquet_sha256"],
            "f646d426126638dd0177cb14a86bfe7d7e9ed6b081a3e1c270bfe5070fb3fb94",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/theraplay", sm)

    def test_paid_open_unpaid_and_fail_closed(self):
        paid = theraplay.lookup("1851558738")
        self.assertEqual(paid["word"], "OPEN")
        self.assertEqual(paid["score"], 8)
        self.assertEqual(paid["institution"]["npi"], "1851558738")
        self.assertIn("not a fraud finding", paid["claim"].lower())
        self.assertEqual(theraplay.lookup("THERAPLAY PEDIATRICS")["word"], "OPEN")
        self.assertEqual(theraplay.lookup("Erin Byrd Oliver")["word"], "OPEN")
        unpaid = theraplay.lookup("1104165307")
        self.assertEqual(unpaid["word"], "UNPAID")
        self.assertIn("zero rows", unpaid["claim"].lower())
        halt = self.client.get("/v1/theraplay?q=Thera-Play")
        self.assertEqual(halt.status_code, 400)
        self.assertEqual(halt.get_json()["error"], "ambiguous")
        off = theraplay.lookup("Agribank")
        self.assertEqual(off["word"], "NOT ON BOOK")
        self.assertFalse(off["halt"])

    def test_html_is_one_receipt_not_a_fraud_finding(self):
        text = self.client.get("/theraplay").get_data(as_text=True)
        self.assertIn("$7,936,421.78", text)
        self.assertIn("score 8", text)
        self.assertIn("1851558738", text)
        self.assertIn("1104165307", text)
        self.assertIn("Not a fraud finding", text)
        self.assertIn("disbursements", text.lower())
        self.assertIn("900 West Capitol Avenue", text)
        self.assertIn("42 CFR 455.436", text)
        self.assertIn("prints no NPI", text)
        self.assertNotIn("score 9", text)
        off_html = self.client.get("/theraplay?q=Agribank").get_data(as_text=True)
        self.assertIn("NOT ON BOOK", off_html)
        self.assertNotIn("NOT ON BOOK · paid NPI", off_html)
        html = self.client.get("/theraplay?q=1851558738").get_data(as_text=True)
        self.assertIn("OPEN", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/theraplay/check", json={"q": "1851558738"}).get_json()
        self.assertEqual(body["word"], "OPEN")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
