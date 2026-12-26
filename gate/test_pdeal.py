"""NY Fed primary dealers — OMO book, not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-pdeal.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import pdeal  # noqa: E402


class PdealTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes_and_forbids_score(self):
        r = self.client.get("/.well-known/pdeal.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-pdeal-v1")
        self.assertEqual(data["as_of"], "2026-10-16")
        self.assertEqual(data["count"], 25)
        self.assertEqual(
            data["sources"]["names_sha256"],
            "b464c75d4679ac3e5ea114161be2a498320ea6058a1e8e4f4308f69e5a4f361a",
        )
        self.assertTrue(data["urls"]["page"].endswith("/pdeal"))
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/pdeal", sm)

    def test_jefferies_on_list_natwest_halt(self):
        jeff = pdeal.lookup("Jefferies")
        self.assertEqual(jeff["word"], "ON LIST")
        self.assertEqual(jeff["id"], "Jefferies LLC")
        self.assertEqual(pdeal.lookup("NatWest")["word"], "HALT")
        self.assertEqual(pdeal.lookup("Cantor")["word"], "ON LIST")

    def test_morgan_ambiguous_halts_without_a_score(self):
        r = self.client.get("/v1/pdeal?q=Morgan")
        self.assertEqual(r.status_code, 400)
        data = r.get_json()
        self.assertEqual(data["error"], "ambiguous")
        self.assertTrue(data["not_a_score"])
        html = self.client.get("/pdeal?q=Morgan").get_data(as_text=True)
        self.assertIn("HALT", html)
        self.assertIn("not a pick-list", html.lower())

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/pdeal").get_data(as_text=True)
        self.assertIn("Paste the dealer", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("vault", text.lower())
        self.assertNotIn("their_production", text)
        self.assertNotIn("Book Bind Room", text)

    def test_gsib_page_links_pdeal(self):
        html = self.client.get("/gsib").get_data(as_text=True)
        self.assertIn('href="/pdeal"', html)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/pdeal?q=Jefferies").get_data(as_text=True)
        self.assertIn("ON LIST", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/pdeal/check", json={"q": "Jefferies"}).get_json()
        self.assertEqual(body["word"], "ON LIST")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
