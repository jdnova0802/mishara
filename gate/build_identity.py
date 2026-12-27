"""Stranger-checkable identity of the running Gate process.

Not an HSM. Not a third-party weld. Git SHA + receipt-key fingerprint +
current Merkle root. A diligence engineer GETs one URL.
"""
from __future__ import annotations

import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from gate import receipt as receipt_mod
except ImportError:
    import receipt as receipt_mod

try:
    from gate import signing_custody as signing_custody_mod
except ImportError:
    import signing_custody as signing_custody_mod

try:
    from gate import root_anchor as root_anchor_mod
except ImportError:
    import root_anchor as root_anchor_mod

SPEC = "gate-build-v1"
ROOT = Path(__file__).resolve().parent.parent


def _unanchored() -> dict[str, Any] | None:
    try:
        from gate import seal_anchor as seal_anchor_mod
    except ImportError:
        import seal_anchor as seal_anchor_mod
    return seal_anchor_mod.unanchored_banner()


def git_sha() -> str | None:
    for key in ("RENDER_GIT_COMMIT", "GATE_ENGINE_BUILD_HASH"):
        raw = (os.getenv(key) or "").strip()
        if raw:
            return raw
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=str(ROOT),
            timeout=3,
            stderr=subprocess.DEVNULL,
        )
        sha = out.decode("ascii", "replace").strip()
        return sha or None
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None


def deployed_at() -> str | None:
    raw = (os.getenv("GATE_DEPLOYED_AT") or os.getenv("RENDER_DEPLOY_CREATED") or "").strip()
    return raw or None


def snapshot(*, public_url: str, tree_head: dict[str, Any] | None) -> dict[str, Any]:
    head = tree_head if isinstance(tree_head, dict) else {}
    custody = signing_custody_mod.status()
    base = (public_url or "").rstrip("/")
    return {
        "spec": SPEC,
        "git_sha": git_sha(),
        "deployed_at": deployed_at(),
        "as_of": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "receipt_key_fingerprint": receipt_mod.receipt_public_key_fingerprint(),
        "jwks": f"{base}/.well-known/prefinality-jwks.json",
        "receipt_keys": f"{base}/.well-known/receipt-keys.json",
        "evidence_head": f"{base}/.well-known/evidence-head.json",
        "verify": f"{base}/verify",
        "merkle_root": head.get("root_hash"),
        "tree_size": head.get("tree_size"),
        "root_anchor": root_anchor_mod.locator(
            live_root=head.get("root_hash"),
            live_size=head.get("tree_size"),
        ),
        "single_admin": bool(custody.get("single_admin")),
        "hsm": bool(custody.get("hsm")),
        "their_production": False,
        "unanchored": _unanchored(),
        "plain": (
            "Process identity only. Git SHA should match GitHub. "
            "Fingerprint is the published receipt key, not a key named in the receipt. "
            "Merkle root is the live evidence head. "
            "root_anchor.github_raw is an append-only GitHub log of Merkle heads — fetch it from GitHub. "
            "receipt_keys is the rotation/revocation log for GATE_RECEIPT_PRIVATE_KEY. "
            "This JSON does not rotate item 142. "
            "Third-party production weld is not claimed."
        ),
    }
