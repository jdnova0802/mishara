"""1:1 Issuing leaf per Stripe authorization. Retries do not grow the tree.

Dedupe key is Stripe authorization id, plus Stripe event id when present.
issuing_authorization.created / .updated must not mint a second leaf.
"""
from __future__ import annotations

import os
import sqlite3
from typing import Any

try:
    from gate import db as db_mod
except ImportError:
    import db as db_mod

SPEC = "gate-issuing-dedup-v1"
REQUEST_TYPE = "issuing_authorization.request"
SKIP_TYPES = (
    "issuing_authorization.created",
    "issuing_authorization.updated",
)


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS issuing_leaves (
            authorization_id TEXT NOT NULL PRIMARY KEY,
            stripe_event_id TEXT,
            bind_event_id TEXT NOT NULL,
            approved INTEGER NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE UNIQUE INDEX IF NOT EXISTS idx_issuing_stripe_event
            ON issuing_leaves(stripe_event_id)
            WHERE stripe_event_id IS NOT NULL AND stripe_event_id != '';
        """
    )
    cols = {row[1] for row in conn.execute("PRAGMA table_info(issuing_leaves)").fetchall()}
    for name, decl in (
        ("leaf_index", "INTEGER"),
        ("payload_hash", "TEXT"),
        ("policy_hash", "TEXT"),
        ("reason", "TEXT"),
    ):
        if name not in cols:
            conn.execute(f"ALTER TABLE issuing_leaves ADD COLUMN {name} {decl}")
    conn.execute(
        """CREATE UNIQUE INDEX IF NOT EXISTS idx_issuing_leaf_index
           ON issuing_leaves(leaf_index)
           WHERE leaf_index IS NOT NULL"""
    )


def authorization_id(auth: Any) -> str:
    body = auth if isinstance(auth, dict) else {}
    return str(body.get("id") or "").strip()


def find(*, auth_id: str = "", stripe_event_id: str = "") -> dict[str, Any] | None:
    auth_id = (auth_id or "").strip()
    stripe_event_id = (stripe_event_id or "").strip()
    with db_mod.db() as conn:
        ensure_schema(conn)
        row = None
        if stripe_event_id:
            row = conn.execute(
                "SELECT * FROM issuing_leaves WHERE stripe_event_id = ?",
                (stripe_event_id,),
            ).fetchone()
        if row is None and auth_id:
            row = conn.execute(
                "SELECT * FROM issuing_leaves WHERE authorization_id = ?",
                (auth_id,),
            ).fetchone()
    if not row:
        return None
    item = dict(row)
    item["approved"] = bool(item.get("approved"))
    item["replay"] = True
    item["spec"] = SPEC
    return item


def remember(
    *,
    auth_id: str,
    stripe_event_id: str | None,
    bind_event_id: str,
    approved: bool,
) -> dict[str, Any]:
    auth_id = (auth_id or "").strip()
    if not auth_id:
        return {"ok": False, "error": "authorization_id_required", "spec": SPEC}
    stripe_event_id = (stripe_event_id or "").strip() or None
    with db_mod.db() as conn:
        ensure_schema(conn)
        try:
            conn.execute(
                """INSERT INTO issuing_leaves
                   (authorization_id, stripe_event_id, bind_event_id, approved, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    auth_id,
                    stripe_event_id,
                    bind_event_id,
                    1 if approved else 0,
                    db_mod.utc_now(),
                ),
            )
        except sqlite3.IntegrityError:
            existing = find(auth_id=auth_id, stripe_event_id=stripe_event_id or "")
            if existing:
                return existing
            raise
    return {
        "ok": True,
        "replay": False,
        "spec": SPEC,
        "authorization_id": auth_id,
        "stripe_event_id": stripe_event_id,
        "bind_event_id": bind_event_id,
        "approved": bool(approved),
    }


def skip_event_type(etype: str) -> bool:
    return (etype or "") in SKIP_TYPES


