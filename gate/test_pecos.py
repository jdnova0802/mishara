"""PECOS × LEIE sieve mouth — DROP / RESIDUE, never UNPAID."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-pecos.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import pecos as pecos_mod  # noqa: E402


class PecosDeskTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_and_sitemap(self):
        r = self.client.get("/.well-known/pecos.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-pecos-v1")
        self.assertEqual(data["as_of"], "2026-12-26")
        self.assertEqual(data["count"], 2)
        self.assertFalse(data["same_person"])
        self.assertEqual(data["word_never"], "UNPAID")
        self.assertEqual(
            data["sources"]["names_sha256"],
            "481a9372826367396ea04b2f10856c374430c4351f476336fb526c92db454c79",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/pecos", sm)

    def test_chain_pac_is_drop(self):
        body = pecos_mod.lookup("PACCHAIN")
        self.assertEqual(body["word"], "DROP")
        self.assertNotEqual(body["word"], "UNPAID")
        self.assertEqual(body["institution"]["name"], "JOHN MITCHELL")
        named = pecos_mod.lookup("John Mitchell")
        self.assertEqual(named["word"], "DROP")

    def test_residue_is_not_unpaid(self):
        body = pecos_mod.lookup("Prudence Walker")
        self.assertEqual(body["word"], "RESIDUE")
        self.assertFalse(body["same_person"])
        self.assertEqual(body["word_never"], "UNPAID")
        ccn = pecos_mod.lookup("335001")
        self.assertEqual(ccn["word"], "RESIDUE")

    def test_off_book_is_not_a_pass(self):
        body = pecos_mod.lookup("Jefferies")
        self.assertEqual(body["word"], "NOT ON BOOK")
        self.assertFalse(body["halt"])
        r = self.client.get("/v1/pecos?q=Jefferies")
        self.assertEqual(r.status_code, 200)

    def test_html_is_a_check_not_a_search_engine(self):
        text = self.client.get("/pecos").get_data(as_text=True)
        self.assertIn("Paste the PAC, CCN, or owner", text)
        self.assertIn("never UNPAID", text)
        self.assertNotIn("Thera-Play", text)
        self.assertNotIn("Jordan", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room(self):
        html = self.client.get("/pecos?q=PACCHAIN").get_data(as_text=True)
        self.assertIn("DROP", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/pecos/check", json={"q": "PACCHAIN"}).get_json()
        self.assertEqual(body["word"], "DROP")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
