"""Basel 0% MDBs — CRE20.14, not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-mdb.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import mdb  # noqa: E402


class MdbTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/mdb.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-mdb-v1")
        self.assertEqual(data["as_of"], "2026-11-30")
        self.assertEqual(data["count"], 17)
        self.assertEqual(
            data["sources"]["names_sha256"],
            "4bb9534c66a2a8618b4385b8dd82eed46dbe24736aadffd9e61ccfec85cb9a59",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/mdb", sm)

    def test_world_bank_on_imf_ndb_afrexim_halt(self):
        self.assertEqual(mdb.lookup("World Bank")["word"], "ON LIST")
        self.assertEqual(mdb.lookup("IDB Invest")["word"], "ON LIST")
        self.assertEqual(mdb.lookup("IMF")["word"], "HALT")
        self.assertEqual(mdb.lookup("New Development Bank")["word"], "HALT")
        self.assertEqual(mdb.lookup("Afreximbank")["word"], "HALT")

    def test_inter_american_ambiguous_halts(self):
        r = self.client.get("/v1/mdb?q=Inter-American")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.get_json()["error"], "ambiguous")

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/mdb").get_data(as_text=True)
        self.assertIn("Paste the development bank", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/mdb?q=World+Bank").get_data(as_text=True)
        self.assertIn("ON LIST", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/mdb/check", json={"q": "World Bank"}).get_json()
        self.assertEqual(body["word"], "ON LIST")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
