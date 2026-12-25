"""Bounded QUSFI × FDIC control tree — not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-tree.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import tree  # noqa: E402


class TreeTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_hashes(self):
        r = self.client.get("/.well-known/tree.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-tree-v1")
        self.assertEqual(data["as_of"], "2026-12-18")
        self.assertEqual(data["count"], 65)
        self.assertEqual(
            data["sources"]["rssd_sha256"],
            "1614cd48cbc786a5588ab73a3db96f519448f29c939943033ba2dc2d1646cfae",
        )
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/tree", sm)

    def test_jpm_on_agribank_off_first_national_halt(self):
        jpm = tree.lookup("JPMorgan")
        self.assertEqual(jpm["word"], "ON TREE")
        self.assertEqual(jpm["institution"]["rssd"], "852218")
        self.assertEqual(jpm["institution"]["parent_rssd"], "1039502")
        self.assertEqual(tree.lookup("Agribank")["word"], "NOT ON BOOK")
        first = tree.lookup("First National Bank")
        self.assertEqual(first["word"], "HALT")
        self.assertEqual(first["error"], "ambiguous")

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/tree").get_data(as_text=True)
        self.assertIn("Paste the issuer. Read the parent.", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/tree?q=JPMorgan").get_data(as_text=True)
        self.assertIn("ON TREE", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/tree/check", json={"q": "JPMorgan"}).get_json()
        self.assertEqual(body["word"], "ON TREE")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
