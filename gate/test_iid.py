"""IID Quarterly Listing — surplus lines alien eligibility, not a rating."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-iid.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import iid  # noqa: E402
import jdx  # noqa: E402


class IidTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes_and_forbids_rating(self):
        r = self.client.get("/.well-known/iid.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-iid-v1")
        self.assertEqual(data["as_of"], "2026-10-01")
        self.assertEqual(data["edition"], 253)
        self.assertEqual(data["company_count"], 88)
        self.assertEqual(data["syndicate_count"], 104)
        self.assertEqual(
            data["sources"]["pdf_sha256"],
            "1ce8d02eae43bb63cf48321777148db081e2dba0145e6f427c8667c29dd155a6",
        )
        blob = str(data).lower()
        self.assertNotIn("credit score", blob)
        self.assertIn("not a rating", blob)
        self.assertTrue(data["urls"]["page"].endswith("/iid"))
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/iid", sm)

    def test_allianz_on_list(self):
        body = iid.lookup("AA-1344102")
        self.assertEqual(body["word"], "ON LIST")
        self.assertEqual(body["institution"]["name"], "Allianz Global Corporate & Specialty SE")
        self.assertEqual(body["institution"]["domicile"], "Germany")

    def test_convex_1987_added_this_edition(self):
        body = iid.lookup("1987")
        self.assertEqual(body["word"], "ON LIST")
        self.assertEqual(body["institution"]["syndicate"], "1987")
        self.assertIn("Convex", body["institution"]["name"])

    def test_rq_1110_deleted_is_halt(self):
        body = iid.lookup("1110")
        self.assertEqual(body["word"], "HALT")
        self.assertEqual(body["error"], "unmatched")

    def test_barbados_energy_mutual_on_iid_halt_on_jdx(self):
        iid_body = iid.lookup("Energy Insurance Mutual Limited")
        self.assertEqual(iid_body["word"], "ON LIST")
        self.assertEqual(iid_body["institution"]["domicile"], "Barbados")
        jdx_body = jdx.lookup("Barbados")
        self.assertEqual(jdx_body["word"], "HALT")

    def test_ambiguous_partner_re_halts_without_a_score(self):
        r = self.client.get("/v1/iid?q=PartnerRe")
        self.assertEqual(r.status_code, 400)
        data = r.get_json()
        self.assertEqual(data["error"], "ambiguous")
        self.assertTrue(data["not_a_score"])
        html = self.client.get("/iid?q=PartnerRe").get_data(as_text=True)
        self.assertIn("HALT", html)
        self.assertIn("not a pick-list", html.lower())

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/iid").get_data(as_text=True)
        self.assertIn("Paste the alien insurer or Lloyd's syndicate", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("vault", text.lower())
        self.assertNotIn("their_production", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/iid?q=AA-1344102").get_data(as_text=True)
        self.assertIn("ON LIST", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/iid/check", json={"q": "AA-1344102"}).get_json()
        self.assertEqual(body["word"], "ON LIST")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))

    def test_jdx_page_links_iid(self):
        html = self.client.get("/jdx").get_data(as_text=True)
        self.assertIn('href="/iid"', html)


if __name__ == "__main__":
    unittest.main()
