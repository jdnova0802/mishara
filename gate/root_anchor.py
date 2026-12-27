"""GitHub-committed append-only log of evidence Merkle heads.

A stranger fetches this file from GitHub. Heads are never deleted.
A later root must be a consistent append of an earlier one (tree_size
non-decreasing; same size implies same root_hash).
Not a Base tx. Not an HSM. Does not rotate item 142.
"""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SPEC = "gate-merkle-root-log-v1"
LEGACY_SPEC = "gate-merkle-root-anchor-v1"
REL_PATH = "gate/anchors/merkle_root.json"
DEFAULT_REPO = "jdnova0802/mishara"
ROOT = Path(__file__).resolve().parent.parent
ANCHOR_PATH = ROOT / REL_PATH
EMPTY_PREIMAGE = "sha256(ascii gate-evidence-empty)"
PLAIN = (
    "Fetch github_raw from GitHub, not from this host. "
    "heads is an append-only log. CONSISTENT means sizes never shrink "
    "and the live tree matches the latest head, or grew as a prefix. "
    "DIVERGED means a rewrite: a smaller tree, or a new hash at the same size. "
    "STALE means the live tree grew and the log has not caught up. "
    "Not a Base transaction. This JSON does not rotate item 142."
)


def github_repo() -> str:
    return (os.getenv("GATE_GITHUB_REPO") or DEFAULT_REPO).strip() or DEFAULT_REPO


def load(path: Path | None = None) -> dict[str, Any]:
    target = path or ANCHOR_PATH
    try:
        raw = target.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def heads_from(rec: dict[str, Any] | None) -> list[dict[str, Any]]:
    data = rec if isinstance(rec, dict) else {}
    raw_heads = data.get("heads")
    if isinstance(raw_heads, list) and raw_heads:
        out = []
        for item in raw_heads:
            if isinstance(item, dict) and (item.get("root_hash") or "").strip():
                out.append(item)
        return out
    root = (data.get("root_hash") or "").strip()
    if not root:
        return []
    return [
        {
            "tree_size": data.get("tree_size"),
            "root_hash": root,
            "as_of": data.get("as_of"),
            "preimage": data.get("preimage"),
        }
    ]


def latest(rec: dict[str, Any] | None = None) -> dict[str, Any]:
    items = heads_from(rec if rec is not None else load())
    return items[-1] if items else {}


def _size(head: dict[str, Any]) -> int | None:
    try:
        return int(head.get("tree_size"))
    except (TypeError, ValueError):
        return None


def log_monotonic(heads: list[dict[str, Any]]) -> bool:
    if not heads:
        return False
    prev_size: int | None = None
    prev_hash = ""
    for head in heads:
        size = _size(head)
        h = (head.get("root_hash") or "").strip()
        if size is None or size < 0 or not h:
            return False
        if prev_size is not None:
            if size < prev_size:
                return False
            if size == prev_size and h != prev_hash:
                return False
        prev_size = size
        prev_hash = h
    return True


def score(*, live_root: str | None, live_size: int | None, rec: dict[str, Any] | None = None) -> str:
    items = heads_from(rec if rec is not None else load())
    if not log_monotonic(items):
        return "DIVERGED"
    last = items[-1]
    committed = (last.get("root_hash") or "").strip()
    live = (live_root or "").strip()
    try:
        n = int(live_size) if live_size is not None else None
    except (TypeError, ValueError):
        n = None
    last_n = _size(last)
    if not live or n is None or last_n is None:
        return "UNCHECKED"
    if n < last_n:
        return "DIVERGED"
    if n == last_n:
        return "CONSISTENT" if live == committed else "DIVERGED"
    return "STALE"


def commit_sha(*, cwd: str | None = None) -> str | None:
    try:
        out = subprocess.check_output(
            ["git", "log", "-1", "--format=%H", "--", REL_PATH],
            cwd=cwd or str(ROOT),
            timeout=3,
            stderr=subprocess.DEVNULL,
        )
        sha = out.decode("ascii", "replace").strip()
        return sha or None
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None


def locator(*, live_root: str | None = None, live_size: int | None = None) -> dict[str, Any]:
    rec = load()
    items = heads_from(rec)
    last = items[-1] if items else {}
    sha = commit_sha()
    repo = github_repo()
    raw = f"https://raw.githubusercontent.com/{repo}/{sha}/{REL_PATH}" if sha else None
    blob = f"https://github.com/{repo}/blob/{sha}/{REL_PATH}" if sha else None
    committed = (last.get("root_hash") or "").strip() or None
    live = (live_root or "").strip() or None
    word = score(live_root=live_root, live_size=live_size, rec=rec)
    return {
        "spec": SPEC,
        "host": "github.com",
        "repo": repo,
        "path": REL_PATH,
        "commit": sha,
        "github_raw": raw,
        "github_blob": blob,
        "root_hash": committed,
        "tree_size": last.get("tree_size"),
        "as_of": last.get("as_of"),
        "preimage": last.get("preimage"),
        "heads_count": len(items),
        "log_monotonic": log_monotonic(items),
        "word": word,
        "live_matches_anchor": bool(live) and live == committed,
        "live_tree_size": live_size,
        "plain": PLAIN,
    }


def append_head(
    *,
    root_hash: str,
    tree_size: int,
    path: Path | None = None,
    as_of: str | None = None,
) -> dict[str, Any]:
    target = path or ANCHOR_PATH
    rec = load(target) if target.exists() else {}
    items = list(heads_from(rec))
    h = (root_hash or "").strip()
    try:
        n = int(tree_size)
    except (TypeError, ValueError):
        return {"ok": False, "error": "tree_size_numeric"}
    if not h or n < 0:
        return {"ok": False, "error": "head_incomplete"}
    if items:
        last = items[-1]
        last_n = _size(last)
        last_h = (last.get("root_hash") or "").strip()
        if last_n is None:
            return {"ok": False, "error": "log_broken"}
        if n < last_n:
            return {"ok": False, "error": "diverged_shrink", "word": "DIVERGED"}
        if n == last_n:
            if h != last_h:
                return {"ok": False, "error": "diverged_rewrite", "word": "DIVERGED"}
            return {"ok": True, "noop": True, "heads": items, "word": "CONSISTENT"}
        items.append(
            {
                "tree_size": n,
                "root_hash": h,
                "as_of": as_of or datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                "prev_tree_size": last_n,
                "prev_root_hash": last_h,
                "preimage": EMPTY_PREIMAGE if n == 0 else None,
            }
        )
    else:
        items.append(
            {
                "tree_size": n,
                "root_hash": h,
                "as_of": as_of or datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                "preimage": EMPTY_PREIMAGE if n == 0 else None,
            }
        )
    payload = {
        "spec": SPEC,
        "plain": (
            "Append-only log of evidence Merkle heads. Fetch from GitHub. "
            "Never delete a head. A later root must be a consistent append of an earlier one. "
            "Not a Base transaction. Not an HSM. Does not rotate item 142."
        ),
        "heads": items,
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "heads": items, "word": "CONSISTENT"}


def write_snapshot(
    *,
    root_hash: str,
    tree_size: int,
    path: Path | None = None,
    as_of: str | None = None,
) -> dict[str, Any]:
    """Append a head. Does not overwrite earlier heads."""
    return append_head(root_hash=root_hash, tree_size=tree_size, path=path, as_of=as_of)
