"""Nisaba keep: live copy cannot name an old QUSFI month as current."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-keep.db")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import keep  # noqa: E402
import watch_keep  # noqa: E402


class KeepTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_banned_labels_are_intermediate_lists_only(self):
        banned = keep.banned_current_labels()
        self.assertIn("September 30, 2026", banned)
        self.assertNotIn("November 30, 2026", banned)
        self.assertNotIn("December 31, 2025", banned)

    def test_repo_copy_is_on_the_current_month(self):
        repo = keep.scan_repo()
        self.assertEqual(repo["hits"], [], repo)
        self.assertTrue(repo["ok"])

    def test_hits_in_flags_stale_english_title(self):
        hits = keep.hits_in(
            "As of the list dated September 30, 2026, CCB is off.",
            path="gate/diligence.py",
        )
        self.assertEqual(hits[0]["stale_label"], "September 30, 2026")

    def test_catalog_names_the_family(self):
        body = keep.catalog()
        ids = {row["id"] for row in body["brands"]}
        self.assertEqual(body["spec"], "nisaba-keep-v1")
        self.assertGreaterEqual(ids, {"gate", "velaru", "mishara"})
        self.assertEqual(body["current_as_of"], "2026-11-30")
        self.assertTrue(body["ok"])

    def test_watch_repo_exits_clean(self):
        self.assertEqual(watch_keep.main(["--repo"]), 0)

    def test_well_known_and_health_advertise_keep(self):
        r = self.client.get("/.well-known/keep.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "nisaba-keep-v1")
        self.assertTrue(data["ok"])
        health = self.client.get("/health").get_json()
        self.assertEqual(health["keep"]["spec"], "nisaba-keep-v1")
        self.assertTrue(health["keep"]["ok"])
        self.assertEqual(data["pulse"]["current_as_of"], "2026-11-30")
        self.assertFalse(data["pulse"]["probed"])
        self.assertIn("QUSFI 2026-11-30", data["pulse"]["word"])
        home = self.client.get("/qusfi").get_data(as_text=True)
        self.assertIn("QUSFI 2026-11-30", home)
        self.assertIn("keep.json", home)


if __name__ == "__main__":
    unittest.main()
