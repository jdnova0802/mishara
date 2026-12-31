"""FAR 9.405 ownership-tie finding — HALT on virtual office, not GAO same-UEI."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-far405.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import far405 as far405_mod  # noqa: E402
import far405_join as join  # noqa: E402


class Far405Tests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_and_sitemap(self):
        r = self.client.get("/.well-known/far405.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-far405-v1")
        self.assertEqual(data["as_of"], "2026-12-26")
        self.assertEqual(data["count"], 3)
        self.assertTrue(data["gao_same_uei_is_not_this_product"])
        self.assertTrue(data["medicaid_frozen"])
        self.assertEqual(len(data["sources"]["names_sha256"]), 64)
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/far405", sm)

    def test_aero_and_award_halt(self):
        aero = far405_mod.lookup("WADZBN1EZ4S6")
        self.assertEqual(aero["word"], "HALT")
        self.assertIn("virtual office", aero["claim"].lower())
        self.assertNotIn("UNPAID", aero["word"])
        mrc = far405_mod.lookup("75N98027C00002")
        self.assertEqual(mrc["word"], "HALT")
        self.assertEqual(mrc["institution"]["uei"], "CNZYHF5Y3M53")
        self.assertIn("3167132.39", mrc["claim"].replace(",", "") or mrc["claim"])
        serif = far405_mod.lookup("Erdem Serif")
        self.assertEqual(serif["word"], "HALT")
        self.assertIn("not a named-principal", serif["claim"].lower())

    def test_lockheed_is_not_on_book(self):
        body = far405_mod.lookup("Lockheed Martin")
        self.assertEqual(body["word"], "NOT ON BOOK")
        self.assertFalse(body["halt"])
        r = self.client.get("/v1/far405?q=Lockheed")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["word"], "NOT ON BOOK")

    def test_boca_ambiguous_halts(self):
        r = self.client.get("/v1/far405?q=Boca+Raton")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.get_json()["error"], "ambiguous")

    def test_html_is_a_check_not_a_medicaid_pitch(self):
        text = self.client.get("/far405").get_data(as_text=True)
        self.assertIn("Paste the UEI", text)
        self.assertNotIn("Thera-Play", text)
        self.assertNotIn("Jordan", text)
        self.assertNotIn("Stripe", text)
        self.assertIn("GAO-26-107466", text)
        self.assertIn("no public number yet", text.lower())

    def test_result_offers_bind_room(self):
        html = self.client.get("/far405?q=WADZBN1EZ4S6").get_data(as_text=True)
        self.assertIn("HALT", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/far405/check", json={"q": "CNZYHF5Y3M53"}).get_json()
        self.assertEqual(body["word"], "HALT")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))

    def test_join_virtual_office_is_halt_not_unpaid(self):
        out = join.classify_tie(
            excluded_uei="WADZBN1EZ4S6",
            excluded_street="1200 N. Federal Hwy.",
            excluded_zip="33432",
            excluded_suite="Ste. 200",
            other_uei="CNZYHF5Y3M53",
            other_street="1200 N FEDERAL HWY",
            other_zip="33432",
            other_suite="STE 200",
            award_amount=3167132.39,
            award_start="2026-11-01",
            exclusion_date="2026-10-26",
            named_principal=False,
        )
        self.assertEqual(out["word"], "HALT")
        self.assertEqual(out["kind"], "virtual_office")

    def test_join_same_uei_is_gao_not_product(self):
        out = join.classify_tie(
            excluded_uei="ABC123",
            excluded_street="1 Main St",
            excluded_zip="12345",
            excluded_suite=None,
            other_uei="ABC123",
            other_street="1 Main St",
            other_zip="12345",
            other_suite=None,
            award_amount=5_000_000,
            award_start="2026-11-01",
            exclusion_date="2026-10-01",
            named_principal=True,
        )
        self.assertEqual(out["kind"], "same_uei")
        self.assertIn("GAO-26-107466", out["claim"])

    def test_join_named_principal_unique_street_is_unpaid(self):
        out = join.classify_tie(
            excluded_uei="EXCLUEI1XXXX",
            excluded_street="5219 Fairlawn Ave",
            excluded_zip="21215",
            excluded_suite=None,
            other_uei="OTHERUEIXXXXX",
            other_street="5219 Fairlawn Avenue",
            other_zip="21215",
            other_suite=None,
            award_amount=2_000_000,
            award_start="2026-11-01",
            exclusion_date="2026-10-01",
            named_principal=True,
        )
        self.assertEqual(out["word"], "UNPAID")
        self.assertEqual(out["kind"], "ownership_tie")


if __name__ == "__main__":
    unittest.main()
