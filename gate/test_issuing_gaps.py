"""FX hold buffer, cold bootstrap, receipt claims, S3/R2 backup destination."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
import uuid

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-issuing-gaps.db")
os.environ["GATE_BACKUP_AUTORUN"] = "0"
os.environ["GATE_EXTERNAL_WITNESS_AUTOPUSH"] = "0"
os.environ["GATE_SNAPSHOT_LINT_PATH"] = os.path.join(
    tempfile.gettempdir(), "gate-test-gaps-lint.json"
)
os.environ["GATE_CUSTODY_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-gaps-custody.json")
os.environ.pop("GATE_TEST_BOOTSTRAP", None)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import app as app_mod  # noqa: E402
import encrypted_backup  # noqa: E402
import issuing_bootstrap  # noqa: E402
import issuing_fx  # noqa: E402
import issuing_mouth as mouth  # noqa: E402
import issuing_settle  # noqa: E402
import prefinality as pf  # noqa: E402
import receipt as receipt_mod  # noqa: E402


class FxHoldTests(unittest.TestCase):
    def test_cap_uses_billing_not_merchant_amount(self):
        auth = mouth.dogfood_authorization(amount_cents=0, max_amount="50.00")
        auth["pending_request"] = {
            "amount": 1500,
            "currency": "usd",
            "merchant_amount": 140000,
            "merchant_currency": "jpy",
            "amount_details": {"atm_fee": 100},
        }
        fx = issuing_fx.cap_view(auth)
        self.assertTrue(fx["ok"])
        self.assertEqual(fx["hold_cents"], 1600)
        self.assertEqual(fx["amount"], "16.00")
        self.assertEqual(fx["currency"], "USD")
        self.assertTrue(fx["fx_buffered"])
        self.assertEqual(fx["merchant_currency"], "JPY")
        body = mouth.authorization_to_evaluate_body(auth)
        self.assertEqual(body["transfer"]["amount"], "16.00")
        self.assertEqual(body["transfer"]["currency"], "USD")
        self.assertNotEqual(body["transfer"]["amount"], "1400.00")

    def test_eur_billing_is_unhedged(self):
        auth = mouth.dogfood_authorization(amount_cents=0, max_amount="50.00")
        auth["currency"] = "eur"
        auth["pending_request"] = {
            "amount": 2000,
            "currency": "eur",
            "merchant_amount": 2000,
            "merchant_currency": "eur",
        }
        fx = issuing_fx.cap_view(auth)
        self.assertFalse(fx["ok"])
        self.assertEqual(fx["signal"], "fx_unhedged")
        body = mouth.authorization_to_evaluate_body(auth)
        rec = pf.evaluate(body, public_url="https://gate.example")
        self.assertEqual(rec["decision"], "NO_GO")
        self.assertIn("unsupported_currency", rec["signals"])

    def test_settlement_ignores_merchant_amount(self):
        rec = issuing_settle.apply_event(
            etype="issuing_transaction.created",
            event_id="evt_fx_settle_" + uuid.uuid4().hex[:8],
            obj={
                "id": "ipi_fx",
                "authorization": "iauth_fxhold1",
                "type": "capture",
                "amount": 1500,
                "currency": "usd",
                "merchant_amount": 140000,
                "merchant_currency": "jpy",
            },
        )
        self.assertTrue(rec["ok"])
        self.assertEqual(rec["amount"], 15.0)
        self.assertEqual(rec["currency"], "USD")


class BootstrapTests(unittest.TestCase):
    def test_dev_mode_alone_does_not_mint_keys(self):
        os.environ.pop("GATE_TEST_BOOTSTRAP", None)
        rec = issuing_bootstrap.ensure()
        self.assertFalse(rec.get("ephemeral_keys"))
        self.assertFalse(issuing_bootstrap.test_mode())

    def test_test_bootstrap_materializes_baseline(self):
        os.environ["GATE_TEST_BOOTSTRAP"] = "1"
        os.environ.pop("GATE_RECEIPT_PRIVATE_KEY", None)
        os.environ.pop("GATE_RECEIPT_PUBLIC_KEY", None)
        try:
            rec = issuing_bootstrap.ensure()
        finally:
            os.environ.pop("GATE_TEST_BOOTSTRAP", None)
        self.assertTrue(rec["ok"])
        self.assertTrue(rec["test_mode"])
        self.assertTrue(rec["empty_root"])
        self.assertEqual(rec["tree_size"], 0)
        self.assertTrue(rec["policy"]["materialized"])
        self.assertTrue(rec["custody"]["test_mode"])
        self.assertFalse(rec["custody"]["hsm"])
        page = app_mod.app.test_client().get("/.well-known/issuing-bootstrap.json")
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.get_json()["spec"], "gate-issuing-bootstrap-v1")


class ClaimsAndBackupTests(unittest.TestCase):
    def test_receipt_replay_claims(self):
        os.environ["GATE_ENVIRONMENT"] = "test"
        os.environ["GATE_TENANT_ID"] = "tenant_a"
        os.environ["GATE_AUDIENCE"] = "diligence"
        hop = receipt_mod.receipt_claims({"environment": "test"})
        self.assertEqual(hop["environment"], "test")
        self.assertEqual(hop["tenant_id"], "tenant_a")
        self.assertEqual(hop["audience"], "diligence")
        os.environ.pop("GATE_ENVIRONMENT", None)
        os.environ.pop("GATE_TENANT_ID", None)
        os.environ.pop("GATE_AUDIENCE", None)

    def test_backup_status_names_s3_r2(self):
        st = encrypted_backup.status()
        self.assertEqual(st["spec"], "gate-encrypted-backup-v1")
        self.assertIn("S3/R2", st["plain"])


if __name__ == "__main__":
    unittest.main()
