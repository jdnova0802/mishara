"""DESK case → next policy snapshot, with provenance back to the case id."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

try:
    from gate import db as db_mod
    from gate import policy_transcript as policy_transcript_mod
except ImportError:
    import db as db_mod
    import policy_transcript as policy_transcript_mod

SPEC = "gate-desk-promote-v1"


def _path() -> Path:
    raw = os.getenv("GATE_PENDING_POLICY_PATH")
    if raw:
        return Path(raw)
    return Path(__file__).resolve().parent / "data" / "pending_policy.json"


def promote(*, case_id: str, rule: dict[str, Any] | None = None, note: str = "") -> dict[str, Any]:
    case_id = (case_id or "").strip()
    if not case_id:
        return {"spec": SPEC, "ok": False, "error": "case_id_required"}
    body = rule if isinstance(rule, dict) else {}
    body.setdefault("id", f"desk_{case_id}")
    body.setdefault("action", "NO_GO")
    body["provenance"] = {
        "case_id": case_id,
        "promoted_at": db_mod.utc_now(),
        "note": (note or "").strip() or None,
        "base_policy_hash": policy_transcript_mod.policy_hash(),
    }
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"spec": SPEC, "rules": []}
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("rules"), list):
                data = loaded
        except (OSError, json.JSONDecodeError):
            pass
    data.setdefault("rules", []).append(body)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return {"spec": SPEC, "ok": True, "case_id": case_id, "rule": body, "pending_path": str(path)}
