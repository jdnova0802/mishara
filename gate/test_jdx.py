"""JDX reciprocal jurisdiction book — not a rating, not a 4.81% calculator."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-jdx.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import jdx  # noqa: E402


class JdxTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes_and_forbids_rating(self):
        r = self.client.get("/.well-known/jdx.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-jdx-v1")
        self.assertEqual(data["as_of"], "2026-11-04")
        self.assertFalse(data["proposal_in_force"])
        self.assertEqual(
            data["sources"]["rj_pdf_sha256"],
            "2c662544726f8b19ea2aba320775f748a4fba592cca64287f4b0fd8938105a66",
        )
        self.assertEqual(
            data["sources"]["qj_pdf_sha256"],
            "bacac108830b513923b6bd8da9a299ebc92e4145dcc12b2a0f414b7aaab1c191",
        )
        blob = str(data).lower()
        self.assertNotIn("credit score", blob)
        self.assertIn("not a rating", blob)
        self.assertTrue(data["urls"]["page"].endswith("/jdx"))
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/jdx", sm)

    def test_cayman_and_barbados_halt(self):
        ky = jdx.lookup("Cayman Islands")
        self.assertEqual(ky["word"], "HALT")
        self.assertFalse(ky["reciprocal"])
        self.assertFalse(ky["proposal_in_force"])
        self.assertIn("not on the hashed", ky["claim"].lower())
        bb = jdx.lookup("Barbados")
        self.assertEqual(bb["word"], "HALT")
        loc = jdx.lookup("Cayman", collateral="Deutsche Bank letter of credit")
        self.assertEqual(loc["word"], "HALT")
        self.assertIn("letter of credit", loc["claim"].lower())
        self.assertIn("not qualifying offset", loc["claim"].lower())

    def test_bermuda_needs_class(self):
        blank = jdx.lookup("Bermuda")
        self.assertEqual(blank["word"], "HALT")
        self.assertIn("class", blank["claim"].lower())
        on = jdx.lookup("Bermuda Class E")
        self.assertEqual(on["word"], "ON LIST")
        self.assertEqual(on["qualified_via"], "qualified_rj")
        self.assertEqual(on["class"], "E")
        via_param = jdx.lookup("Bermuda", cls="3A")
        self.assertEqual(via_param["word"], "ON LIST")
        bad = jdx.lookup("Bermuda", cls="B")
        self.assertEqual(bad["word"], "HALT")

    def test_france_covered_and_axa_via_crin(self):
        fr = jdx.lookup("France")
        self.assertEqual(fr["word"], "ON LIST")
        self.assertEqual(fr["qualified_via"], "eu_covered_agreement")
        axa = jdx.lookup("AXA S.A.")
        self.assertEqual(axa["word"], "ON LIST")
        self.assertEqual(axa["jurisdiction"], "France")
        jp = jdx.lookup("Japan")
        self.assertEqual(jp["word"], "ON LIST")

    def test_bermuda_company_without_class_halts(self):
        xl = jdx.lookup("AXA XL Reinsurance Ltd.")
        self.assertEqual(xl["jurisdiction"], "Bermuda")
        self.assertEqual(xl["word"], "HALT")
        xl_e = jdx.lookup("AXA XL Reinsurance Ltd.", cls="4")
        self.assertEqual(xl_e["word"], "ON LIST")

    def test_ambiguous_partner_re_halts_without_a_score(self):
        r = self.client.get("/v1/jdx?q=Partner%20Re")
        self.assertEqual(r.status_code, 400)
        data = r.get_json()
        self.assertEqual(data["error"], "ambiguous")
        self.assertTrue(data["not_a_score"])
        html = self.client.get("/jdx?q=Partner%20Re").get_data(as_text=True)
        self.assertIn("HALT", html)
        self.assertIn("not a pick-list", html.lower())

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/jdx").get_data(as_text=True)
        self.assertIn("Paste the assuming jurisdiction", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("vault", text.lower())
        self.assertNotIn("their_production", text)
        self.assertNotIn("Book Bind Room", text)
        self.assertNotIn("4.81%", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/jdx?q=Cayman%20Islands&collateral=LOC").get_data(
            as_text=True
        )
        self.assertIn("HALT", html)
        self.assertIn("Book Bind Room · $1,750", html)
        self.assertIn('href="/bind-room"', html)
        self.assertIn("stranger verify", html.lower())
        body = self.client.post(
            "/v1/jdx/check",
            json={"q": "Bermuda", "cls": "E"},
        ).get_json()
        self.assertEqual(body["word"], "ON LIST")
        self.assertTrue(body.get("event_id"))
        self.assertIn("/v1/verify?event_id=", body.get("verify_url") or "")
        self.assertTrue(body.get("receipt_hash"))

    def test_crin_page_links_jdx(self):
        html = self.client.get("/crin").get_data(as_text=True)
        self.assertIn('href="/jdx"', html)


if __name__ == "__main__":
    unittest.main()
