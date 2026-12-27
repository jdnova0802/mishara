"""GitHub-committed snapshot of the live evidence Merkle root.

Inclusion on /verify still folds against this host. This file is the
off-box copy: a stranger fetches it from GitHub, not from Gate.
Not a Base tx. Not an HSM. Does not rotate item 142.
"""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SPEC = "gate-merkle-root-anchor-v1"
REL_PATH = "gate/anchors/merkle_root.json"
DEFAULT_REPO = "jdnova0802/mishara"
ROOT = Path(__file__).resolve().parent.parent
ANCHOR_PATH = ROOT / REL_PATH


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
    sha = commit_sha()
    repo = github_repo()
    raw = (
        f"https://raw.githubusercontent.com/{repo}/{sha}/{REL_PATH}" if sha else None
    )
    blob = f"https://github.com/{repo}/blob/{sha}/{REL_PATH}" if sha else None
    committed = (rec.get("root_hash") or "").strip() or None
    live = (live_root or "").strip() or None
    return {
        "spec": SPEC,
        "host": "github.com",
        "repo": repo,
        "path": REL_PATH,
        "commit": sha,
        "github_raw": raw,
        "github_blob": blob,
        "root_hash": committed,
        "tree_size": rec.get("tree_size"),
        "as_of": rec.get("as_of"),
        "preimage": rec.get("preimage"),
        "live_matches_anchor": bool(live) and live == committed,
        "live_tree_size": live_size,
        "plain": (
            "Fetch github_raw from GitHub, not from this host. "
            "Compare that root_hash to merkle_root on this JSON. "
            "ANCHORED means the live tree still equals the last committed snapshot. "
            "STALE means the tree grew or was rewritten after that commit. "
            "Not a Base transaction. This JSON does not rotate item 142."
        ),
    }


def write_snapshot(
    *,
    root_hash: str,
    tree_size: int,
    path: Path | None = None,
    as_of: str | None = None,
) -> dict[str, Any]:
    target = path or ANCHOR_PATH
    payload = {
        "spec": SPEC,
        "root_hash": root_hash,
        "tree_size": tree_size,
        "as_of": as_of or datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "preimage": "sha256(ascii gate-evidence-empty)" if tree_size == 0 else None,
        "plain": (
            "Committed snapshot of the evidence Merkle root. "
            "Fetch this file from GitHub. Do not treat a copy served by Gate as independent time. "
            "Not a Base transaction. Not an HSM. Does not rotate item 142."
        ),
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload
