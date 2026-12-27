"""Issuing dedupe, encrypted backup, external STH, JCS hashes, policy registry."""
from __future__ import annotations

import base64
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-correctness.db")
os.environ["GATE_BACKUP_DIR"] = os.path.join(tempfile.gettempdir(), "gate-test-backups")
os.environ["GATE_BACKUP_KEY"] = base64.b64encode(os.urandom(32)).decode("ascii")
os.environ["GATE_BACKUP_STATE"] = os.path.join(tempfile.gettempdir(), "gate-test-backup-state.json")
os.environ["GATE_BACKUP_AUTORUN"] = "0"
os.environ["GATE_EXTERNAL_WITNESS_AUTOPUSH"] = "0"
os.environ["GATE_POLICY_REGISTRY_DIR"] = os.path.join(tempfile.gettempdir(), "gate-test-policies")
os.environ.pop("GATE_EXTERNAL_WITNESS_REPO", None)
os.environ.pop("GATE_SNAPSHOT_LINT_PATH", None)

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import (
        Encoding,
        NoEncryption,
        PrivateFormat,
        PublicFormat,
    )

    _priv = Ed25519PrivateKey.generate()
    _priv_b = _priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    _pub_b = _priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    os.environ["GATE_RECEIPT_PRIVATE_KEY"] = base64.b64encode(_priv_b).decode("utf-8")
    os.environ["GATE_RECEIPT_PUBLIC_KEY"] = base64.b64encode(_pub_b).decode("utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import app as app_mod  # noqa: E402
import db as db_mod  # noqa: E402
import encrypted_backup  # noqa: E402
import external_witness  # noqa: E402
import issuing_dedup  # noqa: E402
import issuing_mouth as mouth  # noqa: E402
import issuing_snapshot  # noqa: E402
import jcs  # noqa: E402
import policy_registry  # noqa: E402
import policy_transcript  # noqa: E402
import receipt  # noqa: E402


class CorrectnessTests(unittest.TestCase):
    def setUp(self):
        db_mod.init_db()
        self.client = app_mod.app.test_client()

    def test_jcs_is_key_order_stable(self):
        a = jcs.dumps({"b": 1, "a": {"z": True, "y": None}})
        b = jcs.dumps({"a": {"y": None, "z": True}, "b": 1})
        self.assertEqual(a, b)
        self.assertEqual(a, '{"a":{"y":null,"z":true},"b":1}')
        h1 = receipt.hash_payload({"id": "iauth_1", "amount": 0})
        h2 = receipt.hash_payload({"amount": 0, "id": "iauth_1"})
        self.assertEqual(h1, h2)
        self.assertEqual(len(h1), 64)

    def test_policy_hash_registers_and_resolves(self):
        digest = policy_transcript.policy_hash([{"id": "rul_x", "action": "BLOCK"}])
        rec = policy_registry.get(digest)
        self.assertIsNotNone(rec)
        self.assertEqual(rec["policy_version_hash"], digest)
        r = self.client.get(f"/policies/{digest}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["rules"][0]["id"], "rul_x")
        missing = self.client.get("/policies/" + ("ab" * 32))
        self.assertEqual(missing.status_code, 404)

    def test_live_policy_is_not_empty(self):
        rules = policy_transcript.live_rules()
        self.assertGreater(len(rules), 0)
        ids = {str(r.get("id")) for r in rules if isinstance(r, dict)}
        self.assertIn("mandate_required", ids)
        self.assertIn("amount_exceeds_cap", ids)
        digest = policy_transcript.policy_hash()
        rec = policy_registry.get(digest)
        self.assertTrue(rec and rec.get("rules"))
        r = self.client.get(f"/policies/{digest}")
        self.assertEqual(r.status_code, 200)
        body = r.get_json()
        self.assertGreater(len(body["rules"]), 0)
        self.assertEqual(body["spec"], "gate-policy-registry-v1")
        self.assertEqual(body["policy_version_hash"], digest)

    def test_issuing_retry_does_not_grow_tree(self):
        auth = mouth.dogfood_authorization(amount_cents=500, max_amount="50.00")
        auth["id"] = "iauth_dedupe_one"
        first = self.client.post("/v1/issuing/authorization", json=auth)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.get_json(), {"approved": True})
        second = self.client.post("/v1/issuing/authorization", json=auth)
        self.assertEqual(second.get_json(), {"approved": True})
        created = self.client.post(
            "/v1/issuing/authorization",
            json={
                "id": "evt_created_same_auth",
                "type": "issuing_authorization.created",
                "data": {"object": auth},
            },
        )
        self.assertEqual(created.get_json().get("ignored"), "issuing_authorization.created")
        rows = [
            r
            for r in db_mod.list_bind_events_chronological()
            if (r.get("hop") or {}).get("authorization_id") == "iauth_dedupe_one"
        ]
        self.assertEqual(len(rows), 1)
        hit = issuing_dedup.find(auth_id="iauth_dedupe_one")
        self.assertTrue(hit["replay"] or hit.get("bind_event_id"))

    def test_encrypted_backup_writes_local_blob(self):
        db_mod.record_bind_event(fuse_id="fuse_x", decision="BLOCK", hop={"rail": "test"})
        out = encrypted_backup.run(force=True)
        self.assertTrue(out.get("ok"), out)
        self.assertTrue(Path(out["locator"]).is_file())
        self.assertGreater(out["bytes"], 12)
        st = self.client.get("/.well-known/backup.json").get_json()
        self.assertTrue(st["configured"])

    def test_external_sth_unconfigured(self):
        with mock.patch.dict(os.environ, {"GATE_EXTERNAL_WITNESS_REPO": ""}, clear=False):
            g = external_witness.glance(live_root="aa" * 32, live_size=0)
            self.assertEqual(g["word"], "UNCONFIGURED")
        self.assertEqual(external_witness.repo(), "jdnova0802/mishara")
        self.assertEqual(external_witness.ref(), "gate-sth")
        with mock.patch.object(
            external_witness,
            "fetch",
            return_value={"heads": [{"root_hash": "aa" * 32, "tree_size": 0}]},
        ):
            matched = external_witness.glance(live_root="aa" * 32, live_size=0)
        self.assertEqual(matched["word"], "MATCH")
        self.assertIn("gate-sth", matched.get("blob_url") or "")
        with mock.patch.object(
            external_witness,
            "fetch",
            return_value={"heads": [{"root_hash": "bb" * 32, "tree_size": 1}]},
        ):
            with mock.patch.dict(os.environ, {"GATE_EXTERNAL_WITNESS_REPO": "example/sth"}):
                diverged = external_witness.glance(live_root="aa" * 32, live_size=1)
        self.assertEqual(diverged["word"], "DIVERGED")

    def test_stripe_payload_hash_uses_jcs(self):
        auth = {"id": "iauth_jcs", "amount": 0, "currency": "usd", "z": 1, "a": 2}
        h = issuing_snapshot.hash_stripe_payload(auth)
        self.assertEqual(len(h), 64)
        self.assertEqual(h, issuing_snapshot.hash_stripe_payload({"currency": "usd", "id": "iauth_jcs", "amount": 0}))


if __name__ == "__main__":
    unittest.main()
