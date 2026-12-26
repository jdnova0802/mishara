"""Ceded desk — this desk's states, not a public CRIN list."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-ceded.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import ceded  # noqa: E402


class CededTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_and_sitemap(self):
        r = self.client.get("/.well-known/ceded.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-ceded-v1")
        self.assertEqual(data["max_states"], 8)
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/ceded", sm)

    def test_axa_on_ga_desk_halt_on_il_desk(self):
        ga = ceded.mint_seat()
        self.assertEqual(ceded.put(ga, "GA")["word"], "ON DESK")
        self.assertEqual(ceded.lookup(ga, "AXA S.A.")["word"], "ON DESK")
        il = ceded.mint_seat()
        self.assertEqual(ceded.put(il, "IL")["word"], "ON DESK")
        halt = ceded.lookup(il, "AXA S.A.")
        self.assertEqual(halt["word"], "HALT")
        self.assertIn("not passported in this desk's states", halt["claim"])

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/ceded", follow_redirects=True).get_data(as_text=True)
        self.assertIn("States this desk writes", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        minted = self.client.get("/ceded")
        self.assertEqual(minted.status_code, 302)
        loc = minted.headers["Location"]
        html = self.client.get(loc + "&action=put&q=GA").get_data(as_text=True)
        self.assertIn("ON DESK", html)
        self.assertIn("Book Bind Room · $1,750", html)
        seat = loc.split("seat=")[-1].split("&")[0]
        body = self.client.post(
            "/v1/ceded/check", json={"seat": seat, "q": "AXA S.A."}
        ).get_json()
        self.assertEqual(body["word"], "ON DESK")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
