"""FDIC failed-bank list — closed charter is HALT, not a score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-fail.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import fail as fail_mod  # noqa: E402


class FailTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/fail.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-fail-v1")
        self.assertEqual(data["as_of"], "2026-11-27")
        self.assertEqual(data["count"], 579)
        self.assertEqual(
            data["sources"]["names_sha256"],
            "1f661fa91839fceb060ea550af8495f409ed7051843788f464a0b64ed5cc1563",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/fail", sm)

    def test_united_fidelity_and_first_republic_halt(self):
        uf = fail_mod.lookup("United Fidelity")
        self.assertEqual(uf["word"], "HALT")
        self.assertEqual(uf["institution"]["cert"], "29566")
        fr = fail_mod.lookup("59017")
        self.assertEqual(fr["word"], "HALT")
        self.assertIn("First Republic", fr["institution"]["name"])
        svb = fail_mod.lookup("Silicon Valley Bank")
        self.assertEqual(svb["word"], "HALT")

    def test_living_name_is_not_on_book_not_a_pass(self):
        body = fail_mod.lookup("Jefferies")
        self.assertEqual(body["word"], "NOT ON BOOK")
        self.assertFalse(body["halt"])
        self.assertIn("not a finding that the name is safe", body["claim"].lower())
        r = self.client.get("/v1/fail?q=Jefferies")
        self.assertEqual(r.status_code, 200)

    def test_first_ambiguous_halts(self):
        r = self.client.get("/v1/fail?q=First Bank")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.get_json()["error"], "ambiguous")

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/fail").get_data(as_text=True)
        self.assertIn("Paste the bank or cert", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/fail?q=29566").get_data(as_text=True)
        self.assertIn("HALT", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/fail/check", json={"q": "29566"}).get_json()
        self.assertEqual(body["word"], "HALT")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
