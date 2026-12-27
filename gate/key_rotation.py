"""Receipt-key rotation and revocation. Not item 142.

Old receipts stay verifiable under a retired public key. A revoked key
makes signatures after the declared tree size UNTRUSTED on /verify.
single_admin / hsm are unchanged. Quarterly schedule is a clock, not an HSM.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

try:
    from gate import receipt as receipt_mod
except ImportError:
    import receipt as receipt_mod

SPEC = "gate-receipt-key-log-v1"
REL_PATH = "gate/anchors/receipt_keys.json"
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATH = ROOT / REL_PATH
PLAIN = (
    "Rotation and revocation of GATE_RECEIPT_PRIVATE_KEY. "
    "Old receipts verify under a retired key. "
    "A revoked key is UNTRUSTED after the declared tree size. "
    "Not multi-party custody. Does not rotate item 142. Not an HSM."
)


def _path() -> Path:
    return Path(os.getenv("GATE_RECEIPT_KEY_LOG") or DEFAULT_PATH)


def _iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def fingerprint_of(public_key_b64: str) -> str:
    raw = receipt_mod._b64decode_raw(public_key_b64)
    if not raw:
        return ""
    return hashlib.sha256(raw).hexdigest()[:16]


def load(path: Path | None = None) -> dict[str, Any]:
    target = path or _path()
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {"spec": SPEC, "schedule": "quarterly", "schedule_days": 90, "keys": []}
    if not isinstance(data, dict):
        return {"spec": SPEC, "schedule": "quarterly", "schedule_days": 90, "keys": []}
    data.setdefault("keys", [])
    return data


def _save(store: dict[str, Any], path: Path | None = None) -> None:
    target = path or _path()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(store, indent=2) + "\n", encoding="utf-8")


def _live_entry() -> dict[str, Any] | None:
    fp = receipt_mod.receipt_public_key_fingerprint()
    pub = receipt_mod.public_key_b64()
    if not fp or not pub:
        return None
    return {
        "fingerprint": fp,
        "public_key_b64": pub,
        "status": "active",
        "revoked": False,
        "active_from_tree_size": 0,
        "retired_at_tree_size": None,
        "revoked_at_tree_size": None,
        "unpublished": True,
        "as_of": _iso(),
    }


def keys(store: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    rec = store if store is not None else load()
    rows = [k for k in rec.get("keys") or [] if isinstance(k, dict)]
    live = _live_entry()
    if live and not any(k.get("fingerprint") == live["fingerprint"] for k in rows):
        rows = rows + [live]
    return rows


def next_due(store: dict[str, Any] | None = None) -> str | None:
    rec = store if store is not None else load()
    days = int(rec.get("schedule_days") or 90)
    stamped = None
    for k in rec.get("keys") or []:
        if not isinstance(k, dict):
            continue
        stamped = k.get("as_of") or stamped
    if not stamped:
        return None
    try:
        dt = datetime.fromisoformat(str(stamped).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (dt + timedelta(days=days)).replace(microsecond=0).isoformat()


def catalog(*, public_url: str = "") -> dict[str, Any]:
    rec = load()
    base = (public_url or "").rstrip("/")
    repo = (os.getenv("GATE_GITHUB_REPO") or "jdnova0802/mishara").strip() or "jdnova0802/mishara"
    return {
        "spec": SPEC,
        "schedule": rec.get("schedule") or "quarterly",
        "schedule_days": rec.get("schedule_days") or 90,
        "next_due": next_due(rec),
        "keys": keys(rec),
        "single_admin": True,
        "hsm": False,
        "path": REL_PATH,
        "receipt_keys": f"{base}/.well-known/receipt-keys.json" if base else "/.well-known/receipt-keys.json",
        "github_blob": f"https://github.com/{repo}/blob/HEAD/{REL_PATH}",
        "plain": rec.get("plain") or PLAIN,
    }


def trust(*, fingerprint: str | None, leaf_index: int | None) -> str:
    """active | retired | untrusted | unknown. Revocation wins after the declared size."""
    fp = (fingerprint or "").strip()
    if not fp:
        return "unknown"
    try:
        idx = int(leaf_index) if leaf_index is not None else None
    except (TypeError, ValueError):
        idx = None
    for k in keys():
        if k.get("fingerprint") != fp:
            continue
        rev_at = k.get("revoked_at_tree_size")
        if k.get("revoked") and rev_at is not None:
            try:
                cut = int(rev_at)
            except (TypeError, ValueError):
                cut = 0
            if idx is None or idx >= cut:
                return "untrusted"
        if k.get("status") == "retired" or k.get("retired_at_tree_size") is not None:
            return "retired"
        return "active"
    live = receipt_mod.receipt_public_key_fingerprint()
    if live and fp == live:
        return "active"
    return "unknown"


def verifier_public_keys() -> list[str]:
    """Public keys that may still verify a historical signature (including revoked)."""
    out: list[str] = []
    seen: set[str] = set()
    live = receipt_mod.public_key_b64()
    if live:
        out.append(live)
        seen.add(live)
    for k in keys():
        pub = (k.get("public_key_b64") or "").strip()
        if pub and pub not in seen:
            out.append(pub)
            seen.add(pub)
    return out


def record_rotation(
    *,
    new_public_key_b64: str,
    tree_size: int,
    path: Path | None = None,
    as_of: str | None = None,
) -> dict[str, Any]:
    rec = load(path)
    rows = [k for k in rec.get("keys") or [] if isinstance(k, dict)]
    live = _live_entry()
    if live and not any(k.get("fingerprint") == live["fingerprint"] for k in rows):
        rows.append({k: v for k, v in live.items() if k != "unpublished"})
    stamp = as_of or _iso()
    new_fp = fingerprint_of(new_public_key_b64)
    if not new_fp:
        return {"ok": False, "error": "new_key_required"}
    for k in rows:
        if k.get("status") == "active" and not k.get("revoked"):
            k["status"] = "retired"
            k["retired_at_tree_size"] = tree_size
            k["as_of"] = stamp
    rows.append(
        {
            "fingerprint": new_fp,
            "public_key_b64": new_public_key_b64.strip(),
            "status": "active",
            "revoked": False,
            "active_from_tree_size": tree_size + 1,
            "retired_at_tree_size": None,
            "revoked_at_tree_size": None,
            "as_of": stamp,
            "plain": f"Key retired at root {tree_size}, this key active from root {tree_size + 1}.",
        }
    )
    rec["spec"] = SPEC
    rec["keys"] = rows
    rec["plain"] = PLAIN
    rec.setdefault("schedule", "quarterly")
    rec.setdefault("schedule_days", 90)
    _save(rec, path)
    return {"ok": True, "keys": rows, "plain": "Rotation recorded. Item 142 is still single_admin."}


def record_revocation(
    *,
    fingerprint: str,
    tree_size: int,
    path: Path | None = None,
    as_of: str | None = None,
) -> dict[str, Any]:
    rec = load(path)
    rows = [k for k in rec.get("keys") or [] if isinstance(k, dict)]
    fp = fingerprint.strip()
    found = False
    stamp = as_of or _iso()
    for k in rows:
        if k.get("fingerprint") != fp:
            continue
        k["revoked"] = True
        k["revoked_at_tree_size"] = tree_size
        k["as_of"] = stamp
        found = True
    if not found:
        rows.append(
            {
                "fingerprint": fp,
                "status": "revoked",
                "revoked": True,
                "revoked_at_tree_size": tree_size,
                "as_of": stamp,
            }
        )
    rec["keys"] = rows
    rec["spec"] = SPEC
    rec["plain"] = PLAIN
    _save(rec, path)
    return {"ok": True, "keys": rows, "plain": "Revocation recorded. /verify must show UNTRUSTED after that tree size."}
