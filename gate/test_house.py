"""House book — this desk's names, not a public list."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-house.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import house  # noqa: E402


class HouseTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_and_sitemap(self):
        r = self.client.get("/.well-known/house.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-house-v1")
        self.assertEqual(data["max_names"], 8)
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/house", sm)

    def test_jpm_on_house_citi_qusfi_but_halt(self):
        seat = house.mint_seat()
        put = house.put(seat, "JPMorgan")
        self.assertEqual(put["word"], "ON HOUSE")
        self.assertEqual(house.lookup(seat, "JPMorgan")["word"], "ON HOUSE")
        citi = house.lookup(seat, "Citibank")
        self.assertEqual(citi["word"], "HALT")
        self.assertIn("not on this desk's house", citi["claim"])
        self.assertEqual(citi["qusfi"]["word"], "ON LIST")

    def test_off_list_cannot_go_on_house(self):
        seat = house.mint_seat()
        body = house.put(seat, "China Construction Bank Corporation")
        self.assertEqual(body["word"], "HALT")
        self.assertEqual(house.lookup(seat, "China Construction Bank Corporation")["word"], "HALT")

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/house", follow_redirects=True).get_data(as_text=True)
        self.assertIn("Names this desk will take", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        minted = self.client.get("/house")
        self.assertEqual(minted.status_code, 302)
        loc = minted.headers["Location"]
        self.assertIn("seat=", loc)
        html = self.client.get(loc + "&action=put&q=JPMorgan").get_data(as_text=True)
        self.assertIn("ON HOUSE", html)
        self.assertIn("Book Bind Room · $1,750", html)
        seat = loc.split("seat=")[-1].split("&")[0]
        body = self.client.post(
            "/v1/house/check", json={"seat": seat, "q": "JPMorgan"}
        ).get_json()
        self.assertEqual(body["word"], "ON HOUSE")
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))


if __name__ == "__main__":
    unittest.main()
