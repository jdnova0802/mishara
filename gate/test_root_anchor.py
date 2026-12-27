"""GitHub-committed append-only Merkle head log."""
from __future__ import annotations

import hashlib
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
    def test_committed_file_is_empty_tree_log(self):
        rec = root_anchor.load()
        empty = hashlib.sha256(b"gate-evidence-empty").hexdigest()
        heads = root_anchor.heads_from(rec)
        self.assertEqual(rec["spec"], "gate-merkle-root-log-v1")
        self.assertEqual(heads[0]["root_hash"], empty)
        self.assertEqual(heads[0]["root_hash"], evidence_log.EMPTY_LEAF.hex())
        self.assertEqual(heads[0]["tree_size"], 0)
        self.assertTrue(root_anchor.log_monotonic(heads))
        self.assertIn("Never delete a head", rec["plain"])

    def test_legacy_snapshot_wraps_as_one_head(self):
        wrapped = root_anchor.heads_from(
            {"spec": "gate-merkle-root-anchor-v1", "root_hash": "ab" * 32, "tree_size": 0}
        )
        self.assertEqual(len(wrapped), 1)
        self.assertEqual(wrapped[0]["root_hash"], "ab" * 32)

    def test_locator_consistent_when_live_equals_latest(self):
        rec = root_anchor.load()
        last = root_anchor.latest(rec)
        loc = root_anchor.locator(live_root=last["root_hash"], live_size=0)
        self.assertTrue(loc["live_matches_anchor"])
        self.assertTrue(loc["log_monotonic"])
        self.assertEqual(loc["word"], "CONSISTENT")
        self.assertEqual(loc["path"], "gate/anchors/merkle_root.json")

    def test_score_stale_when_live_grew(self):
        rec = root_anchor.load()
        last = root_anchor.latest(rec)
        self.assertEqual(
            root_anchor.score(live_root="ab" * 32, live_size=3, rec=rec),
            "STALE",
        )
        loc = root_anchor.locator(live_root=last["root_hash"], live_size=9)
        self.assertEqual(loc["word"], "STALE")

    def test_score_diverged_on_shrink_or_rewrite(self):
        rec = {
            "heads": [
                {"tree_size": 0, "root_hash": "aa" * 32},
                {"tree_size": 2, "root_hash": "bb" * 32},
            ]
        }
        self.assertEqual(
            root_anchor.score(live_root="cc" * 32, live_size=1, rec=rec),
            "DIVERGED",
        )
        self.assertEqual(
            root_anchor.score(live_root="cc" * 32, live_size=2, rec=rec),
            "DIVERGED",
        )
        broken = {
            "heads": [
                {"tree_size": 2, "root_hash": "aa" * 32},
                {"tree_size": 1, "root_hash": "bb" * 32},
            ]
        }
        self.assertFalse(root_anchor.log_monotonic(root_anchor.heads_from(broken)))
        self.assertEqual(
            root_anchor.score(live_root="bb" * 32, live_size=1, rec=broken),
            "DIVERGED",
        )

    def test_append_grows_and_refuses_rewrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "merkle_root.json"
            first = root_anchor.append_head(
                root_hash="aa" * 32,
                tree_size=0,
                path=path,
                as_of="2026-12-27T12:30:00+00:00",
            )
            self.assertTrue(first["ok"])
            grew = root_anchor.append_head(
                root_hash="bb" * 32,
                tree_size=2,
                path=path,
            )
            self.assertTrue(grew["ok"])
            self.assertEqual(len(grew["heads"]), 2)
            self.assertEqual(grew["heads"][1]["prev_root_hash"], "aa" * 32)
            rewrite = root_anchor.append_head(
                root_hash="cc" * 32,
                tree_size=2,
                path=path,
            )
            self.assertFalse(rewrite["ok"])
            self.assertEqual(rewrite["word"], "DIVERGED")
            shrink = root_anchor.append_head(
                root_hash="aa" * 32,
                tree_size=0,
                path=path,
            )
            self.assertFalse(shrink["ok"])
            same = root_anchor.append_head(
                root_hash="bb" * 32,
                tree_size=2,
                path=path,
            )
            self.assertTrue(same.get("noop"))
            back = root_anchor.load(path)
            self.assertEqual(len(back["heads"]), 2)

    def test_consistency_glance_grew_from_github_empty(self):
        leaves = ["aa" * 32, "bb" * 32]
        live = evidence_log.merkle_root(leaves)
        glance = root_anchor.consistency_glance(
            live_root=live,
            live_size=2,
            leaves=leaves,
            public_url="https://gate.example",
        )
        self.assertEqual(glance["word"], "GREW")
        self.assertTrue(glance["valid"])
        self.assertIn("grew consistently from the root published on 2026-12-27", glance["plain"])
        self.assertIn("no history was rewritten", glance["plain"])
        self.assertIn("evidence-consistency.json?old_size=0", glance["proof_url"])
        held = root_anchor.consistency_glance(
            live_root=evidence_log.merkle_root([]),
            live_size=0,
            leaves=[],
            public_url="https://gate.example",
        )
        self.assertEqual(held["word"], "HELD")
        self.assertTrue(held["valid"])
        bad = root_anchor.consistency_glance(
            live_root="cc" * 32,
            live_size=2,
            leaves=leaves,
        )
        self.assertEqual(bad["word"], "DIVERGED")
        self.assertFalse(bad["valid"])


if __name__ == "__main__":
    unittest.main()
