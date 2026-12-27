"""Content-addressable copy of the ruleset that produced policy_version_hash."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

try:
    from gate import jcs as jcs_mod
except ImportError:
    import jcs as jcs_mod

SPEC = "gate-policy-registry-v1"


def _dir() -> Path:
    raw = os.getenv("GATE_POLICY_REGISTRY_DIR")
    if raw:
        return Path(raw)
    return Path(__file__).resolve().parent / "data" / "policies"


def put(rules: list[dict[str, Any]], digest: str) -> Path:
    path = _dir()
    path.mkdir(parents=True, exist_ok=True)
    dest = path / f"{digest}.json"
    body = {
        "spec": SPEC,
        "policy_version_hash": digest,
        "canonical": "RFC8785",
        "rules": rules,
    }
    dest.write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")
    return dest


def _live_bundle() -> dict[str, Any] | None:
    path = Path(__file__).resolve().parent / "data" / "live_policy.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    rules = data.get("rules") if isinstance(data, dict) else None
    if not isinstance(rules, list) or not rules:
        return None
    digest = hash_rules(rules)
    return {
        "spec": SPEC,
        "policy_version_hash": digest,
        "canonical": "RFC8785",
        "engine": data.get("engine"),
        "plain": data.get("plain"),
        "rules": rules,
    }


def get(digest: str) -> dict[str, Any] | None:
    digest = (digest or "").strip().lower()
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        return None
    dest = _dir() / f"{digest}.json"
    data = None
    if dest.exists():
        try:
            data = json.loads(dest.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = None
        if isinstance(data, dict) and data.get("rules"):
            return data
    live = _live_bundle()
    if live and live["policy_version_hash"] == digest:
        return live
    return data if isinstance(data, dict) else None


def hash_rules(rules: list[dict[str, Any]]) -> str:
    import hashlib

    return hashlib.sha256(jcs_mod.dumps(rules).encode("utf-8")).hexdigest()
