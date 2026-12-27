"""Near-cap / injection HOLD → async approval webhook instead of a silent decline."""
from __future__ import annotations

import json
import os
import uuid
from typing import Any

try:
    from gate import db as db_mod
except ImportError:
    import db as db_mod

SPEC = "gate-issuing-stepup-v1"
HOLD_SIGNALS = ("review_threshold", "intent_mismatch", "injection_destination")


def webhook_url() -> str:
    return (os.getenv("GATE_STEPUP_WEBHOOK_URL") or os.getenv("GATE_SLACK_WEBHOOK_URL") or "").strip()


def should_hold(signals: list[Any]) -> bool:
    names = {str(s) for s in (signals or [])}
    return bool(names & set(HOLD_SIGNALS))


def notify(*, auth: dict[str, Any], signals: list[str], snap: dict[str, Any]) -> dict[str, Any]:
    token = uuid.uuid4().hex
    rec = {
        "spec": SPEC,
        "token": token,
        "authorization_id": auth.get("id") if isinstance(auth, dict) else None,
        "signals": list(signals),
        "policy_version_hash": snap.get("policy_version_hash"),
        "created_at": db_mod.utc_now(),
        "status": "pending",
    }
    url = webhook_url()
    if not url:
        return {**rec, "ok": False, "error": "stepup_webhook_unset"}
    try:
        import requests

        requests.post(
            url,
            json={
                "text": (
                    f"Gate step-up: auth {rec['authorization_id']} signals={signals}. "
                    f"Approve token {token}"
                )
            },
            timeout=2,
        )
    except Exception as exc:  # noqa: BLE001
        return {**rec, "ok": False, "error": type(exc).__name__}
    return {**rec, "ok": True}
