"""Desk file — one paste, every live book, not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-file.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import desk  # noqa: E402


def _row(body: dict, book: str) -> dict:
    return next(r for r in body["rows"] if r["book"] == book)


class DeskTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_head_lists_nine_books(self):
        r = self.client.get("/.well-known/file.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-file-v1")
        self.assertEqual(len(data["books"]), 22)
        self.assertIn("chips", data["books"])
        self.assertIn("mdb", data["books"])
        self.assertIn("tree", data["books"])
        self.assertIn("parent", data["books"])
        self.assertIn("mismatch", data["books"])
        self.assertIn("conflict", data["books"])
        self.assertIn("stale", data["books"])
        self.assertIn("open", data["books"])
        self.assertIn("lei", data["books"])
        self.assertIn("exception", data["books"])
        self.assertIn("uk", data["books"])
        self.assertIn("inc", data["books"])
        self.assertIn("began", data["books"])
        sm = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertIn("/file", sm)

    def test_jpm_chips_and_gsib_on_fail_not_on_book(self):
        by_id = desk.lookup("0002")
        self.assertEqual(_row(by_id, "chips")["word"], "ON LIST")
        self.assertEqual(_row(by_id, "gsib")["word"], "NOT ON BOOK")
        self.assertEqual(_row(by_id, "fail")["word"], "NOT ON BOOK")
        named = desk.lookup("JPMorgan")
        self.assertEqual(_row(named, "chips")["word"], "ON LIST")
        self.assertEqual(_row(named, "gsib")["word"], "ON LIST")
        self.assertEqual(_row(named, "tree")["word"], "ON TREE")
        self.assertEqual(_row(named, "parent")["word"], "ON PARENT")
        self.assertEqual(_row(named, "mismatch")["word"], "MATCH")
        self.assertEqual(_row(named, "conflict")["word"], "CLEAR")
        self.assertEqual(_row(named, "stale")["word"], "UNPROBED")
        self.assertEqual(_row(named, "open")["word"], "CLEAR")
        self.assertEqual(_row(named, "lei")["word"], "ISSUED")
        self.assertEqual(_row(named, "exception")["word"], "NAMED")
        self.assertEqual(_row(named, "uk")["word"], "NOT ON BOOK")
        uk_res = desk.lookup("UK")
        self.assertEqual(_row(uk_res, "uk")["word"], "MISMATCH")
        self.assertTrue(_row(uk_res, "uk")["halt"])
        self.assertEqual(_row(named, "inc")["word"], "NOT ON BOOK")
        inc_res = desk.lookup("Financial Connections")
        self.assertEqual(_row(inc_res, "inc")["word"], "MISMATCH")
        self.assertTrue(_row(inc_res, "inc")["halt"])
        self.assertEqual(_row(named, "began")["word"], "NOT ON BOOK")
        began_res = desk.lookup("J5ia5t9p3g9Q5Wi7r8Ev")
        self.assertEqual(_row(began_res, "began")["word"], "MISMATCH")
        self.assertTrue(_row(began_res, "began")["halt"])
        omaha = desk.lookup("First National Bank of Omaha")
        self.assertEqual(_row(omaha, "exception")["word"], "EXCEPTION")
        self.assertTrue(_row(omaha, "exception")["halt"])
        pea = desk.lookup("Peapack Private Bank")
        self.assertEqual(_row(pea, "lei")["word"], "LAPSED")
        self.assertTrue(_row(pea, "lei")["halt"])
        self.assertEqual(_row(named, "jdx")["word"], "NOT ON BOOK")
        self.assertEqual(_row(named, "pdeal")["word"], "ON LIST")
        world = desk.lookup("World Bank")
        self.assertEqual(_row(world, "mdb")["word"], "ON LIST")
        imf = desk.lookup("IMF")
        self.assertEqual(_row(imf, "mdb")["word"], "NOT ON BOOK")

    def test_jefferies_dealer_not_chips(self):
        body = desk.lookup("Jefferies")
        self.assertEqual(_row(body, "pdeal")["word"], "ON LIST")
        self.assertEqual(_row(body, "chips")["word"], "NOT ON BOOK")
        self.assertEqual(_row(body, "chaps")["word"], "NOT ON BOOK")
        self.assertEqual(_row(body, "mdb")["word"], "NOT ON BOOK")
        self.assertEqual(_row(body, "gsib")["word"], "NOT ON BOOK")

    def test_deutsche_chips_ambiguous_halts_file(self):
        r = self.client.get("/v1/file?q=Deutsche")
        self.assertEqual(r.status_code, 200)
        body = r.get_json()
        self.assertEqual(body["word"], "HALT")
        self.assertEqual(_row(body, "chips")["word"], "HALT")

    def test_html_is_a_check_not_a_pitch(self):
        text = self.client.get("/file").get_data(as_text=True)
        self.assertIn("Paste the name or number once", text)
        self.assertNotIn("Stripe", text)
        self.assertNotIn("Book Bind Room", text)

    def test_result_offers_bind_room_and_receipt(self):
        html = self.client.get("/file?q=0002").get_data(as_text=True)
        self.assertIn("CHIPS HVPS", html)
        self.assertIn("ON LIST", html)
        self.assertIn("Book Bind Room · $1,750", html)
        body = self.client.post("/v1/file/check", json={"q": "0002"}).get_json()
        self.assertTrue(body.get("event_id"))
        self.assertTrue(body.get("receipt_hash"))
        self.assertEqual(len(body["rows"]), 22)

    def test_ccb_halt_leads_with_identifier_source_and_qusfi_drop(self):
        body = desk.lookup("China Construction Bank")
        self.assertEqual(body["word"], "HALT")
        qusfi = _row(body, "qusfi")
        self.assertEqual(qusfi["word"], "OFF LIST")
        self.assertTrue(qusfi["halt"])
        self.assertEqual(qusfi["id"], "26014685")
        self.assertIn("China Construction Bank", qusfi["matched"] or "")
        self.assertTrue((qusfi.get("source_url") or "").endswith(".pdf"))
        self.assertEqual(qusfi["as_of"], "2026-11-30")
        change = qusfi["change"]
        self.assertEqual(change["kind"], "dropped")
        self.assertEqual(change["from"], "2025-12-31")
        self.assertEqual(change["to"], "2026-11-30")
        self.assertIn("not automatically dead", change["note"].lower())
        gsib = _row(body, "gsib")
        self.assertEqual(gsib["word"], "ON LIST")
        self.assertIn("P251126.pdf", gsib.get("source_url") or "")
        lead_books = [r["book"] for r in body["lead"]]
        self.assertEqual(lead_books[0], "qusfi")
        self.assertIn("gsib", lead_books)
        html = self.client.get("/file?q=China+Construction+Bank").get_data(as_text=True)
        lead_at = html.find("desk-file-lead")
        grid_at = html.find('class="desk-file"')
        self.assertGreater(lead_at, 0)
        self.assertGreater(grid_at, lead_at)
        self.assertIn("26014685", html)
        self.assertIn("Dropped 2025-12-31", html)
        self.assertIn("not automatically dead", html.lower())
        self.assertIn("svo_qusfi_list.pdf", html)
        self.assertIn("P251126.pdf", html)


if __name__ == "__main__":
    unittest.main()
