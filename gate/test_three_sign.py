"""Decision-sign triple, unanchored banner, issuing snapshot-only guard."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-three-sign.db")
os.environ.pop("GATE_SEAL_ANCHOR_MODE", None)
os.environ.pop("GATE_SEAL_ANCHOR_SPEND", None)

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import anomaly_detection as anomaly_detection_mod  # noqa: E402
import case_file as case_file_mod  # noqa: E402
import dfir  # noqa: E402
import issuing_snapshot  # noqa: E402
import link_graph  # noqa: E402
import receipt  # noqa: E402
import seal_anchor  # noqa: E402


class ThreeSignTests(unittest.TestCase):
    def setUp(self):
        self.client = app_mod.app.test_client()

    def test_decision_receipt_signs_three_hashes(self):
        hop = {"stripe_payload": {"id": "iauth_x", "amount": 100}}
        issued = receipt.issue_receipt(
            event_id="evt-triple",
            fuse_id="fuse_x",
            job_id=None,
            decision="BLOCK",
            acted=False,
            verify_url="https://example/verify",
            created_at="2026-12-27T13:00:00+00:00",
            hop=hop,
            prev_receipt_hash=None,
        )
        sign = hop["decision_sign"]
        self.assertTrue(sign["stripe_payload_hash"])
        self.assertTrue(sign["policy_version_hash"])
        self.assertTrue(sign["merkle_root"])
        self.assertEqual(sign["stripe_payload_hash"], receipt.hash_payload({"id": "iauth_x", "amount": 100}))
        row = {
            "id": "evt-triple",
            "fuse_id": "fuse_x",
            "job_id": None,
            "decision": "BLOCK",
            "acted": False,
            "verify_url": "https://example/verify",
            "created_at": "2026-12-27T13:00:00+00:00",
            "hop": hop,
            "prev_receipt_hash": None,
            "receipt_hash": issued["receipt_hash"],
            "receipt_signature": issued["receipt_signature"],
            "receipt_public_key_fingerprint": issued["receipt_public_key_fingerprint"],
        }
        out = dfir.public_verify(row, public_url="https://example")
        self.assertTrue(out["hash_matches"])
        self.assertEqual(out["decision_sign"]["stripe_payload_hash"], sign["stripe_payload_hash"])
        self.assertEqual(out["decision_sign"]["policy_version_hash"], sign["policy_version_hash"])
        self.assertEqual(out["decision_sign"]["merkle_root"], sign["merkle_root"])

    def test_unanchored_banner_on_verify_and_build(self):
        self.assertTrue(seal_anchor.local_only())
        banner = seal_anchor.unanchored_banner()
        self.assertEqual(banner["word"], "Unanchored — Local-Only Mode")
        v = self.client.get("/verify")
        self.assertEqual(v.status_code, 200)
        self.assertIn(b"Unanchored", v.data)
        self.assertIn(b"Local-Only Mode", v.data)
        self.assertIn(b"data-unanchored-elapsed", v.data)
        self.assertIn(b"status-card", v.data)
        self.assertIn(b"not a public timestamp", v.data.lower())
        b = self.client.get("/build")
        self.assertEqual(b.status_code, 200)
        self.assertIn(b"Unanchored", b.data)
        ident = self.client.get("/.well-known/build.json").get_json()
        self.assertEqual(ident["unanchored"]["word"], "Unanchored — Local-Only Mode")
        self.assertFalse(ident["hsm"])
        self.assertTrue(ident["single_admin"])

    def test_issuing_webhook_refuses_graph_anomaly_osint(self):
        snap = issuing_snapshot.require_signed()
        self.assertIn("policy_version_hash", snap)
        with issuing_snapshot.webhook_guard():
            with self.assertRaises(RuntimeError) as ctx:
                link_graph.records_from_bind_events([])
            self.assertIn("snapshot-only", str(ctx.exception))
            with self.assertRaises(RuntimeError):
                anomaly_detection_mod.compute_baseline([], cohort_vertical="x", metric="brier_score")
            with self.assertRaises(RuntimeError):
                case_file_mod.list_osint()
        link_graph.records_from_bind_events([])


if __name__ == "__main__":
    unittest.main()
