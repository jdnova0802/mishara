"""Reconcile captures / reversals / refunds against the rolling 24h cap."""
from __future__ import annotations

import sqlite3
from typing import Any

try:
    from gate import db as db_mod
except ImportError:
    import db as db_mod

SPEC = "gate-issuing-settle-v1"
UPDATED = "issuing_authorization.updated"
TXN_CREATED = "issuing_transaction.created"


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS issuing_settlements (
            id TEXT NOT NULL PRIMARY KEY,
            authorization_id TEXT,
            kind TEXT NOT NULL,
            amount REAL NOT NULL,
            currency TEXT,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_issuing_settle_auth
            ON issuing_settlements(authorization_id);
        """
    )
    cols = {str(r[1]) for r in conn.execute("PRAGMA table_info(issuing_settlements)").fetchall()}
    if "currency" not in cols:
        conn.execute("ALTER TABLE issuing_settlements ADD COLUMN currency TEXT")


def _amount(obj: dict[str, Any]) -> float:
    """Billing-currency amount. Never merchant_amount."""
    try:
        from gate import issuing_fx as issuing_fx_mod
    except ImportError:
        issuing_fx_mod = None
    if issuing_fx_mod is not None:
        return abs(issuing_fx_mod.billing_cents(obj)) / 100.0
    cents = obj.get("amount")
    try:
        n = int(cents)
    except (TypeError, ValueError):
        return 0.0
    return abs(n) / 100.0


def _currency(obj: dict[str, Any]) -> str:
    try:
        from gate import issuing_fx as issuing_fx_mod
    except ImportError:
        issuing_fx_mod = None
    if issuing_fx_mod is not None:
        return issuing_fx_mod.billing_currency(obj)
    return str(obj.get("currency") or "USD").strip().upper() or "USD"


def apply_event(*, etype: str, obj: dict[str, Any], event_id: str = "") -> dict[str, Any]:
    body = obj if isinstance(obj, dict) else {}
    etype = (etype or "").strip()
    kind = None
    auth_id = ""
    amount = _amount(body)
    currency = _currency(body)
    if etype == UPDATED:
        auth_id = str(body.get("id") or "").strip()
        status = str(body.get("status") or "").lower()
        if status in ("reversed", "expired"):
            kind = "reversal"
        elif status in ("closed",):
            kind = "capture"
        else:
            kind = "update"
    elif etype == TXN_CREATED:
        auth_id = str(
            (body.get("authorization") or "")
            if isinstance(body.get("authorization"), str)
            else (body.get("authorization") or {}).get("id")
            or body.get("authorization_id")
            or ""
        ).strip()
        t = str(body.get("type") or "").lower()
        if t in ("capture",):
            kind = "capture"
        elif t in ("refund",):
            kind = "refund"
        elif "reversal" in t:
            kind = "reversal"
        else:
            kind = t or "transaction"
    if not kind:
        return {"spec": SPEC, "ok": False, "ignored": etype}
    row_id = (event_id or str(body.get("id") or "")).strip()
    if not row_id:
        return {"spec": SPEC, "ok": False, "error": "id_required"}
    with db_mod.db() as conn:
        ensure_schema(conn)
        conn.execute(
            """INSERT OR REPLACE INTO issuing_settlements
               (id, authorization_id, kind, amount, currency, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (row_id, auth_id or None, kind, amount, currency, db_mod.utc_now()),
        )
    return {
        "spec": SPEC,
        "ok": True,
        "id": row_id,
        "authorization_id": auth_id or None,
        "kind": kind,
        "amount": amount,
        "currency": currency,
    }


def adjustment(authorization_id: str) -> float:
    """Net vs original GO: captures replace, refunds/reversals subtract."""
    auth_id = (authorization_id or "").strip()
    if not auth_id:
        return 0.0
    with db_mod.db() as conn:
        ensure_schema(conn)
        rows = conn.execute(
            "SELECT kind, amount FROM issuing_settlements WHERE authorization_id = ?",
            (auth_id,),
        ).fetchall()
    cap = None
    refund = 0.0
    reversed_all = False
    for row in rows:
        kind = str(row["kind"] or "")
        amt = float(row["amount"] or 0)
        if kind == "capture":
            cap = amt if cap is None else cap + amt
        elif kind in ("refund", "reversal"):
            refund += amt
            if kind == "reversal":
                reversed_all = True
    if reversed_all and cap is None:
        return -1.0
    if cap is None and refund == 0:
        return 0.0
    if cap is not None:
        return cap - refund
    return -refund
