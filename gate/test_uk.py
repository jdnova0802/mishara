"""OpenAI Help vs EU Terms UK provider — not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-uk.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import uk  # noqa: E402


class UkTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/uk.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-uk-v1")
        self.assertEqual(data["as_of"], "2026-12-25")
        self.assertEqual(data["count"], 2)
        self.assertEqual(
            data["sources"]["join_sha256"],
            "6fbe3f9017a62133370af170f624f41312ad4ab2f57facbbafa830ad25fc605a",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/uk", sm)

    def test_uk_mismatch_switzerland_match_openai_halt(self):
        uk_row = uk.lookup("UK")
        self.assertEqual(uk_row["word"], "MISMATCH")
        self.assertTrue(uk_row["halt"])
        self.assertEqual(uk_row["institution"]["terms_entity"], "OpenAI OpCo, LLC")
        self.assertEqual(uk_row["institution"]["help_entity"], "(Help silent)")
        self.assertEqual(uk.lookup("7063675")["word"], "MISMATCH")
        ch = uk.lookup("Switzerland")
        self.assertEqual(ch["word"], "MATCH")
        self.assertFalse(ch["halt"])
        self.assertEqual(ch["institution"]["terms_entity"], "OpenAI Ireland Ltd")
        self.assertEqual(uk.lookup("OpenAI")["word"], "HALT")
        self.assertEqual(uk.lookup("Agribank")["word"], "NOT ON BOOK")
        self.assertTrue(uk.providers_same("OpenAI Ireland Ltd", "OpenAI Ireland Limited"))
        self.assertFalse(uk.providers_same("OpenAI OpCo, LLC", ""))

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/uk").get_data(as_text=True)
        self.assertIn("Paste the residence. Read whether Help and EU Terms name the same provider.", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/uk?q=UK").get_data(as_text=True)
        self.assertIn("MISMATCH", html)
        self.assertIn("OpenAI OpCo, LLC", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/uk/check", json={"q": "Switzerland"}).get_json()
        self.assertEqual(body["word"], "MATCH")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
