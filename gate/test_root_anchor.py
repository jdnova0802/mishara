"""GitHub-committed Merkle root snapshot."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import evidence_log  # noqa: E402
import root_anchor  # noqa: E402


class RootAnchorTests(unittest.TestCase):
    def test_committed_file_is_empty_tree(self):
        rec = root_anchor.load()
        empty = hashlib.sha256(b"gate-evidence-empty").hexdigest()
        self.assertEqual(rec["root_hash"], empty)
        self.assertEqual(rec["root_hash"], evidence_log.EMPTY_LEAF.hex())
        self.assertEqual(rec["tree_size"], 0)
        self.assertIn("GitHub", rec["plain"])
        self.assertIn("Not a Base", rec["plain"])

    def test_locator_matches_when_live_equals_file(self):
        rec = root_anchor.load()
        loc = root_anchor.locator(live_root=rec["root_hash"], live_size=0)
        self.assertTrue(loc["live_matches_anchor"])
        self.assertEqual(loc["host"], "github.com")
        self.assertEqual(loc["path"], "gate/anchors/merkle_root.json")
        self.assertIn("Not a Base transaction", loc["plain"])

    def test_locator_stale_when_live_differs(self):
        loc = root_anchor.locator(live_root="ab" * 32, live_size=9)
        self.assertFalse(loc["live_matches_anchor"])
        self.assertEqual(loc["live_tree_size"], 9)

    def test_write_snapshot_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "merkle_root.json"
            written = root_anchor.write_snapshot(
                root_hash="cd" * 32,
                tree_size=2,
                path=path,
                as_of="2026-12-27T12:30:00+00:00",
            )
            self.assertEqual(written["tree_size"], 2)
            self.assertIsNone(written["preimage"])
            back = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(back["root_hash"], "cd" * 32)


if __name__ == "__main__":
    unittest.main()
