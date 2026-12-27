"""Receipt-key rotation/revocation. Not item 142."""
from __future__ import annotations

import base64
import os
import sys
import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import dfir  # noqa: E402
import key_rotation  # noqa: E402
import receipt  # noqa: E402
import signing_custody  # noqa: E402


def _pair():
    priv = Ed25519PrivateKey.generate()
    priv_b = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    pub_b = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return base64.b64encode(priv_b).decode("ascii"), base64.b64encode(pub_b).decode("ascii")


class KeyRotationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "receipt_keys.json"
        os.environ["GATE_RECEIPT_KEY_LOG"] = str(self.path)
        self.old_priv, self.old_pub = _pair()
        self.new_priv, self.new_pub = _pair()
        os.environ["GATE_RECEIPT_PRIVATE_KEY"] = self.old_priv
        os.environ["GATE_RECEIPT_PUBLIC_KEY"] = self.old_pub

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("GATE_RECEIPT_KEY_LOG", None)

    def test_retired_key_still_verifies(self):
        digest = "aa" * 32
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as K

        sig = base64.b64encode(
            K.from_private_bytes(base64.b64decode(self.old_priv)).sign(digest.encode("utf-8"))
        ).decode("ascii")
        old_fp = receipt.receipt_public_key_fingerprint()
        rotated = key_rotation.record_rotation(
            new_public_key_b64=self.new_pub, tree_size=4, path=self.path
        )
        self.assertTrue(rotated["ok"])
        os.environ["GATE_RECEIPT_PRIVATE_KEY"] = self.new_priv
        os.environ["GATE_RECEIPT_PUBLIC_KEY"] = self.new_pub
        self.assertTrue(
            receipt.verify_receipt_signature(receipt_hash=digest, signature_b64=sig)
        )
        self.assertEqual(key_rotation.trust(fingerprint=old_fp, leaf_index=3), "retired")
        custody = signing_custody.status()
        self.assertTrue(custody["single_admin"])
        self.assertFalse(custody["hsm"])

    def test_revoked_after_cut_is_untrusted(self):
        fp = receipt.receipt_public_key_fingerprint()
        key_rotation.record_rotation(
            new_public_key_b64=self.new_pub, tree_size=2, path=self.path
        )
        key_rotation.record_revocation(fingerprint=fp, tree_size=2, path=self.path)
        self.assertEqual(key_rotation.trust(fingerprint=fp, leaf_index=1), "retired")
        self.assertEqual(key_rotation.trust(fingerprint=fp, leaf_index=2), "untrusted")
        issued = receipt.issue_receipt(
            event_id="evt-revoked",
            fuse_id="fuse_x",
            job_id=None,
            decision="BLOCK",
            acted=False,
            verify_url="https://example/verify",
            created_at="2026-11-10T16:00:00+00:00",
            hop={"verdict": False, "state": "DEAD"},
            prev_receipt_hash=None,
        )
        row = {
            "id": "evt-revoked",
            "fuse_id": "fuse_x",
            "job_id": None,
            "decision": "BLOCK",
            "acted": False,
            "verify_url": "https://example/verify",
            "created_at": "2026-11-10T16:00:00+00:00",
            "hop": {"verdict": False, "state": "DEAD"},
            "prev_receipt_hash": None,
            "receipt_hash": issued["receipt_hash"],
            "receipt_signature": issued["receipt_signature"],
            "receipt_public_key_fingerprint": fp,
        }
        pad = [
            {"id": "a", "receipt_hash": "11" * 32},
            {"id": "b", "receipt_hash": "22" * 32},
            row,
        ]
        out = dfir.public_verify(row, public_url="https://example", rows=pad)
        self.assertTrue(out["hash_matches"])
        self.assertTrue(out["signature_ok"])
        self.assertTrue(out["untrusted"])
        self.assertEqual(out["key_status"], "untrusted")
        self.assertFalse(out["verified"])
        self.assertEqual(out["consistency"]["word"], "GREW")
        cat = key_rotation.catalog(public_url="https://example")
        self.assertTrue(cat["single_admin"])
        self.assertFalse(cat["hsm"])
        self.assertEqual(cat["schedule"], "quarterly")
        self.assertIn("Does not rotate item 142", cat["plain"])


if __name__ == "__main__":
    unittest.main()
