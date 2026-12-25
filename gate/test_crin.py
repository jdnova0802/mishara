"""CRIN passport lookup — reciprocal 0% vs certified reduced. Not a rating."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-crin.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import crin  # noqa: E402


class CrinTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes_and_forbids_rating(self):
        r = self.client.get("/.well-known/crin.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-crin-v1")
        self.assertEqual(data["as_of"], "2026-12-10")
        self.assertEqual(data["certified_as_of"], "2026-12-10")
        self.assertEqual(data["reciprocal_count"], 118)
        self.assertEqual(data["certified_count"], 41)
        self.assertEqual(
            data["sources"]["reciprocal_pdf_sha256"],
            "2e34d4dabaeb40120674ad050978b28ce5e61f173247e770832c810916235b83",
        )
        self.assertEqual(
            data["sources"]["certified_pdf_sha256"],
            "ff2673a8563816876db07c9ce782e231030e7fabc01fdc20792fc1ccf05ff26f",
        )
        blob = str(data).lower()
        self.assertNotIn("credit score", blob)
        self.assertIn("not a rating", blob)
        self.assertTrue(data["urls"]["page"].endswith("/crin"))
        self.assertNotIn("their_production", data)
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/crin", sm)

    def test_axa_ga_on_list_il_halt(self):
        ga = crin.lookup("RJ-1320178", state="GA", as_of="2026-12-25")
        self.assertEqual(ga["word"], "ON LIST")
        self.assertEqual(ga["qualified_via"], "reciprocal")
        self.assertEqual(ga["collateral"], "none")
        self.assertEqual(ga["institution"]["name"], "AXA S.A.")
        il = crin.lookup("RJ-1320178", state="IL", as_of="2026-12-25")
        self.assertEqual(il["word"], "HALT")
        self.assertIn("not passported", il["claim"])
        named = crin.lookup("", state="GA", name="AXA S.A.", as_of="2026-12-25")
        self.assertEqual(named["word"], "ON LIST")
        self.assertEqual(named["id"], "RJ-1320178")

    def test_blank_state_is_halt(self):
        body = crin.lookup("RJ-1320178", as_of="2026-12-25")
        self.assertEqual(body["word"], "HALT")
        self.assertIn("state", body["claim"].lower())

    def test_partner_re_europe_expires_on_both_books(self):
        rec = crin.lookup("RJ-1780078", state="NY", as_of="2026-12-25")
        self.assertEqual(rec["word"], "ON LIST")
        self.assertEqual(rec["qualified_via"], "reciprocal")
        self.assertEqual(rec["collateral"], "none")
        self.assertIn("TN", rec["reciprocal"]["states"])
        after = crin.lookup("RJ-1780078", state="NY", as_of="2027-01-01")
        self.assertEqual(after["word"], "HALT")
        self.assertFalse(after["reciprocal"]["alive"])
        self.assertFalse(after["certified"]["alive"])
        html = self.client.get("/crin?q=RJ-1780078&state=NY").get_data(as_text=True)
        self.assertIn("ON LIST", html)
        self.assertIn("reciprocal", html.lower())

    def test_tokio_marine_passported_in_pa(self):
        pa = crin.lookup("RJ-1580100", state="PA", as_of="2026-12-25")
        self.assertEqual(pa["word"], "ON LIST")
        self.assertEqual(
            pa["reciprocal"]["states"],
            ["AZ", "DE", "FL", "HI", "IN", "PA", "TX"],
        )
        il = crin.lookup("RJ-1580100", state="IL", as_of="2026-12-25")
        self.assertEqual(il["word"], "HALT")
        sompo = crin.lookup("RJ-1580110", state="PA", as_of="2026-12-25")
        self.assertEqual(sompo["word"], "HALT")
        self.assertEqual(sompo["reciprocal"]["states"], [])
        html = self.client.get("/crin?q=RJ-1580100&state=PA").get_data(as_text=True)
        self.assertIn("ON LIST", html)
        self.assertIn("Passport states: AZ, DE, FL, HI, IN, PA, TX", html)

    def test_ambiguous_partner_re_halts_without_a_score(self):
        r = self.client.get("/v1/crin?name=Partner%20Re&state=NY")
        self.assertEqual(r.status_code, 400)
        data = r.get_json()
        self.assertEqual(data["error"], "ambiguous")
        self.assertTrue(data["not_a_score"])
        self.assertIn("uniquely", data["reason"].lower())
        html = self.client.get("/crin?q=Partner%20Re&state=NY").get_data(as_text=True)
        self.assertIn("HALT", html)
        self.assertIn("not a pick-list", html.lower())

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/crin").get_data(as_text=True)
        self.assertIn("Paste the reinsurer on the cession", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("vault", text.lower())
        self.assertNotIn("their_production", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/crin?q=RJ-1320178&state=GA").get_data(as_text=True)
        self.assertIn("ON LIST", html)
        self.assertIn("Book Bind Room · $1,750", html)
        self.assertIn('href="/bind-room"', html)
        self.assertIn("stranger verify", html.lower())
        body = self.client.post(
            "/v1/crin/check",
            json={"id": "RJ-1320178", "state": "GA", "as_of": "2026-12-25"},
        ).get_json()
        self.assertEqual(body["word"], "ON LIST")
        self.assertTrue(body.get("event_id"))
        self.assertIn("/v1/verify?event_id=", body.get("verify_url") or "")
        self.assertTrue(body.get("receipt_hash"))

    def test_qusfi_page_links_crin(self):
        html = self.client.get("/qusfi").get_data(as_text=True)
        self.assertIn('href="/crin"', html)


if __name__ == "__main__":
    unittest.main()
