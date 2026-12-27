"""Drop-in issuing worker, audit/dispute exports, receipt claims, snapshot lint."""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-drop-in.db")
try:
    import base64

    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import (
        Encoding,
        NoEncryption,
        PrivateFormat,
        PublicFormat,
    )

    _priv = Ed25519PrivateKey.generate()
    _priv_bytes = _priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    _pub_bytes = _priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    os.environ["GATE_RECEIPT_PRIVATE_KEY"] = base64.b64encode(_priv_bytes).decode("utf-8")
    os.environ["GATE_RECEIPT_PUBLIC_KEY"] = base64.b64encode(_pub_bytes).decode("utf-8")
except Exception:
    pass
os.environ.pop("GATE_ENVIRONMENT", None)
os.environ.pop("GATE_TENANT_ID", None)
os.environ.pop("GATE_AUDIENCE", None)
os.environ["GATE_SNAPSHOT_LINT_PATH"] = os.path.join(
    tempfile.gettempdir(), "gate-test-snapshot-lint.json"
)

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import audit_export  # noqa: E402
import db as db_mod  # noqa: E402
import receipt  # noqa: E402
import snapshot_lint  # noqa: E402


class DropInTests(unittest.TestCase):
    def setUp(self):
        db_mod.init_db()
        self.client = app_mod.app.test_client()
        pin = os.environ["GATE_SNAPSHOT_LINT_PATH"]
        if os.path.exists(pin):
            os.remove(pin)

    def test_worker_is_served(self):
        r = self.client.get("/sdk/issuing/worker.mjs")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"handleIssuingAuthorization", r.data)
        self.assertIn(b"issuing_authorization.request", r.data)
        self.assertIn(b"decisionSign", r.data)

    def test_worker_node_script(self):
        script = Path(HERE) / "sdk" / "issuing" / "worker.test.mjs"
        proc = subprocess.run(
            ["node", str(script)],
            cwd=str(script.parent),
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("ok", proc.stdout)

    def test_receipt_claims_when_named(self):
        hop = {
            "environment": "prod",
            "tenant_id": "acct_1",
            "audience": "card_issuer",
            "stripe_payload": {"id": "iauth_c"},
        }
        issued = receipt.issue_receipt(
            event_id="evt-claims",
            fuse_id="issuing",
            job_id=None,
            decision="BLOCK",
            acted=False,
            verify_url="https://example/verify",
            created_at="2026-12-27T14:00:00+00:00",
            hop=hop,
            prev_receipt_hash=None,
        )
        body = json.loads(issued["canonical_receipt_json"])
        self.assertEqual(
            body["claims"],
            {
                "environment": "prod",
                "tenant_id": "acct_1",
                "audience": "card_issuer",
            },
        )

    def test_receipt_claims_omitted_when_unset(self):
        issued = receipt.issue_receipt(
            event_id="evt-noclaims",
            fuse_id="fuse_x",
            job_id=None,
            decision="ALLOW",
            acted=True,
            verify_url=None,
            created_at="2026-12-27T14:00:00+00:00",
            hop={},
            prev_receipt_hash=None,
        )
        body = json.loads(issued["canonical_receipt_json"])
        self.assertNotIn("claims", body)

    def test_snapshot_lint_unpinned_then_drift(self):
        first = snapshot_lint.evaluate()
        self.assertFalse(first["open"])
        self.assertEqual(first["status"], "unpinned")
        snapshot_lint.record_lint(note="test pin")
        ok = snapshot_lint.evaluate()
        self.assertFalse(ok["open"])
        self.assertEqual(ok["status"], "linted")
        pin_path = Path(os.environ["GATE_SNAPSHOT_LINT_PATH"])
        pin = json.loads(pin_path.read_text(encoding="utf-8"))
        pin["snapshot_hash"] = "00" * 32
        pin_path.write_text(json.dumps(pin), encoding="utf-8")
        drifted = snapshot_lint.evaluate()
        self.assertTrue(drifted["open"])
        self.assertEqual(drifted["action"], "HALT_ISSUING")
        lint_json = self.client.get("/.well-known/snapshot-lint.json").get_json()
        self.assertTrue(lint_json["open"])

    def test_issuing_webhook_fail_closes_on_snapshot_drift(self):
        snapshot_lint.record_lint(note="then drift")
        pin_path = Path(os.environ["GATE_SNAPSHOT_LINT_PATH"])
        pin = json.loads(pin_path.read_text(encoding="utf-8"))
        pin["snapshot_hash"] = "ff" * 32
        pin_path.write_text(json.dumps(pin), encoding="utf-8")
        import issuing_mouth as mouth

        auth = mouth.dogfood_authorization(amount_cents=900, max_amount="50.00")
        r = self.client.post("/v1/issuing/authorization", json=auth)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json(), {"approved": False})

    def test_audit_pack_and_dispute_bundle(self):
        eid = db_mod.record_bind_event(
            fuse_id="issuing",
            decision="BLOCK",
            hop={
                "rail": "issuing",
                "authorization_id": "iauth_dispute1",
                "stripe_payload_hash": "ab" * 32,
            },
        )
        now = datetime.now(timezone.utc)
        start = (now - timedelta(hours=1)).date().isoformat()
        end = (now + timedelta(hours=1)).date().isoformat()
        pack = self.client.get(f"/v1/export/audit-pack?from={start}&to={end}")
        self.assertEqual(pack.status_code, 200)
        self.assertEqual(pack.mimetype, "application/zip")
        zf = zipfile.ZipFile(io.BytesIO(pack.data))
        names = zf.namelist()
        self.assertIn("MANIFEST.json", names)
        self.assertIn("evidence-head.json", names)
        self.assertIn(f"receipts/{eid}.json", names)
        self.assertIn(f"proofs/{eid}.json", names)
        manifest = json.loads(zf.read("MANIFEST.json"))
        self.assertEqual(manifest["spec"], "gate-audit-pack-v1")
        self.assertFalse(manifest["certified"])
        self.assertFalse(manifest["soc2"])
        missing = self.client.get("/v1/export/audit-pack")
        self.assertEqual(missing.status_code, 400)

        dispute = self.client.get(f"/v1/export/stripe-dispute/{eid}")
        self.assertEqual(dispute.status_code, 200)
        body = dispute.get_json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["card_network"]["authorization_id"], "iauth_dispute1")
        self.assertIn("inclusion_proof", body)
        self.assertIn("receipt", body)
        gone = self.client.get("/v1/export/stripe-dispute/no-such-event")
        self.assertEqual(gone.status_code, 404)

    def test_catalog_lists_new_mouths(self):
        gate = self.client.get("/.well-known/gate.json").get_json()
        self.assertTrue(str(gate["issuing_worker"]).endswith("/sdk/issuing/worker.mjs"))
        self.assertTrue(str(gate["audit_pack"]).endswith("/v1/export/audit-pack"))
        self.assertTrue(str(gate["stripe_dispute_bundle"]).endswith("/v1/export/stripe-dispute"))
        self.assertTrue(str(gate["snapshot_lint"]).endswith("/.well-known/snapshot-lint.json"))


if __name__ == "__main__":
    unittest.main()
