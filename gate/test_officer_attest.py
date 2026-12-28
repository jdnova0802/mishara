"""Officer-held Ed25519 over receipt_hash. Gate verifies; does not custody the key."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-officer-attest.db")
os.environ.pop("GATE_REKOR_URL", None)

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

_gate_priv = Ed25519PrivateKey.generate()
_gate_priv_b = _gate_priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
_gate_pub_b = _gate_priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
os.environ["GATE_RECEIPT_PRIVATE_KEY"] = base64.b64encode(_gate_priv_b).decode("utf-8")
os.environ["GATE_RECEIPT_PUBLIC_KEY"] = base64.b64encode(_gate_pub_b).decode("utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import db as gate_db  # noqa: E402
import officer_attest as oa  # noqa: E402
import app as gate_app  # noqa: E402


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("utf-8")


def _officer_pair():
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return priv, _b64(pub)


def _sign(priv: Ed25519PrivateKey, receipt_hash: str, liveness=None) -> str:
    payload = oa.attest_payload(receipt_hash, liveness)
    msg = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return _b64(priv.sign(msg))


HASH = "a" * 64
DIGEST = hashlib.sha256(b"assertion").hexdigest()


class OfficerAttestLogicTests(unittest.TestCase):
    def setUp(self):
        if os.path.exists(os.environ["GATE_DB_PATH"]):
            os.remove(os.environ["GATE_DB_PATH"])
        gate_db.init_db()

    def test_officer_key_verifies(self):
        priv, pub = _officer_pair()
        sig = _sign(priv, HASH)
        self.assertTrue(
            oa.verify_officer_signature(
                receipt_hash=HASH, public_key_b64=pub, signature_b64=sig
            )
        )

    def test_gate_receipt_key_is_refused(self):
        sig = _sign(_gate_priv, HASH)
        pub = os.environ["GATE_RECEIPT_PUBLIC_KEY"]
        self.assertTrue(oa.is_gate_receipt_key(pub))
        body, status = oa.accept(
            {"receipt_hash": HASH, "public_key_b64": pub, "signature_b64": sig}
        )
        self.assertEqual(status, 400)
        self.assertFalse(body["ok"])
        self.assertIn("cannot be Gate", body["error"])

    def test_bad_signature_rejected(self):
        _, pub = _officer_pair()
        other, _ = _officer_pair()
        sig = _sign(other, HASH)
        body, status = oa.accept(
            {"receipt_hash": HASH, "public_key_b64": pub, "signature_b64": sig}
        )
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "signature_invalid")

    def test_liveness_digest_bound_but_does_not_prove_human(self):
        priv, pub = _officer_pair()
        live = {"kind": "webauthn", "digest": DIGEST}
        sig = _sign(priv, HASH, live)
        body, status = oa.accept(
            {
                "receipt_hash": HASH,
                "public_key_b64": pub,
                "signature_b64": sig,
                "liveness": live,
            }
        )
        self.assertEqual(status, 200)
        self.assertTrue(body["ok"])
        self.assertFalse(body["attest"]["liveness_proves_human"])
        self.assertFalse(body["attest"]["gate_custodies_officer_key"])
        self.assertEqual(body["attest"]["liveness"]["kind"], "webauthn")
        self.assertIsNone(body["attest"]["rekor"])

    def test_liveness_without_digest_rejected(self):
        priv, pub = _officer_pair()
        sig = _sign(priv, HASH)
        body, status = oa.accept(
            {
                "receipt_hash": HASH,
                "public_key_b64": pub,
                "signature_b64": sig,
                "liveness": {"kind": "totp"},
            }
        )
        self.assertEqual(status, 400)
        self.assertIn("digest", body["error"])

    def test_rekor_optional_and_mocked(self):
        priv, pub = _officer_pair()
        sig = _sign(priv, HASH)

        class _Resp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return json.dumps({"rek-uuid-1": {"body": "x"}}).encode("utf-8")

        with mock.patch.dict(os.environ, {"GATE_REKOR_URL": "https://rekor.test"}):
            with mock.patch("officer_attest.urllib.request.urlopen", return_value=_Resp()):
                body, status = oa.accept(
                    {"receipt_hash": HASH, "public_key_b64": pub, "signature_b64": sig}
                )
        self.assertEqual(status, 200)
        self.assertEqual(body["attest"]["rekor"]["uuid"], "rek-uuid-1")


class OfficerAttestFlaskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        gate_app.GATE_DEV_MODE = True
        gate_app.app.config["TESTING"] = True
        cls.client = gate_app.app.test_client()
        gate_db.init_db()

    def test_well_known_spec(self):
        r = self.client.get("/.well-known/officer-attest.json")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["spec"], "gate-officer-attest-v1")
        self.assertTrue(data["rekor_default_off"])
        self.assertIn("Gate-held officer private key", " ".join(data["not"]))
        self.assertIn("/v1/restraint/officer-attest", data["post"])

    def test_post_get_roundtrip_no_private_key(self):
        priv, pub = _officer_pair()
        sig = _sign(priv, HASH)
        r = self.client.post(
            "/v1/restraint/officer-attest",
            json={
                "receipt_hash": HASH,
                "public_key_b64": pub,
                "signature_b64": sig,
            },
        )
        self.assertEqual(r.status_code, 200)
        blob = r.get_data(as_text=True)
        self.assertNotIn("private", blob.lower())
        got = self.client.get(f"/v1/restraint/officer-attest?receipt_hash={HASH}")
        self.assertEqual(got.status_code, 200)
        self.assertEqual(got.get_json()["attest"]["receipt_hash"], HASH)
        self.assertTrue(got.get_json()["attest"]["officer_key_fingerprint"])

    def test_listings_and_restraint_point_here(self):
        listings = self.client.get("/.well-known/listings.json").get_json()
        self.assertIn("officer_attest", listings["restraint"])
        nos = self.client.get("/.well-known/restraint.json").get_json()
        self.assertTrue(nos["officer_attest"].endswith("/.well-known/officer-attest.json"))
        commit = self.client.get("/.well-known/commit-auth.json").get_json()
        self.assertIn("officer_attest", commit)
        pack = self.client.get("/bind-room/officer-pack.json").get_json()
        self.assertIn("officer_attest", pack["cta"])


if __name__ == "__main__":
    unittest.main()
