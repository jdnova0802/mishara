"""Snapshot diff-lint circuit breaker for the Issuing webhook.

Live issuing snapshot hash must match the last linted pin. Drift opens
the breaker; the webhook fail-closes. Unpinned is not a halt.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from gate import issuing_snapshot as issuing_snapshot_mod
except ImportError:
    import issuing_snapshot as issuing_snapshot_mod

SPEC = "gate-snapshot-lint-v1"


def _iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _path() -> Path:
    return Path(
        os.getenv("GATE_SNAPSHOT_LINT_PATH")
        or Path(__file__).resolve().parent / "anchors" / "issuing_snapshot.json"
    )


def _load_pin() -> dict[str, Any] | None:
    path = _path()
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def record_lint(*, note: str = "") -> dict[str, Any]:
    snap = issuing_snapshot_mod.build()
    rec = {
        "spec": SPEC,
        "snapshot_hash": snap.get("snapshot_hash"),
        "policy_version_hash": snap.get("policy_version_hash"),
        "linted_at": _iso(),
        "note": (note or "").strip()[:400],
        "plain": "Pin recorded. Issuing webhook trips if the live snapshot hash drifts.",
    }
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    return rec


def evaluate() -> dict[str, Any]:
    snap = issuing_snapshot_mod.build()
    live = str(snap.get("snapshot_hash") or "")
    pin = _load_pin()
    if not pin or not pin.get("snapshot_hash"):
        return {
            "spec": SPEC,
            "open": False,
            "status": "unpinned",
            "action": "NONE",
            "live_snapshot_hash": live,
            "pinned_snapshot_hash": None,
            "plain": "No lint pin. Issuing is not halted for snapshot drift.",
        }
    pinned = str(pin.get("snapshot_hash") or "")
    drifted = bool(live) and live != pinned
    return {
        "spec": SPEC,
        "open": drifted,
        "status": "drift" if drifted else "linted",
        "action": "HALT_ISSUING" if drifted else "NONE",
        "live_snapshot_hash": live,
        "pinned_snapshot_hash": pinned,
        "linted_at": pin.get("linted_at"),
        "plain": (
            "Issuing snapshot drifted from the last lint pin — webhook fail-closes."
            if drifted
            else "Issuing snapshot matches the lint pin."
        ),
    }
