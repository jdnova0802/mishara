"""Observe-only Issuing: Stripe still sees AUTHORIZE; tally would-have-blocked."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SPEC = "gate-issuing-shadow-v1"


def _path() -> Path:
    raw = os.getenv("GATE_ISSUING_SHADOW_PATH")
    if raw:
        return Path(raw)
    return Path(__file__).resolve().parent / "data" / "issuing_shadow.json"


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _load() -> dict[str, Any]:
    p = _path()
    if not p.exists():
        return {"spec": SPEC, "days": {}}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"spec": SPEC, "days": {}}
    return data if isinstance(data, dict) else {"spec": SPEC, "days": {}}


def note_block(*, amount: float = 0.0) -> dict[str, Any]:
    data = _load()
    days = data.setdefault("days", {})
    day = days.setdefault(_today(), {"blocks": 0, "amount": 0.0})
    day["blocks"] = int(day.get("blocks") or 0) + 1
    day["amount"] = float(day.get("amount") or 0) + float(amount or 0)
    p = _path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return glance()


def glance() -> dict[str, Any]:
    day = (_load().get("days") or {}).get(_today()) or {"blocks": 0, "amount": 0.0}
    n = int(day.get("blocks") or 0)
    amt = float(day.get("amount") or 0)
    return {
        "spec": SPEC,
        "blocks": n,
        "amount": amt,
        "plain": f"we'd have blocked ${amt:.2f} across {n} calls today.",
    }
