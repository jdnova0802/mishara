"""Officer-held restraint attest — Gate verifies, does not custody the key.

The physician / compliance officer signs receipt_hash with their own Ed25519
key. Gate never stores a private key for them. Optional liveness is a digest
they bind into the signed payload (WebAuthn or TOTP assertion hash) — Gate
does not run TOTP against a shared secret. Optional Rekor inclusion is off
unless GATE_REKOR_URL is set.
"""
from __future__ import annotations

import hashlib
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

try:
    from gate import receipt as receipt_mod
except ImportError:
    import receipt as receipt_mod

try:
    from gate import db
except ImportError:
    import db

SPEC = "gate-officer-attest-v1"
LIVENESS_KINDS = frozenset({"webauthn", "totp"})
DEFAULT_REKOR = "https://rekor.sigstore.dev"


def _canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def attest_payload(receipt_hash: str, liveness: dict | None) -> dict:
    body: dict[str, Any] = {"receipt_hash": (receipt_hash or "").strip().lower()}
    if liveness:
        body["liveness"] = {
            "kind": str(liveness.get("kind") or "").strip().lower(),
            "digest": str(liveness.get("digest") or "").strip().lower(),
        }
    else:
        body["liveness"] = None
    return body


def officer_key_fingerprint(public_key_b64: str) -> str | None:
    raw = receipt_mod._b64decode_raw(public_key_b64)
    if not raw:
        return None
    return hashlib.sha256(raw).hexdigest()[:16]


def is_gate_receipt_key(public_key_b64: str) -> bool:
    """Refuse Gate's own receipt key as an 'officer' key."""
    theirs = officer_key_fingerprint(public_key_b64)
    ours = receipt_mod.receipt_public_key_fingerprint()
    demo = receipt_mod.demo_public_key_fingerprint()
    if not theirs:
        return False
    return theirs in {ours, demo} - {None}


def _valid_liveness(liveness: dict | None) -> tuple[dict | None, str | None]:
    if not liveness:
        return None, None
    if not isinstance(liveness, dict):
        return None, "liveness must be an object or omitted"
    kind = str(liveness.get("kind") or "").strip().lower()
    digest = str(liveness.get("digest") or "").strip().lower()
    if kind not in LIVENESS_KINDS:
        return None, "liveness.kind must be webauthn or totp"
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        return None, "liveness.digest must be sha256 hex"
    return {"kind": kind, "digest": digest}, None


def verify_officer_signature(
    *,
    receipt_hash: str,
    public_key_b64: str,
    signature_b64: str,
    liveness: dict | None = None,
) -> bool:
    live, err = _valid_liveness(liveness)
    if err:
        return False
    payload = attest_payload(receipt_hash, live)
    msg = _canonical(payload).encode("utf-8")
    pub_b = receipt_mod._b64decode_raw(public_key_b64)
    sig_b = receipt_mod._b64decode_raw(signature_b64)
    if not pub_b or not sig_b or not (receipt_hash or "").strip():
        return False
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

        Ed25519PublicKey.from_public_bytes(pub_b).verify(sig_b, msg)
        return True
    except Exception:
        return False


def rekor_enabled() -> bool:
    url = (os.getenv("GATE_REKOR_URL") or "").strip()
    return bool(url)


def rekor_url() -> str:
    return (os.getenv("GATE_REKOR_URL") or "").strip().rstrip("/") or DEFAULT_REKOR


def submit_rekor(payload_canonical: str, public_key_b64: str, signature_b64: str) -> dict | None:
    """Hashedrekord of the attest payload. No-op unless GATE_REKOR_URL is set."""
    if not rekor_enabled():
        return None
    digest = hashlib.sha256(payload_canonical.encode("utf-8")).hexdigest()
    pub_b = receipt_mod._b64decode_raw(public_key_b64)
    pem_b64 = public_key_b64
    if pub_b:
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

            pem = Ed25519PublicKey.from_public_bytes(pub_b).public_bytes(
                Encoding.PEM, PublicFormat.SubjectPublicKeyInfo
            )
            pem_b64 = receipt_mod._b64encode_raw(pem)
        except Exception:
            pem_b64 = public_key_b64
    body = {
        "apiVersion": "0.0.1",
        "kind": "hashedrekord",
        "spec": {
            "data": {"hash": {"algorithm": "sha256", "value": digest}},
            "signature": {
                "content": signature_b64,
                "publicKey": {"content": pem_b64},
            },
        },
    }
    req = urllib.request.Request(
        f"{rekor_url()}/api/v1/log/entries",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = resp.read().decode("utf-8")
            parsed = json.loads(raw) if raw else {}
            uuid = None
            if isinstance(parsed, dict) and parsed:
                uuid = next(iter(parsed.keys()), None)
            return {"uuid": uuid, "log": rekor_url()}
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return {"error": "rekor_unreachable", "log": rekor_url()}


def accept(body: dict) -> tuple[dict, int]:
    receipt_hash = str(body.get("receipt_hash") or "").strip().lower()
    public_key_b64 = str(body.get("public_key_b64") or "").strip()
    signature_b64 = str(body.get("signature_b64") or "").strip()
    live, live_err = _valid_liveness(body.get("liveness"))
    if live_err:
        return {"ok": False, "error": live_err}, 400
    if not receipt_hash or len(receipt_hash) != 64:
        return {"ok": False, "error": "receipt_hash must be sha256 hex"}, 400
    if is_gate_receipt_key(public_key_b64):
        return {
            "ok": False,
            "error": "officer key cannot be Gate's receipt key — they hold it",
        }, 400
    if not verify_officer_signature(
        receipt_hash=receipt_hash,
        public_key_b64=public_key_b64,
        signature_b64=signature_b64,
        liveness=live,
    ):
        return {"ok": False, "error": "signature_invalid"}, 400
    payload = attest_payload(receipt_hash, live)
    canonical = _canonical(payload)
    fp = officer_key_fingerprint(public_key_b64)
    rekor = submit_rekor(canonical, public_key_b64, signature_b64)
    row = {
        "spec": SPEC,
        "receipt_hash": receipt_hash,
        "officer_key_fingerprint": fp,
        "public_key_b64": public_key_b64,
        "signature_b64": signature_b64,
        "liveness": live,
        "liveness_proves_human": False,
        "liveness_note": (
            "Digest is bound into the signature. Gate does not custody a TOTP "
            "secret and does not prove a body held the authenticator."
        ),
        "gate_custodies_officer_key": False,
        "rekor": rekor,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    db.put_officer_attest(row)
    return {"ok": True, "attest": row}, 200


def get(receipt_hash: str) -> dict | None:
    return db.get_officer_attest((receipt_hash or "").strip().lower())


def spec(public_url: str) -> dict:
    base = (public_url or "").rstrip("/")
    return {
        "spec": SPEC,
        "what": (
            "Credentialed officer signs the receipt hash with a key Gate does not hold. "
            "Optional Rekor inclusion. Optional liveness digest (not hardware presence)."
        ),
        "not": [
            "Gate-held officer private key",
            "TPM / enclave proof a human was physically present",
            "TOTP verification against a shared secret",
        ],
        "post": f"{base}/v1/restraint/officer-attest",
        "get": f"{base}/v1/restraint/officer-attest",
        "rekor_default_off": True,
        "rekor_env": "GATE_REKOR_URL",
        "liveness_kinds": sorted(LIVENESS_KINDS),
        "key": "Ed25519 raw 32-byte public key, standard or url-safe base64",
        "signed": "canonical JSON {receipt_hash, liveness}",
    }
