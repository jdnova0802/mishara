"""FSB insurer resolution list — not a G-SII score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-ires.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import ires  # noqa: E402


class IresTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes_and_forbids_gsii_score(self):
        r = self.client.get("/.well-known/ires.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-ires-v1")
        self.assertEqual(data["as_of"], "2026-11-23")
        self.assertEqual(data["count"], 24)
        self.assertEqual(
            data["sources"]["names_sha256"],
            "c3f96fb44b098a3035e3c02baee0f955cdb7417ab982a5aa353f7757c39bf2f2",
        )
        blob = str(data).lower()
        self.assertIn("not a finding that the insurer is systemically important", blob)
        self.assertTrue(data["urls"]["page"].endswith("/ires"))
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/ires", sm)

    def test_athora_on_list_athene_lincoln_halt(self):
        athora = ires.lookup("Athora")
        self.assertEqual(athora["word"], "ON LIST")
        self.assertEqual(athora["jurisdiction"], "The Netherlands")
        self.assertEqual(ires.lookup("Athene")["word"], "HALT")
        self.assertEqual(ires.lookup("Lincoln")["word"], "HALT")
        aig = ires.lookup("AIG")
        self.assertEqual(aig["word"], "ON LIST")
        self.assertEqual(aig["jurisdiction"], "US")

    def test_life_ambiguous_halts_without_a_score(self):
        r = self.client.get("/v1/ires?q=Life")
        self.assertEqual(r.status_code, 400)
        data = r.get_json()
        self.assertEqual(data["error"], "ambiguous")
        self.assertTrue(data["not_a_score"])
        html = self.client.get("/ires?q=Life").get_data(as_text=True)
        self.assertIn("HALT", html)
        self.assertIn("not a pick-list", html.lower())

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/ires").get_data(as_text=True)
        self.assertIn("Paste the insurer", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("vault", text.lower())
        self.assertNotIn("their_production", text)
        self.assertNotIn("Book Bind Room", text)

    def test_gsib_page_links_ires(self):
        html = self.client.get("/gsib").get_data(as_text=True)
        self.assertIn('href="/ires"', html)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/ires?q=Swiss+Re").get_data(as_text=True)
        self.assertIn("ON LIST", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/ires/check", json={"q": "Swiss Re"}).get_json()
        self.assertEqual(body["word"], "ON LIST")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