def record_leaf(
    *,
    auth: dict[str, Any],
    stripe_event_id: str | None,
    approved: bool,
    hop: dict[str, Any],
    sign_after_persist: bool = True,
) -> dict[str, Any]:
    """Persist the leaf (payload_hash + policy_hash + monotonic index) first.

    Signing the receipt happens after that SQLite WAL commit when
    sign_after_persist is True. AUTHORIZE must not return before this insert
    has committed.
    """
    auth_id = authorization_id(auth)
    hit = find(auth_id=auth_id, stripe_event_id=stripe_event_id or "")
    if hit:
        return hit
    if not auth_id:
        return {"ok": False, "replay": False, "error": "authorization_id_required", "spec": SPEC}

    import json
    import uuid

    bind_id = str(uuid.uuid4())
    decision = "ALLOW" if approved else "BLOCK"
    created_at = db_mod.utc_now()
    stripe_event_id = (stripe_event_id or "").strip() or None
    if (os.getenv("GATE_ISSUING_FORCE_LOG_FAIL") or "").strip() in ("1", "true"):
        raise RuntimeError("forced_log_fail")
    hop = hop if isinstance(hop, dict) else {}
    hop.setdefault("environment", (os.getenv("GATE_ENVIRONMENT") or "").strip() or None)
    hop.setdefault("tenant_id", (os.getenv("GATE_TENANT_ID") or "").strip() or None)
    hop.setdefault("audience", (os.getenv("GATE_AUDIENCE") or "").strip() or None)
    hop = {k: v for k, v in hop.items() if v is not None}
    payload_hash = str(hop.get("stripe_payload_hash") or "")
    policy_hash = str(hop.get("policy_version_hash") or "")
    reason = str(hop.get("reason") or "")

    try:
        from gate import clock as clock_mod
        from gate import receipt as receipt_mod
    except ImportError:
        import clock as clock_mod
        import receipt as receipt_mod

    hop["decision_sign"] = receipt_mod.bind_decision_sign(hop)

    duplicate = False
    with db_mod.db() as conn:
        ensure_schema(conn)
        conn.execute("PRAGMA synchronous=FULL")
        db_mod.begin_immediate(conn)
        row = conn.execute(
            "SELECT COALESCE(MAX(leaf_index), 0) AS m FROM issuing_leaves"
        ).fetchone()
        leaf_index = int(row["m"] if row else 0) + 1
        try:
            conn.execute(
                """INSERT INTO issuing_leaves
                   (authorization_id, stripe_event_id, bind_event_id, approved, created_at,
                    leaf_index, payload_hash, policy_hash, reason)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    auth_id,
                    stripe_event_id,
                    bind_id,
                    1 if approved else 0,
                    created_at,
                    leaf_index,
                    payload_hash or None,
                    policy_hash or None,
                    reason or None,
                ),
            )
        except sqlite3.IntegrityError:
            duplicate = True
    if duplicate:
        existing = find(auth_id=auth_id, stripe_event_id=stripe_event_id or "")
        return existing or {"ok": False, "replay": True, "spec": SPEC}

    if sign_after_persist:
        with db_mod.db() as conn:
            db_mod.begin_immediate(conn)
            try:
                conn.execute("UPDATE gate_chain_lock SET n = n + 1 WHERE id = 1")
            except sqlite3.OperationalError:
                pass
            prev = conn.execute(
                "SELECT receipt_hash FROM bind_events ORDER BY rowid DESC LIMIT 1"
            ).fetchone()
            prev_receipt_hash = prev["receipt_hash"] if prev and prev["receipt_hash"] else None
            hop = clock_mod.attach(
                hop, started_at=created_at, decision=decision, acted=None
            )
            issued = receipt_mod.issue_receipt(
                event_id=bind_id,
                fuse_id="issuing",
                job_id=None,
                decision=decision,
                acted=None,
                verify_url=None,
                created_at=created_at,
                hop=hop,
                prev_receipt_hash=prev_receipt_hash,
            )
            if issued.get("unsigned_halt"):
                raise RuntimeError(
                    "receipt_unsigned_halt: GATE_RECEIPT_PRIVATE_KEY required outside GATE_DEV_MODE"
                )
            conn.execute(
                """INSERT INTO bind_events
                   (id, account_id, fuse_id, job_id, decision, acted, verify_url, hop_json,
                    prev_receipt_hash, receipt_hash, receipt_signature, receipt_public_key_fingerprint,
                    created_at, charge_id, receipt_signature_ml_dsa)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    bind_id,
                    None,
                    "issuing",
                    None,
                    decision,
                    None,
                    None,
                    json.dumps(hop),
                    prev_receipt_hash,
                    issued.get("receipt_hash"),
                    issued.get("receipt_signature"),
                    issued.get("receipt_public_key_fingerprint"),
                    created_at,
                    None,
                    issued.get("receipt_signature_ml_dsa"),
                ),
            )
    return {
        "ok": True,
        "replay": False,
        "spec": SPEC,
        "authorization_id": auth_id,
        "stripe_event_id": stripe_event_id,
        "bind_event_id": bind_id,
        "approved": bool(approved),
        "leaf_index": leaf_index,
        "payload_hash": payload_hash or None,
        "policy_hash": policy_hash or None,
        "reason": reason or None,
    }
