"""/.well-known/build.json — process identity a stranger can GET."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-build-identity.db")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import build_identity  # noqa: E402


class BuildIdentityTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_well_known_build_names_binaries(self):
        r = self.client.get("/.well-known/build.json")
        self.assertEqual(r.status_code, 200)
        body = r.get_json()
        self.assertEqual(body["spec"], "gate-build-v1")
        self.assertTrue(body["single_admin"])
        self.assertFalse(body["hsm"])
        self.assertIn("receipt_key_fingerprint", body)
        self.assertIn("merkle_root", body)
        self.assertIn("git_sha", body)
        self.assertTrue(body["jwks"].endswith("/.well-known/prefinality-jwks.json"))
        self.assertTrue(body["receipt_keys"].endswith("/.well-known/receipt-keys.json"))
        self.assertTrue(body["verify"].endswith("/verify"))
        self.assertIn("consistency", body)
        self.assertIn(body["consistency"]["word"], ("GREW", "HELD", "DIVERGED", "UNCHECKED"))
        self.assertIn("does not rotate item 142", body["plain"])
        loc = body["root_anchor"]
        self.assertEqual(loc["host"], "github.com")
        self.assertEqual(loc["path"], "gate/anchors/merkle_root.json")
        self.assertIn("live_matches_anchor", loc)
        self.assertIn("Not a Base transaction", loc["plain"])
        if loc.get("github_raw"):
            self.assertIn("raw.githubusercontent.com", loc["github_raw"])

    def test_gate_manifest_points_at_build(self):
        gate = self.client.get("/.well-known/gate.json").get_json()
        self.assertTrue(str(gate.get("build") or "").endswith("/.well-known/build.json"))
        self.assertTrue(str(gate.get("verify") or "").endswith("/verify"))

    def test_verify_page_is_on_site_match_mismatch(self):
        page = self.client.get("/verify")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"MATCH", page.data)
        self.assertIn(b"MISMATCH", page.data)
        self.assertIn(b"CONSISTENT", page.data)
        self.assertIn(b"DIVERGED", page.data)
        self.assertIn(b"STALE", page.data)
        loc = self.client.get("/.well-known/build.json").get_json()["root_anchor"]
        self.assertTrue(loc.get("log_monotonic"))
        self.assertGreaterEqual(int(loc.get("heads_count") or 0), 1)
        self.assertIn(b"/v1/verify", page.data)
        self.assertIn(b"proof.json", page.data)
        self.assertIn(b"UNTRUSTED", page.data)
        self.assertIn(b"grew consistently from the root published", page.data)
        self.assertIn(b"receipt-keys.json", page.data)
        keys = self.client.get("/.well-known/receipt-keys.json")
        self.assertEqual(keys.status_code, 200)
        catalog = keys.get_json()
        self.assertEqual(catalog["spec"], "gate-receipt-key-log-v1")
        self.assertTrue(catalog["single_admin"])
        self.assertFalse(catalog["hsm"])
        self.assertEqual(catalog["schedule"], "quarterly")
        self.assertIn("raw.githubusercontent.com", page.headers.get("Content-Security-Policy", ""))
        self.assertNotIn(b"digital diplomatics", page.data)

    def test_snapshot_does_not_claim_hsm(self):
        snap = build_identity.snapshot(
            public_url="https://gate.example",
            tree_head={"root_hash": "abc", "tree_size": 0},
        )
        self.assertEqual(snap["merkle_root"], "abc")
        self.assertFalse(snap["hsm"])
        self.assertFalse(snap["their_production"])
        self.assertFalse(snap["root_anchor"]["live_matches_anchor"])


if __name__ == "__main__":
    unittest.main()
