"""Pre-signed snapshot for the Issuing webhook. Not graph, not OSINT.

The realtime path reads this snapshot only. link-graph, anomaly, and OSINT
are forbidden while GATE_ISSUING_WEBHOOK_ACTIVE=1.
"""
from __future__ import annotations

import hashlib
import os
from contextlib import contextmanager
from typing import Any, Iterator

try:
    from gate import policy_transcript as policy_transcript_mod
    from gate import receipt as receipt_mod
except ImportError:
    import policy_transcript as policy_transcript_mod
    import receipt as receipt_mod

SPEC = "gate-issuing-snapshot-v1"
WEBHOOK_FLAG = "GATE_ISSUING_WEBHOOK_ACTIVE"
_CACHE: dict[str, Any] = {"snap": None, "at": 0.0}
FORBIDDEN = (
    "link_graph",
    "anomaly_detection",
    "osint",
    "case_file.add_osint",
    "case_file.list_osint",
)


def _canonical(obj: Any) -> str:
    try:
        from gate import jcs as jcs_mod
    except ImportError:
        import jcs as jcs_mod
    return jcs_mod.dumps(obj)


def hash_stripe_payload(auth: Any) -> str:
    body = auth if isinstance(auth, dict) else {}
    safe = {
        "id": body.get("id"),
        "amount": body.get("amount"),
        "currency": body.get("currency"),
        "merchant_data": body.get("merchant_data"),
        "pending_request": body.get("pending_request"),
        "status": body.get("status"),
    }
    return hashlib.sha256(_canonical(safe).encode("utf-8")).hexdigest()


def build() -> dict[str, Any]:
    policy = policy_transcript_mod.policy_hash()
    core = {
        "spec": SPEC,
        "policy_version_hash": policy,
        "reads": "pre_signed_snapshot",
        "forbids": list(FORBIDDEN),
    }
    digest = hashlib.sha256(_canonical(core).encode("utf-8")).hexdigest()
    sig = receipt_mod.sign_receipt_hash(digest)
    return {
        **core,
        "snapshot_hash": digest,
        "snapshot_signature": sig,
        "ok": bool(sig) and receipt_mod.verify_receipt_signature(
            receipt_hash=digest, signature_b64=sig
        ),
        "plain": "Issuing webhook reads this snapshot. It must not call link-graph, anomaly, or OSINT.",
    }


def invalidate() -> None:
    """Card/cardholder updates must not wait for the next scheduled rebuild."""
    _CACHE["snap"] = None
    _CACHE["at"] = 0.0


def require_signed() -> dict[str, Any]:
    import time

    now = time.monotonic()
    cached = _CACHE.get("snap")
    if isinstance(cached, dict) and now - float(_CACHE.get("at") or 0) < 30:
        return cached
    snap = build()
    if not snap.get("ok"):
        snap["ok"] = False
        snap["error"] = "snapshot_unsigned"
    else:
        _CACHE["snap"] = snap
        _CACHE["at"] = now
    return snap


def refuse_if_webhook(name: str) -> None:
    if os.getenv(WEBHOOK_FLAG) == "1":
        raise RuntimeError(
            f"issuing webhook is snapshot-only; must not call {name}"
        )


@contextmanager
def webhook_guard() -> Iterator[None]:
    prev = os.environ.get(WEBHOOK_FLAG)
    os.environ[WEBHOOK_FLAG] = "1"
    try:
        yield
    finally:
        if prev is None:
            os.environ.pop(WEBHOOK_FLAG, None)
        else:
            os.environ[WEBHOOK_FLAG] = prev
