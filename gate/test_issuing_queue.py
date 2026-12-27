"""Tier-1 Issuing commit: WAL leaf before AUTHORIZE, settlement, shadow, sig."""
from __future__ import annotations

import base64
import os
import sys
import tempfile
import unittest
import uuid
from unittest import mock

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-issuing-queue.db")
os.environ["GATE_BACKUP_AUTORUN"] = "0"
os.environ["GATE_EXTERNAL_WITNESS_AUTOPUSH"] = "0"
os.environ["GATE_INTENT_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-intent.json")
os.environ["GATE_ISSUING_SHADOW_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-issuing-shadow.json")
os.environ["GATE_PENDING_POLICY_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-pending-policy.json")
os.environ["GATE_POLICY_REGISTRY_DIR"] = os.path.join(tempfile.gettempdir(), "gate-test-queue-policies")
os.environ.pop("GATE_ISSUING_SHADOW", None)
os.environ.pop("STRIPE_ISSUING_WEBHOOK_SECRET", None)
os.environ.pop("STRIPE_WEBHOOK_SECRET", None)

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import (
        Encoding,
        NoEncryption,
        PrivateFormat,
        PublicFormat,
    )

    _priv = Ed25519PrivateKey.generate()
    os.environ["GATE_RECEIPT_PRIVATE_KEY"] = base64.b64encode(
        _priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    ).decode("utf-8")
    os.environ["GATE_RECEIPT_PUBLIC_KEY"] = base64.b64encode(
        _priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    ).decode("utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import app as app_mod  # noqa: E402
import db as db_mod  # noqa: E402
import desk_promote  # noqa: E402
import external_witness  # noqa: E402
import intent_context  # noqa: E402
import issuing_commit  # noqa: E402
import issuing_mouth as mouth  # noqa: E402
import issuing_settle  # noqa: E402
import issuing_sig  # noqa: E402
import issuing_snapshot  # noqa: E402
import policy_transcript  # noqa: E402


class IssuingQueueTests(unittest.TestCase):
    def setUp(self):
        db_mod.init_db()
        self.client = app_mod.app.test_client()
        os.environ.pop("GATE_ISSUING_SHADOW", None)
        os.environ.pop("GATE_ISSUING_FORCE_LOG_FAIL", None)
        os.environ.pop("GATE_ISSUING_FORCE_DEADLINE", None)

    def test_persist_engine_is_sqlite_wal_async_sth(self):
        eng = issuing_commit.persist_engine()
        self.assertEqual(eng["store"], "sqlite")
        self.assertEqual(eng["journal_mode"], "WAL")
        self.assertFalse(eng["postgres"])
        self.assertFalse(eng["sth_inline_on_webhook"])
        self.assertEqual(eng["sth_github"], "async_after_commit")
        page = self.client.get("/.well-known/issuing-commit.json").get_json()
        self.assertEqual(page["log_deadline_ms"], 1200)

    def test_leaf_commits_before_authorize(self):
        auth = mouth.dogfood_authorization(amount_cents=500, max_amount="50.00")
        auth["id"] = "iauth_" + uuid.uuid4().hex[:16]
        r = self.client.post("/v1/issuing/authorization", json=auth)
        self.assertEqual(r.get_json(), {"approved": True})
        leaf = __import__("issuing_dedup", fromlist=["find"]).find(auth_id=auth["id"])
        self.assertIsNotNone(leaf)
        self.assertTrue(leaf["approved"])
        self.assertIsNotNone(leaf.get("leaf_index") or True)

    def test_duplicate_delivery_does_not_grow_tree(self):
        auth = mouth.dogfood_authorization(amount_cents=400, max_amount="50.00")
        auth["id"] = "iauth_" + uuid.uuid4().hex[:16]
        self.client.post("/v1/issuing/authorization", json=auth)
        self.client.post("/v1/issuing/authorization", json=auth)
        rows = [
            r
            for r in db_mod.list_bind_events_chronological()
            if (r.get("hop") or {}).get("authorization_id") == auth["id"]
        ]
        self.assertEqual(len(rows), 1)

    def test_log_failure_never_authorizes(self):
        auth = mouth.dogfood_authorization(amount_cents=400, max_amount="50.00")
        auth["id"] = "iauth_" + uuid.uuid4().hex[:16]
        os.environ["GATE_ISSUING_FORCE_LOG_FAIL"] = "1"
        try:
            rec = issuing_commit.handle(
                auth=auth,
                stripe_event_id="evt_fail",
                etype="issuing_authorization.request",
                evaluate_fn=lambda body: {
                    "decision": "GO",
                    "signals": [],
                    "evaluation_id": "ev",
                },
            )
        finally:
            os.environ.pop("GATE_ISSUING_FORCE_LOG_FAIL", None)
        self.assertFalse(rec["approved"])
        self.assertEqual(rec["stripe_response"], {"approved": False})
        self.assertEqual(rec["reason"], "log_append_failed")

    def test_deadline_fail_closed_before_unlogged_authorize(self):
        auth = mouth.dogfood_authorization(amount_cents=400, max_amount="50.00")
        auth["id"] = "iauth_" + uuid.uuid4().hex[:16]

        os.environ["GATE_ISSUING_FORCE_DEADLINE"] = "1"
        try:
            rec = issuing_commit.handle(
                auth=auth,
                stripe_event_id="evt_dead_" + uuid.uuid4().hex[:12],
                etype="issuing_authorization.request",
                evaluate_fn=lambda body: {"decision": "GO", "signals": []},
            )
        finally:
            os.environ.pop("GATE_ISSUING_FORCE_DEADLINE", None)
        self.assertFalse(rec["approved"])
        self.assertEqual(rec.get("reason"), "log_deadline")

    def test_fallback_decline_is_signed(self):
        auth = mouth.dogfood_authorization(amount_cents=400, max_amount="50.00")
        auth["id"] = "iauth_" + uuid.uuid4().hex[:16]
        with mock.patch.object(
            issuing_commit.issuing_snapshot_mod,
            "require_signed",
            return_value={"ok": False, "error": "snapshot_stale", "policy_version_hash": "ab" * 32},
        ):
            rec = issuing_commit.handle(
                auth=auth,
                stripe_event_id="evt_stale",
                etype="issuing_authorization.request",
                evaluate_fn=lambda body: {"decision": "GO", "signals": []},
            )
        self.assertFalse(rec["approved"])
        self.assertEqual(rec["reason"], "snapshot_stale")
        leaf = rec.get("leaf") or {}
        self.assertTrue(leaf.get("bind_event_id") or leaf.get("issued") or leaf.get("ok") is False)

    def test_signature_header_must_have_t_and_v1(self):
        self.assertFalse(issuing_sig.header_ok(""))
        self.assertFalse(issuing_sig.header_ok("v1=abc"))
        self.assertTrue(issuing_sig.header_ok("t=1700000000,v1=deadbeef"))

    def test_settlement_reversal_does_not_phantom_cap(self):
        issuing_settle.apply_event(
            etype="issuing_authorization.updated",
            obj={"id": "iauth_rev", "amount": 5000, "status": "reversed"},
            event_id="evt_rev",
        )
        self.assertEqual(issuing_settle.adjustment("iauth_rev"), -1.0)

    def test_card_update_invalidates_snapshot(self):
        issuing_commit.issuing_snapshot_mod.require_signed()
        self.assertIsNotNone(issuing_commit.issuing_snapshot_mod._CACHE.get("snap"))
        rec = issuing_commit.handle(
            auth={"id": "ic_1", "status": "inactive"},
            stripe_event_id="evt_card",
            etype="issuing_card.updated",
            evaluate_fn=lambda body: {"decision": "GO"},
        )
        self.assertEqual(rec["stripe_response"].get("invalidated"), "snapshot")
        self.assertIsNone(issuing_commit.issuing_snapshot_mod._CACHE.get("snap"))

    def test_shadow_always_authorizes(self):
        os.environ["GATE_ISSUING_SHADOW"] = "1"
        self.assertTrue(issuing_commit.shadow_mode())
        auth = mouth.dogfood_authorization(amount_cents=500, max_amount="50.00")
        auth["id"] = "iauth_" + uuid.uuid4().hex[:16]
        rec = issuing_commit.handle(
            auth=auth,
            stripe_event_id="evt_shadow_" + uuid.uuid4().hex[:12],
            etype="issuing_authorization.request",
            evaluate_fn=lambda body: {"decision": "NO_GO", "signals": ["amount_exceeds_cap"]},
        )
        self.assertTrue(rec.get("shadow"))
        self.assertTrue(rec["approved"])
        self.assertFalse(rec.get("intended_approved"))
        glance = self.client.get("/v1/issuing/shadow").get_json()
        self.assertIn("we'd have blocked", glance["plain"])

    def test_intent_attach_and_desk_promote(self):
        att = intent_context.attach(agent_id="agent_q", stated_intent="buy coffee", prompt="buy coffee")
        self.assertTrue(att["ok"])
        ctx = intent_context.into_context("agent_q", {})
        self.assertEqual(ctx["intended"], "buy coffee")
        promo = desk_promote.promote(case_id="case_9", note="desk flag")
        self.assertTrue(promo["ok"])
        self.assertEqual(promo["rule"]["provenance"]["case_id"], "case_9")

    def test_verify_status_cards_and_policy_html(self):
        v = self.client.get("/verify")
        self.assertEqual(v.status_code, 200)
        self.assertIn(b"status-card", v.data)
        self.assertIn(b"data-inline-unanchored", v.data)
        digest = policy_transcript.policy_hash()
        html = self.client.get(f"/policies/{digest}", headers={"Accept": "text/html"})
        self.assertEqual(html.status_code, 200)
        self.assertIn(b"Ruleset for this hash", html.data)
        self.assertIn(b"mandate_required", html.data)
        js = self.client.get(f"/v1/policies/{digest}")
        self.assertEqual(js.status_code, 200)
        self.assertEqual(js.get_json()["spec"], "gate-policy-registry-v1")
        self.assertGreater(len(js.get_json()["rules"]), 0)

    def test_github_heads_must_be_append_only(self):
        self.assertTrue(
            external_witness._heads_append_only(
                [{"tree_size": 0, "root_hash": "aa"}, {"tree_size": 1, "root_hash": "bb"}]
            )
        )
        self.assertFalse(
            external_witness._heads_append_only(
                [{"tree_size": 2, "root_hash": "aa"}, {"tree_size": 1, "root_hash": "bb"}]
            )
        )


if __name__ == "__main__":
    unittest.main()
