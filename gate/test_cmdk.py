"""Desk jump — grouped cmdk, paste to /file, not a credit score."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-cmdk.db")
os.environ.pop("RENDER_EXTERNAL_URL", None)
os.environ.pop("RENDER_EXTERNAL_HOSTNAME", None)

if os.path.exists(os.environ["GATE_DB_PATH"]):
    os.remove(os.environ["GATE_DB_PATH"])

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402


class CmdkTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_nav_has_file_and_jump(self):
        html = self.client.get("/").get_data(as_text=True)
        self.assertIn('href="/file"', html)
        self.assertIn("data-cmdk-open", html)
        self.assertIn("Paste a name, or jump", html)
        self.assertIn("Desk jump", html)
        self.assertIn("/static/cmdk.js", html)

    def test_js_files_paste_and_live_books(self):
        js = self.client.get("/static/cmdk.js").get_data(as_text=True)
        self.assertIn("/file?q=", js)
        self.assertIn('href: "/open"', js)
        self.assertIn('href: "/lei"', js)
        self.assertIn('href: "/exception"', js)
        self.assertIn('href: "/uk"', js)
        self.assertIn('href: "/inc"', js)
        self.assertIn('href: "/began"', js)
        self.assertIn('href: "/theraplay"', js)
        self.assertIn('href: "/house"', js)
        self.assertIn('href: "/chips"', js)
        self.assertIn('group: "findings"', js)
        self.assertIn('group: "more"', js)
        self.assertNotIn("try \u201cvertical\u201d", js)
        self.assertNotIn("/kudurru", js)
        self.assertNotIn("/dating", js)
        self.assertNotIn("/operator", js)
        self.assertNotIn("/erra-curve", js)

    def test_file_page_still_checks(self):
        r = self.client.get("/file")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Paste the name or number once", r.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
