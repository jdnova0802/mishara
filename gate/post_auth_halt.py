"""DESK flag after a GO already cleared → halt-signal, optional Stripe freeze."""
from __future__ import annotations

import json
import os
from typing import Any

try:
    from gate import db as db_mod
except ImportError:
    import db as db_mod

SPEC = "gate-post-auth-halt-v1"


def record(*, authorization_id: str, case_id: str = "", reason: str = "desk_flag") -> dict[str, Any]:
    auth_id = (authorization_id or "").strip()
    if not auth_id:
        return {"spec": SPEC, "ok": False, "error": "authorization_id_required"}
    rec = {
        "spec": SPEC,
        "authorization_id": auth_id,
        "case_id": (case_id or "").strip() or None,
        "reason": reason,
        "created_at": db_mod.utc_now(),
        "stripe_frozen": False,
    }
    key = (os.getenv("STRIPE_SECRET_KEY") or os.getenv("STRIPE_API_KEY") or "").strip()
    card_id = (os.getenv("GATE_ISSUING_CARD_ID") or "").strip()
    if key and card_id:
        try:
            import stripe

            stripe.api_key = key
            stripe.issuing.Card.modify(card_id, status="inactive")
            rec["stripe_frozen"] = True
        except Exception as exc:  # noqa: BLE001
            rec["stripe_error"] = type(exc).__name__
    path = os.getenv("GATE_HALT_SIGNALS_PATH") or ""
    dest = path or str(__import__("pathlib").Path(__file__).resolve().parent / "data" / "halt_signals.json")
    try:
        from pathlib import Path

        p = Path(dest)
        rows = []
        if p.exists():
            rows = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(rows, list):
            rows = []
        rows.append(rec)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    except (OSError, json.JSONDecodeError, TypeError):
        pass
    return {**rec, "ok": True}
