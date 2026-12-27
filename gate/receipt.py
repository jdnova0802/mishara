"""
Evidence custody — signed, content-addressed receipts.

Goal (smallest useful version):
- Each bind event gets a canonical receipt JSON.
- receipt_hash = sha256(canonical_receipt_json)
- receipt_signature = Ed25519 signature over receipt_hash
- Bind events are chained via prev_receipt_hash (simple append-only chain).

Third-party verification:
- fetch receipt by event_id
- verify signature using public key (Gate publishes key via the receipt payload)
- verify chaining by following prev_receipt_hash to older receipts

No PII is included: only fuse_id, job_id, decision, acted, verify_url,
and receipt timestamp + upstream hop state if present.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Any


def _b64decode_raw(s: str | None) -> bytes | None:
    if not s:
        return None
    s = s.strip()
    if not s:
        return None
    # Accept both standard and URL-safe base64.
    s = s.replace("-", "+").replace("_", "/")
    pad = "=" * (-len(s) % 4)
    try:
        return base64.b64decode(s + pad, validate=False)
    except Exception:
        return None


def _b64encode_raw(b: bytes) -> str:
    return base64.b64encode(b).decode("utf-8")


def _canonical_json(obj: Any) -> str:
    # JSON canonicalization: stable key order + no whitespace.
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_receipt_hash(canonical_receipt_json: str) -> str:
    return hashlib.sha256(canonical_receipt_json.encode("utf-8")).hexdigest()


def canonical_dumps(obj: Any) -> str:
    """Bytes the signature covers: sorted keys, no whitespace."""
    return _canonical_json(obj)


def _ed25519_signing_key():
    # Env vars:
    #   - GATE_RECEIPT_PRIVATE_KEY: base64(raw 32-byte Ed25519 private key)
    #   - GATE_RECEIPT_PUBLIC_KEY:  base64(raw 32-byte Ed25519 public key)
    #
    # If keys are missing, signing is disabled (hashes still work).
    priv_b = _b64decode_raw(os.getenv("GATE_RECEIPT_PRIVATE_KEY"))
    if not priv_b:
        return None
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    try:
        return Ed25519PrivateKey.from_private_bytes(priv_b)
    except Exception:
        return None


def _ed25519_public_key_bytes() -> bytes | None:
    # Prefer env public key; fall back to deriving it from private if possible.
    pub_b = _b64decode_raw(os.getenv("GATE_RECEIPT_PUBLIC_KEY"))
    if pub_b:
        return pub_b
    key = _ed25519_signing_key()
    if not key:
        return None
    try:
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

        return key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    except Exception:
        return None


def _ed25519_demo_signing_key():
    """Separate signing key for demo/dogfood receipts.

    Env vars:
      - GATE_RECEIPT_DEMO_PRIVATE_KEY: base64(raw 32-byte Ed25519 private key)
      - GATE_RECEIPT_DEMO_PUBLIC_KEY:  base64(raw 32-byte Ed25519 public key)

    When unset, callers fall back to the production key (demo receipts stay marked
    via the demo=true flag). When set, demo receipts are signed by a key the live
    money rails do not trust, so a self-minted demo receipt can never action a live
    rail even if the demo flag were stripped."""
    priv_b = _b64decode_raw(os.getenv("GATE_RECEIPT_DEMO_PRIVATE_KEY"))
    if not priv_b:
        return None
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    try:
        return Ed25519PrivateKey.from_private_bytes(priv_b)
    except Exception:
        return None


def _ed25519_demo_public_key_bytes() -> bytes | None:
    pub_b = _b64decode_raw(os.getenv("GATE_RECEIPT_DEMO_PUBLIC_KEY"))
    if pub_b:
        return pub_b
    key = _ed25519_demo_signing_key()
    if not key:
        return None
    try:
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

        return key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    except Exception:
        return None


def demo_signing_configured() -> bool:
    return _ed25519_demo_signing_key() is not None


def receipt_public_key_fingerprint() -> str | None:
    pub_b = _ed25519_public_key_bytes()
    if not pub_b:
        return None
    return hashlib.sha256(pub_b).hexdigest()[:16]


def demo_public_key_fingerprint() -> str | None:
    pub_b = _ed25519_demo_public_key_bytes()
    if not pub_b:
        return None
    return hashlib.sha256(pub_b).hexdigest()[:16]


def sign_receipt_hash(receipt_hash_hex: str) -> str | None:
    key = _ed25519_signing_key()
    if not key:
        return None
    # Sign bytes of the receipt hash (hex string).
    sig = key.sign(receipt_hash_hex.encode("utf-8"))
    return _b64encode_raw(sig)


def verify_receipt_signature_with_public(
    *,
    receipt_hash: str,
    signature_b64: str | None,
    public_key_b64: str | None,
) -> bool:
    if not receipt_hash or not signature_b64 or not public_key_b64:
        return False
    pub_b = _b64decode_raw(public_key_b64)
    sig_b = _b64decode_raw(signature_b64)
    if not pub_b or not sig_b:
        return False
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

        Ed25519PublicKey.from_public_bytes(pub_b).verify(
            sig_b, receipt_hash.encode("utf-8")
        )
        return True
    except Exception:
        return False


def verify_receipt_signature(*, receipt_hash: str, signature_b64: str | None) -> bool:
    """True when Ed25519 signature over receipt_hash verifies with published key."""
    if not receipt_hash or not signature_b64:
        return False
    pub = public_key_b64()
    if pub and verify_receipt_signature_with_public(
        receipt_hash=receipt_hash, signature_b64=signature_b64, public_key_b64=pub
    ):
        return True
    try:
        from gate import key_rotation as key_rotation_mod
    except ImportError:
        try:
            import key_rotation as key_rotation_mod
        except ImportError:
            return False
    for extra in key_rotation_mod.verifier_public_keys():
        if extra == pub:
            continue
        if verify_receipt_signature_with_public(
            receipt_hash=receipt_hash, signature_b64=signature_b64, public_key_b64=extra
        ):
            return True
    return False


def public_key_b64() -> str | None:
    pub_b = _ed25519_public_key_bytes()
    if not pub_b:
        return None
    return _b64encode_raw(pub_b)


def hash_payload(obj: Any) -> str:
    try:
        from gate import jcs as jcs_mod
    except ImportError:
        import jcs as jcs_mod
    return hashlib.sha256(jcs_mod.dumps(obj).encode("utf-8")).hexdigest()


def _live_merkle_root() -> str:
    try:
        from gate import db as db_mod
        from gate import evidence_log as evidence_log_mod
    except ImportError:
        import db as db_mod
        import evidence_log as evidence_log_mod
    try:
        rows = db_mod.list_bind_events_chronological(limit=10000)
        return evidence_log_mod.merkle_root(evidence_log_mod.log_from_rows(rows))
    except Exception:
        return evidence_log_mod.merkle_root([])


def _policy_version_hash() -> str:
    try:
        from gate import policy_transcript as policy_transcript_mod
    except ImportError:
        import policy_transcript as policy_transcript_mod
    return policy_transcript_mod.policy_hash()


def receipt_claims(hop: dict | None) -> dict[str, str]:
    """environment / tenant_id / audience on the signed body when present."""
    hop = hop if isinstance(hop, dict) else {}
    env_name = str(hop.get("environment") or os.getenv("GATE_ENVIRONMENT") or "").strip()
    tenant = str(hop.get("tenant_id") or os.getenv("GATE_TENANT_ID") or "").strip()
    audience = str(hop.get("audience") or os.getenv("GATE_AUDIENCE") or "").strip()
    out: dict[str, str] = {}
    if env_name:
        out["environment"] = env_name
    if tenant:
        out["tenant_id"] = tenant
    if audience:
        out["audience"] = audience
    return out


def bind_decision_sign(hop: dict | None) -> dict[str, str | None]:
    """Three hashes signed together on the decision receipt."""
    hop = hop if isinstance(hop, dict) else {}
    existing = hop.get("decision_sign") if isinstance(hop.get("decision_sign"), dict) else {}
    stripe_h = (existing.get("stripe_payload_hash") or hop.get("stripe_payload_hash") or "").strip() or None
    if not stripe_h and hop.get("stripe_payload") is not None:
        stripe_h = hash_payload(hop.get("stripe_payload"))
    policy_h = (existing.get("policy_version_hash") or hop.get("policy_version_hash") or "").strip() or _policy_version_hash()
    merkle_h = (existing.get("merkle_root") or hop.get("merkle_root") or "").strip() or _live_merkle_root()
    return {
        "stripe_payload_hash": stripe_h,
        "policy_version_hash": policy_h,
        "merkle_root": merkle_h,
    }


def build_canonical_receipt(
    *,
    event_id: str,
    fuse_id: str,
    job_id: str | None,
    decision: str,
    acted: bool | None,
    verify_url: str | None,
    created_at: str,
    hop: dict | None = None,
    prev_receipt_hash: str | None = None,
) -> dict:
    hop = hop if isinstance(hop, dict) else {}
    body = {
        "spec": "gate-receipt-v1",
        "id": event_id,
        "prev_receipt_hash": prev_receipt_hash,
        "fuse_id": fuse_id,
        "job_id": job_id,
        "decision": decision,
        "acted": acted,
        "verify_url": verify_url,
        "state": hop.get("state"),
        "halt": hop.get("halt"),
        "verdict": hop.get("verdict"),
        "created_at": created_at,
        "time_is_utc": True,
        "created_at_format": "iso-8601",
        "gate": "Nisaba LLC",
    }
    sign = hop.get("decision_sign") if isinstance(hop.get("decision_sign"), dict) else None
    if sign:
        body["stripe_payload_hash"] = sign.get("stripe_payload_hash")
        body["policy_version_hash"] = sign.get("policy_version_hash")
        body["merkle_root"] = sign.get("merkle_root")
    claims = receipt_claims(hop)
    if claims:
        body["claims"] = claims
    clock = hop.get("clock")
    if isinstance(clock, dict) and clock.get("spec") == "gate-clock-v1":
        body["clock"] = clock
    return body


def signing_required() -> bool:
    """Outside GATE_DEV_MODE, unsigned receipts are a halt — not evidence custody."""
    return os.getenv("GATE_DEV_MODE", "").strip().lower() not in ("1", "true", "yes", "on")


def issue_receipt(
    *,
    event_id: str,
    fuse_id: str,
    job_id: str | None,
    decision: str,
    acted: bool | None,
    verify_url: str | None,
    created_at: str,
    hop: dict | None,
    prev_receipt_hash: str | None,
) -> dict:
    """
    Returns:
      {
        "receipt_hash": <sha256 hex>,
        "receipt_signature": <base64> | None,
        "receipt_public_key_fingerprint": <hex str> | None,
        "prev_receipt_hash": ...
        "canonical_receipt_json": <string>,
        "unsigned_halt": True  # when signing required and keys missing
      }
    """
    hop = hop if isinstance(hop, dict) else {}
    hop["decision_sign"] = bind_decision_sign(hop)
    claims = receipt_claims(hop)
    if claims:
        hop["claims"] = claims
    canonical = build_canonical_receipt(
        event_id=event_id,
        fuse_id=fuse_id,
        job_id=job_id,
        decision=decision,
        acted=acted,
        verify_url=verify_url,
        created_at=created_at,
        hop=hop,
        prev_receipt_hash=prev_receipt_hash,
    )
    canonical_json = _canonical_json(canonical)
    receipt_hash = compute_receipt_hash(canonical_json)
    sig = sign_receipt_hash(receipt_hash)
    out = {
        "receipt_hash": receipt_hash,
        "receipt_signature": sig,
        "receipt_public_key_fingerprint": receipt_public_key_fingerprint(),
        "prev_receipt_hash": prev_receipt_hash,
        "canonical_receipt_json": canonical_json,
    }
    try:
        from gate import signature_audit as signature_audit_mod
    except ImportError:
        import signature_audit as signature_audit_mod
    ml_sig = signature_audit_mod.sign_ml_dsa(receipt_hash.encode("utf-8"))
    if ml_sig:
        out["receipt_signature_ml_dsa"] = ml_sig
    if signing_required() and not sig:
        out["unsigned_halt"] = True
    return out



def receipt_to_public_payload(
    *,
    receipt_row: dict,
    canonical_receipt_json: str | None = None,
    public_url: str | None = None,
    lineage_rows: list | None = None,
) -> dict:
    # Gate does not publish full hop; only the canonical receipt fields are used.
    # canonical_receipt_json may be supplied if you want the client to recompute the hash.
    payload = {
        "spec": "gate-receipt-payload-v1",
        "event_id": receipt_row.get("id"),
        "receipt_hash": receipt_row.get("receipt_hash"),
        "prev_receipt_hash": receipt_row.get("prev_receipt_hash"),
        "receipt_signature": receipt_row.get("receipt_signature"),
        "receipt_public_key_fingerprint": receipt_row.get("receipt_public_key_fingerprint"),
        "created_at": receipt_row.get("created_at"),
        "fuse_id": receipt_row.get("fuse_id"),
        "job_id": receipt_row.get("job_id"),
        "decision": receipt_row.get("decision"),
        "acted": bool(receipt_row["acted"]) if receipt_row.get("acted") is not None else None,
        "verify_url": receipt_row.get("verify_url"),
        # Include state hints without PII.
        "state": None,
        "halt": None,
        "verdict": None,
    }
    try:
        hop = receipt_row.get("hop") if isinstance(receipt_row.get("hop"), dict) else None
        if hop is None:
            hop_json = receipt_row.get("hop_json")
            if hop_json:
                hop = json.loads(hop_json)
        if hop:
            payload["state"] = hop.get("state")
            payload["halt"] = hop.get("halt")
            payload["verdict"] = hop.get("verdict")
            # Rebuild canonical receipt object for client-side recompute.
            canonical_obj = build_canonical_receipt(
                event_id=receipt_row.get("id"),
                fuse_id=receipt_row.get("fuse_id"),
                job_id=receipt_row.get("job_id"),
                decision=receipt_row.get("decision"),
                acted=receipt_row.get("acted"),
                verify_url=receipt_row.get("verify_url"),
                created_at=receipt_row.get("created_at"),
                hop=hop,
                prev_receipt_hash=receipt_row.get("prev_receipt_hash"),
            )
            payload["canonical_receipt"] = canonical_obj
    except Exception:
        pass

    # If we couldn't parse hop_json (or it was missing), still include a
    # canonical receipt object derived from the already-stored fields.
    if "canonical_receipt" not in payload:
        try:
            canonical_obj = build_canonical_receipt(
                event_id=receipt_row.get("id"),
                fuse_id=receipt_row.get("fuse_id"),
                job_id=receipt_row.get("job_id"),
                decision=receipt_row.get("decision"),
                acted=receipt_row.get("acted"),
                verify_url=receipt_row.get("verify_url"),
                created_at=receipt_row.get("created_at"),
                hop={},
                prev_receipt_hash=receipt_row.get("prev_receipt_hash"),
            )
            payload["canonical_receipt"] = canonical_obj
        except Exception:
            pass

    if canonical_receipt_json:
        payload["canonical_receipt_json"] = canonical_receipt_json
    ml_sig = receipt_row.get("receipt_signature_ml_dsa")
    if ml_sig:
        payload["receipt_signature_ml_dsa"] = ml_sig

    try:
        from gate import counterfactual as counterfactual_mod
    except ImportError:
        import counterfactual as counterfactual_mod

    payload = counterfactual_mod.attach_to_receipt_payload(payload, receipt_row)
    if public_url:
        try:
            from gate import inhabitant as inhabitant_mod
        except ImportError:
            import inhabitant as inhabitant_mod
        payload = inhabitant_mod.attach_to_receipt_payload(payload, receipt_row, public_url)
    payload["dfir"] = dfir_envelope(receipt_row, payload)
    try:
        from gate import v1 as v1_mod
    except ImportError:
        import v1 as v1_mod
    payload["finality"] = v1_mod.for_receipt(receipt_row)
    try:
        from gate import challenge as challenge_mod
    except ImportError:
        import challenge as challenge_mod
    payload["challenge"] = challenge_mod.attach_to_receipt(receipt_row)
    try:
        from gate import standing as standing_mod
    except ImportError:
        import standing as standing_mod
    payload["standing"] = standing_mod.attach(receipt_row, lineage_rows or [receipt_row])
    payload["responsible_identity"] = payload["standing"]["responsible_identity"]
    return payload


def _reason_dateline(receipt_row: dict, reason_text: str | None) -> str:
    """Item 90 — wire-copy dateline on public reason text. Does not rewrite reason_text."""
    try:
        from gate import wire as wire_mod
    except ImportError:
        import wire as wire_mod

    hop = receipt_row.get("hop") if isinstance(receipt_row.get("hop"), dict) else {}
    state = str(hop.get("state") or hop.get("jurisdiction") or "").strip()
    place = state.upper() if state else "NEW YORK"
    source = "Gate"
    when = receipt_row.get("created_at")
    return wire_mod.dateline(jurisdiction=place, source=source, when=when, text=reason_text or "")


def dfir_envelope(receipt_row: dict, payload: dict) -> dict:
    """Items 69–73 as labeled fields on the *public* payload, not the signed body."""
    try:
        from gate import dfir as dfir_mod
    except ImportError:
        import dfir as dfir_mod

    reason = None
    if isinstance(receipt_row.get("hop"), dict):
        reason = receipt_row["hop"].get("reason") or receipt_row["hop"].get("epoch_reason")
    classified = dfir_mod.classify_reason(reason)
    public_url = ""
    if isinstance(payload, dict):
        public_url = str(payload.get("public_url") or payload.get("verify_url") or "")
    anchor = dfir_mod.durable_anchor(receipt_row, public_url)
    return {
        "spec": dfir_mod.SPEC,
        "event_id": receipt_row.get("id"),
        "agent_key_id": receipt_row.get("receipt_public_key_fingerprint"),
        "payload_hash_sha256": receipt_row.get("receipt_hash"),
        "capture_mode": "gate_bind_event",
        "engine_build_hash": os.getenv("RENDER_GIT_COMMIT") or os.getenv("GATE_ENGINE_BUILD_HASH"),
        "payload_format": "gate-receipt-payload-v1",
        "chain_of_handlers": dfir_mod.chain_of_handlers(receipt_row),
        "reason_code": classified["reason_code"],
        "reason_text": classified["reason_text"],
        "reason_dateline": _reason_dateline(receipt_row, classified["reason_text"]),
        "reason_raw": classified["raw"],
        "ledger_position": anchor["ledger_position"],
        "durable_anchor": anchor,
        "in_signed_canonical": False,
    }

