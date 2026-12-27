"""Cold test-mode baseline so the first Issuing request is not a self-own.

A fresh host used to fail-closed on empty Merkle, unsigned snapshot, and
missing custody attestation. Test/dev bootstrap materializes:

- empty-but-valid RFC 9162 tree (sha256 of the empty-leaf preimage)
- a signed issuing snapshot + lint pin
- a test-mode custody stub (not an HSM, not a ceremony)

Production without GATE_DEV_MODE / GATE_TEST_BOOTSTRAP does not invent keys.
"""
from __future__ import annotations

import os
from typing import Any

SPEC = "gate-issuing-bootstrap-v1"


def test_mode() -> bool:
    """Explicit opt-in. GATE_DEV_MODE alone must not mint keys or pin lint."""
    flag = (os.getenv("GATE_TEST_BOOTSTRAP") or "").strip().lower()
    return flag in ("1", "true", "yes", "on")


def _empty_root() -> str:
    try:
        from gate import evidence_log as evidence_log_mod
    except ImportError:
        import evidence_log as evidence_log_mod
    return evidence_log_mod.merkle_root([])


def _ensure_receipt_keys() -> bool:
    if (os.getenv("GATE_RECEIPT_PRIVATE_KEY") or "").strip():
        return False
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import (
        Encoding,
        NoEncryption,
        PrivateFormat,
        PublicFormat,
    )
    import base64

    priv = Ed25519PrivateKey.generate()
    os.environ["GATE_RECEIPT_PRIVATE_KEY"] = base64.b64encode(
        priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    ).decode("utf-8")
    os.environ["GATE_RECEIPT_PUBLIC_KEY"] = base64.b64encode(
        priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    ).decode("utf-8")
    os.environ.setdefault("GATE_ENVIRONMENT", "test")
    return True


def _pin_snapshot() -> dict[str, Any]:
    try:
        from gate import snapshot_lint as snapshot_lint_mod
    except ImportError:
        import snapshot_lint as snapshot_lint_mod
    rec = snapshot_lint_mod.evaluate()
    if rec.get("status") == "unpinned":
        return snapshot_lint_mod.record_lint(note="test-mode bootstrap pin")
    return rec


def _custody_stub() -> dict[str, Any]:
    try:
        from gate import signing_custody as signing_custody_mod
    except ImportError:
        import signing_custody as signing_custody_mod
    st = signing_custody_mod.status()
    return {
        **st,
        "test_mode": True,
        "stub": True,
        "hsm": False,
        "plain": (
            "Test-mode custody stub. One online Ed25519. "
            "Not an HSM, not a quorum, not production attestation."
        ),
    }


def _policy() -> dict[str, Any]:
    try:
        from gate import policy_transcript as policy_transcript_mod
    except ImportError:
        import policy_transcript as policy_transcript_mod
    digest = policy_transcript_mod.policy_hash()
    return {
        "policy_version_hash": digest,
        "materialized": bool(digest),
    }


def ensure() -> dict[str, Any]:
    if not test_mode():
        return glance()
    minted = _ensure_receipt_keys()
    empty = _empty_root()
    pin = _pin_snapshot()
    custody = _custody_stub()
    policy = _policy()
    return {
        "spec": SPEC,
        "ok": True,
        "test_mode": True,
        "ephemeral_keys": minted,
        "empty_root": empty,
        "tree_size": 0,
        "snapshot_lint": pin.get("status") or pin.get("snapshot_hash"),
        "custody": custody,
        "policy": policy,
        "plain": (
            "Empty-valid Merkle tree, signed snapshot pin, and test custody stub "
            "are materialized. First Issuing request should not fail on those three."
        ),
    }


def glance() -> dict[str, Any]:
    empty = _empty_root()
    try:
        from gate import snapshot_lint as snapshot_lint_mod
        from gate import signing_custody as signing_custody_mod
        from gate import policy_transcript as policy_transcript_mod
    except ImportError:
        import snapshot_lint as snapshot_lint_mod
        import signing_custody as signing_custody_mod
        import policy_transcript as policy_transcript_mod
    return {
        "spec": SPEC,
        "ok": test_mode(),
        "test_mode": test_mode(),
        "empty_root": empty,
        "tree_size": 0,
        "snapshot_lint": snapshot_lint_mod.evaluate().get("status"),
        "custody_configured": bool(signing_custody_mod.status().get("configured")),
        "policy_version_hash": policy_transcript_mod.policy_hash(),
        "plain": (
            "Test bootstrap is on."
            if test_mode()
            else "Production: no ephemeral keys, no invented custody."
        ),
    }
