"""GLEIF reporting exception vs FDIC named parent — not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-exception.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import exception as exception_mod  # noqa: E402


class ExceptionTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/exception.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-exception-v1")
        self.assertEqual(data["as_of"], "2026-12-25/2026-12-18")
        self.assertEqual(data["count"], 6)
        self.assertEqual(
            data["sources"]["exception_lei_sha256"],
            "325692d2e033b393af5be28c252f72492da8a3c47ce8404acd5f258fba6f8db3",
        )
        self.assertEqual(
            data["sources"]["rssd_sha256"],
            "1614cd48cbc786a5588ab73a3db96f519448f29c939943033ba2dc2d1646cfae",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/exception", sm)

    def test_jpm_named_omaha_exception_fnb_halt(self):
        jpm = exception_mod.lookup("JPMorgan")
        self.assertEqual(jpm["word"], "NAMED")
        self.assertFalse(jpm["halt"])
        omaha = exception_mod.lookup("First National Bank of Omaha")
        self.assertEqual(omaha["word"], "EXCEPTION")
        self.assertTrue(omaha["halt"])
        self.assertEqual(omaha["institution"]["exception_reason"], "NON_CONSOLIDATING")
        self.assertEqual(omaha["institution"]["fdic_parent"], "LAURITZEN CORP")
        self.assertEqual(omaha["institution"]["lei"], "LDVFX8JEECFFE8HRWA73")
        hawaii = exception_mod.lookup("First Hawaiian")
        self.assertEqual(hawaii["word"], "EXCEPTION")
        self.assertEqual(hawaii["institution"]["exception_reason"], "NON_PUBLIC")
        agri = exception_mod.lookup("Agribank")
        self.assertEqual(agri["word"], "NOT ON BOOK")
        self.assertEqual(exception_mod.lookup("First National Bank")["word"], "HALT")
        self.assertEqual(exception_mod.lookup("City National Bank")["word"], "NOT ON BOOK")
        ids = {n["lei"] for n in exception_mod.load().get("nodes") or []}
        self.assertEqual(len(ids), 6)

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/exception").get_data(as_text=True)
        self.assertIn("Paste the charter. Read whether GLEIF excepted the parent FDIC named.", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/exception?q=First+National+Bank+of+Omaha").get_data(as_text=True)
        self.assertIn("EXCEPTION", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/exception/check", json={"q": "JPMorgan"}).get_json()
        self.assertEqual(body["word"], "NAMED")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
