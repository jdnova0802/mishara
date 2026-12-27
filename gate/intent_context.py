"""Stated agent intent / prompt hash — signal for injection and intent_mismatch."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

SPEC = "gate-intent-context-v1"


def _path() -> Path:
    raw = os.getenv("GATE_INTENT_PATH")
    if raw:
        return Path(raw)
    return Path(__file__).resolve().parent / "data" / "intent_context.json"


def _load() -> dict[str, Any]:
    p = _path()
    if not p.exists():
        return {"spec": SPEC, "agents": {}}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"spec": SPEC, "agents": {}}
    if not isinstance(data, dict):
        return {"spec": SPEC, "agents": {}}
    data.setdefault("agents", {})
    return data


def _save(data: dict[str, Any]) -> None:
    p = _path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def prompt_hash(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def attach(*, agent_id: str, stated_intent: str, prompt: str = "") -> dict[str, Any]:
    agent_id = (agent_id or "").strip()
    if not agent_id:
        return {"spec": SPEC, "ok": False, "error": "agent_id_required"}
    digest = prompt_hash(prompt) if prompt else prompt_hash(stated_intent)
    store = _load()
    rec = {
        "stated_intent": (stated_intent or "").strip(),
        "prompt_hash": digest,
    }
    store["agents"][agent_id] = rec
    _save(store)
    return {"spec": SPEC, "ok": True, "agent_id": agent_id, **rec}


def get(agent_id: str) -> dict[str, Any] | None:
    agent_id = (agent_id or "").strip()
    if not agent_id:
        return None
    rec = (_load().get("agents") or {}).get(agent_id)
    return rec if isinstance(rec, dict) else None


def into_context(agent_id: str, context: dict[str, Any] | None) -> dict[str, Any]:
    body = dict(context) if isinstance(context, dict) else {}
    rec = get(agent_id)
    if not rec:
        return body
    if rec.get("stated_intent") and not body.get("intended"):
        body["intended"] = rec["stated_intent"]
    if rec.get("prompt_hash"):
        body["prompt_hash"] = rec["prompt_hash"]
        extra = (body.get("untrusted_text") or "").strip()
        if rec["stated_intent"] and rec["stated_intent"] not in extra:
            body["untrusted_text"] = (extra + " " + rec["stated_intent"]).strip()
    return body
