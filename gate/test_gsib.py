"""FSB G-SIB list — extra CET1 bucket, not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-gsib.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import gsib  # noqa: E402


class GsibTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes_and_forbids_score(self):
        r = self.client.get("/.well-known/gsib.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-gsib-v1")
        self.assertEqual(data["as_of"], "2026-11-25")
        self.assertEqual(data["hla_from"], "2028-01-01")
        self.assertEqual(data["count"], 29)
        self.assertEqual(
            data["sources"]["pdf_sha256"],
            "eed171a058ead5f4afc1c3e26c723e140785e6a1c94e3c586a9ffc4183f0c1a4",
        )
        blob = str(data).lower()
        self.assertIn("not a credit score", blob)
        self.assertTrue(data["urls"]["page"].endswith("/gsib"))
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/gsib", sm)

    def test_jpm_bucket_four_bnp_moved_up(self):
        jpm = gsib.lookup("JP Morgan Chase")
        self.assertEqual(jpm["word"], "ON LIST")
        self.assertEqual(jpm["bucket"], 4)
        self.assertEqual(jpm["hla_pct"], "2.5")
        bnp = gsib.lookup("BNP")
        self.assertEqual(bnp["word"], "ON LIST")
        self.assertEqual(bnp["bucket"], 3)
        mufg = gsib.lookup("MUFG")
        self.assertEqual(mufg["bucket"], 1)

    def test_natwest_and_first_republic_halt(self):
        nw = gsib.lookup("NatWest")
        self.assertEqual(nw["word"], "HALT")
        fr = gsib.lookup("First Republic")
        self.assertEqual(fr["word"], "HALT")

    def test_morgan_ambiguous_halts_without_a_score(self):
        r = self.client.get("/v1/gsib?q=Morgan")
        self.assertEqual(r.status_code, 400)
        data = r.get_json()
        self.assertEqual(data["error"], "ambiguous")
        self.assertTrue(data["not_a_score"])
        html = self.client.get("/gsib?q=Morgan").get_data(as_text=True)
        self.assertIn("HALT", html)
        self.assertIn("not a pick-list", html.lower())

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/gsib").get_data(as_text=True)
        self.assertIn("Paste the bank", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("vault", text.lower())
        self.assertNotIn("their_production", text)
        self.assertNotIn("Book Bind Room", text)

    def test_iid_page_links_gsib(self):
        html = self.client.get("/iid").get_data(as_text=True)
        self.assertIn('href="/gsib"', html)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/gsib?q=HSBC").get_data(as_text=True)
        self.assertIn("ON LIST", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/gsib/check", json={"q": "HSBC"}).get_json()
        self.assertEqual(body["word"], "ON LIST")
        self.assertEqual(body["bucket"], 3)
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
