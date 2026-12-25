"""Object panel — one paste as nodes, not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-object.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import obj as object_mod  # noqa: E402


class ObjectTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_and_sitemap(self):
        r = self.client.get("/.well-known/object.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-object-v1")
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/object", sm)

    def test_jpm_object_has_center_and_book_edges(self):
        body = object_mod.lookup("JPMorgan")
        self.assertTrue(body.get("object_id"))
        self.assertGreaterEqual(body["on_list_nodes"], 1)
        kinds = {n["kind"] for n in body["nodes"]}
        self.assertEqual(kinds, {"object", "book"})
        self.assertTrue(any(e["src"] == "paste" for e in body["edges"]))

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/object").get_data(as_text=True)
        self.assertIn("This paste is one object", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/object?q=JPMorgan").get_data(as_text=True)
        self.assertIn("Object", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/object/check", json={"q": "JPMorgan"}).get_json()
        self.assertTrue(body.get("object_id"))
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
