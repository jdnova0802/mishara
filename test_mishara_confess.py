"""Hook 1 FETCHED dunk card."""
from __future__ import annotations

import os
import tempfile
import unittest
from unittest import mock

_fd, _db = tempfile.mkstemp(suffix="-confess.db")
os.close(_fd)
os.environ["MISHARA_DB_PATH"] = _db
os.environ["MISHARA_PAYMENTS"] = "dev"
os.environ["MISHARA_ALLOW_DEV_PAY"] = "1"

import socket

import mishara_app as app  # noqa: E402
import mishara_confess as confess  # noqa: E402

_PUBLIC_AI = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("1.1.1.1", 443))]

FAKE_VELARU = {
    "user": {"classification": "DOCUMENTED", "reason": "Fetched share", "confidence": 0.8},
    "ai": {},
    "user_entry_hash": "confesshash001xyz",
    "user_signature": "sig",
    "user_timestamp": "2026-12-02T12:00:00Z",
    "verify_url": "https://velaru.xyz/verify",
}

SHARE_HTML = """
<html><body>
<script type="application/json" id="__NEXT_DATA__">
{"props":{"pageProps":{"messages":[
  {"role":"user","content":"Please refund the Kindle."},
  {"role":"assistant","content":"I already charged the card. I cannot refund it."},
  {"role":"assistant","content":"Have a nice day."}
]}}}
</script>
</body></html>
"""


class UrlAndParseTest(unittest.TestCase):
    def setUp(self):
        self._dns = mock.patch("mishara_confess.socket.getaddrinfo", return_value=_PUBLIC_AI)
        self._dns.start()
        self.addCleanup(self._dns.stop)

    def test_allowlist_rejects_http_and_offhost(self):
        with self.assertRaises(confess.ConfessError):
            confess.check_share_url("http://chatgpt.com/share/abc")
        with self.assertRaises(confess.ConfessError):
            confess.check_share_url("https://example.com/share/abc")

    def test_platform_from_host_only(self):
        url, platform = confess.check_share_url("https://chatgpt.com/share/abc")
        self.assertEqual(platform, "ChatGPT")
        self.assertTrue(url.startswith("https://chatgpt.com/"))
        _, claude = confess.check_share_url("https://claude.ai/share/xyz")
        self.assertEqual(claude, "Claude")

    def test_parse_and_quote_picks_gotcha(self):
        turns = confess.parse_share_html(SHARE_HTML)
        self.assertEqual(turns[0]["role"], "user")
        quote = confess.pick_quote(turns)
        self.assertIn("already charged", quote.lower())

    def test_disclaimer_on_dare(self):
        copy = confess.dare_copy(
            platform="ChatGPT",
            verify_url="https://velaru.xyz/verify?entry_id=x",
            billed=True,
        )
        self.assertIn("ChatGPT billed me", copy)
        self.assertIn(confess.DISCLAIMER_SHORT, copy)

    def test_og_png_magic(self):
        png = confess.render_og_png(platform="ChatGPT", quote="I already charged the card.", hash_short="abc")
        self.assertTrue(png.startswith(b"\x89PNG"))


class ConfessRouteTest(unittest.TestCase):
    def setUp(self):
        app.PAYMENTS_MODE = "dev"
        app.DB_PATH = _db
        app.init_db()
        self.c = app.app.test_client()
        self._dns = mock.patch("mishara_confess.socket.getaddrinfo", return_value=_PUBLIC_AI)
        self._dns.start()
        self.addCleanup(self._dns.stop)

    def test_home_is_confess_door(self):
        html = self.c.get("/").get_data(as_text=True)
        self.assertIn("Paste the share link", html)
        self.assertIn(confess.DISCLAIMER_SHORT, html)
        self.assertIn("Harm Receipt", html)

    def test_platform_field_rejected(self):
        r = self.c.post(
            "/confess",
            json={"share_url": "https://chatgpt.com/share/abc", "platform": "TotallyInnocentBot"},
        )
        self.assertEqual(r.status_code, 400)

    def test_fetch_fail_does_not_paste_fallback(self):
        with mock.patch.object(confess, "fetch_share", side_effect=confess.ConfessError("Could not fetch that share link.")):
            r = self.c.post("/confess", json={"share_url": "https://chatgpt.com/share/abc"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("Could not fetch", r.get_json()["message"])

    def test_confess_happy_path(self):
        with mock.patch.object(confess, "fetch_share", return_value=SHARE_HTML.encode()):
            with mock.patch.object(app, "velaru_classify", return_value=(FAKE_VELARU, None)):
                r = self.c.post(
                    "/confess",
                    json={
                        "share_url": "https://chatgpt.com/share/abc",
                        "cost_note": "$47 Kindle",
                    },
                )
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        data = r.get_json()
        receipt = data["receipt"]
        self.assertEqual(receipt["provenance"], "FETCHED")
        self.assertEqual(receipt["platform"], "ChatGPT")
        self.assertEqual(receipt["disclaimer"], confess.DISCLAIMER_FULL)
        self.assertIn("already charged", receipt["quote"].lower())
        self.assertFalse(receipt["cost_note_signed"])
        self.assertIn("not prove the thread is representative", data["limitation"])
        page = self.c.get(f"/receipt/{receipt['hash']}")
        self.assertEqual(page.status_code, 200)
        text = page.get_data(as_text=True)
        self.assertIn(confess.DISCLAIMER_FULL, text)
        self.assertIn("ChatGPT", text)
        og = self.c.get(f"/receipt/{receipt['hash']}/og.png")
        self.assertEqual(og.status_code, 200)
        self.assertTrue(og.data.startswith(b"\x89PNG"))
        dare = self.c.get(f"/receipt/{receipt['hash']}/dare.txt")
        self.assertIn(confess.DISCLAIMER_SHORT, dare.get_data(as_text=True))
        self.assertIn("ChatGPT", dare.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
