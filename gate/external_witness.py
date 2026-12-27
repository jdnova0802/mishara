"""Push the signed tree head to a public GitHub repo Gate does not treat as self.

A stranger fetches that copy. /verify compares it to the live root so
equivocation is visible without trusting this host.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

try:
    from gate import evidence_log as evidence_log_mod
except ImportError:
    import evidence_log as evidence_log_mod

SPEC = "gate-external-sth-v1"
PATH = "sth.json"
# Public GitHub copy a stranger fetches. Dedicated jdnova0802/gate-sth
# needs a PAT that can create repos; until then this is an orphan branch
# on the already-public mishara repo — GitHub, not the Gate host.
DEFAULT_REPO = "jdnova0802/mishara"
DEFAULT_REF = "gate-sth"


def repo() -> str:
    if "GATE_EXTERNAL_WITNESS_REPO" in os.environ:
        return os.environ.get("GATE_EXTERNAL_WITNESS_REPO", "").strip()
    return DEFAULT_REPO


def ref() -> str:
    if "GATE_EXTERNAL_WITNESS_REF" in os.environ:
        raw = (os.environ.get("GATE_EXTERNAL_WITNESS_REF") or "").strip()
        return raw or DEFAULT_REF
    return DEFAULT_REF


def token() -> str:
    return (
        os.getenv("GATE_GITHUB_TOKEN")
        or os.getenv("VELARU_GITHUB_TOKEN")
        or os.getenv("GITHUB_TOKEN")
        or ""
    ).strip()


def raw_url(owner_repo: str | None = None) -> str | None:
    r = owner_repo or repo()
    if not r or "/" not in r:
        return None
    return f"https://raw.githubusercontent.com/{r}/{ref()}/{PATH}"


def blob_url(owner_repo: str | None = None) -> str | None:
    r = owner_repo or repo()
    if not r or "/" not in r:
        return None
    return f"https://github.com/{r}/blob/{ref()}/{PATH}"


def _iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


_FETCH_CACHE: dict[str, Any] = {"at": 0.0, "body": None}


def fetch() -> dict[str, Any] | None:
    url = raw_url()
    if not url:
        return None
    import time

    now = time.monotonic()
    if _FETCH_CACHE["body"] is not None and now - float(_FETCH_CACHE["at"] or 0) < 30:
        return _FETCH_CACHE["body"]
    try:
        import requests

        r = requests.get(url, timeout=12)
        if r.status_code != 200:
            return None
        data = r.json()
    except Exception:
        return None
    out = data if isinstance(data, dict) else None
    _FETCH_CACHE["at"] = now
    _FETCH_CACHE["body"] = out
    return out


def _heads_append_only(heads: list[dict[str, Any]]) -> bool:
    prev_size = -1
    prev_hash = None
    for h in heads:
        try:
            size = int(h.get("tree_size"))
        except (TypeError, ValueError):
            return False
        root = str(h.get("root_hash") or "")
        if size < prev_size:
            return False
        if size == prev_size and root != prev_hash:
            return False
        prev_size = size
        prev_hash = root
    return True


def heads_from(rec: dict[str, Any] | None) -> list[dict[str, Any]]:
    data = rec if isinstance(rec, dict) else {}
    raw = data.get("heads")
    if isinstance(raw, list):
        return [h for h in raw if isinstance(h, dict) and h.get("root_hash")]
    if data.get("root_hash"):
        return [{"root_hash": data.get("root_hash"), "tree_size": data.get("tree_size"), "as_of": data.get("as_of")}]
    return []


def glance(*, live_root: str, live_size: int) -> dict[str, Any]:
    r = repo()
    if not r:
        return {
            "spec": SPEC,
            "word": "UNCONFIGURED",
            "valid": False,
            "plain": "GATE_EXTERNAL_WITNESS_REPO is empty. This host is the only STH copy.",
            "repo": None,
            "raw_url": None,
            "blob_url": None,
        }
    remote = fetch()
    if not remote:
        return {
            "spec": SPEC,
            "word": "UNCHECKED",
            "valid": False,
            "plain": "Could not fetch the external STH. Open the GitHub blob.",
            "repo": r,
            "raw_url": raw_url(),
            "blob_url": blob_url(),
        }
    heads = heads_from(remote)
    if not _heads_append_only(heads):
        return {
            "spec": SPEC,
            "word": "REWRITE",
            "valid": False,
            "plain": "External STH heads are not append-only. Split view / history rewrite.",
            "repo": r,
            "raw_url": raw_url(),
            "blob_url": blob_url(),
        }
    last = heads[-1] if heads else {}
    committed = str(last.get("root_hash") or "")
    try:
        last_size = int(last.get("tree_size"))
    except (TypeError, ValueError):
        last_size = -1
    if committed and committed == live_root:
        word, valid, plain = "MATCH", True, "Live Merkle root matches the external GitHub STH."
    elif last_size >= 0 and live_size > last_size:
        word, valid, plain = "STALE", True, "Live tree grew past the external STH. Prefix not proven here."
    else:
        word, valid, plain = "DIVERGED", False, "Live root does not match the external STH."
    return {
        "spec": SPEC,
        "word": word,
        "valid": valid,
        "plain": plain,
        "repo": r,
        "raw_url": raw_url(),
        "blob_url": blob_url(),
        "external_root_hash": committed or None,
        "external_tree_size": last.get("tree_size"),
        "live_root_hash": live_root,
        "live_tree_size": live_size,
    }


def push(*, tree_size: int, root_hash: str) -> dict[str, Any]:
    r = repo()
    tok = token()
    if not r:
        return {"spec": SPEC, "ok": False, "error": "repo_unset"}
    if not tok:
        return {"spec": SPEC, "ok": False, "error": "github_token_unset"}
    import base64

    import requests

    owner, name = r.split("/", 1)
    api = f"https://api.github.com/repos/{owner}/{name}/contents/{PATH}"
    headers = {
        "Authorization": f"Bearer {tok}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    existing = requests.get(api, headers=headers, timeout=20)
    sha = None
    store = {"spec": SPEC, "plain": "Append-only signed tree heads. Not Gate's origin host.", "heads": []}
    if existing.status_code == 200:
        body = existing.json()
        sha = body.get("sha")
        try:
            decoded = json.loads(base64.b64decode(body.get("content") or "").decode("utf-8"))
            if isinstance(decoded, dict):
                store = decoded
        except (ValueError, json.JSONDecodeError, UnicodeError):
            pass
    store.setdefault("heads", [])
    last = store["heads"][-1] if store["heads"] else {}
    if last.get("root_hash") == root_hash and int(last.get("tree_size") or -1) == int(tree_size):
        return {"spec": SPEC, "ok": True, "skipped": True, "repo": r, "plain": "External STH already has this head."}
    store["heads"].append(
        {
            "tree_size": int(tree_size),
            "root_hash": root_hash,
            "as_of": _iso(),
        }
    )
    payload = {
        "message": f"sth tree_size={tree_size}",
        "content": base64.b64encode(
            json.dumps(store, indent=2, sort_keys=True).encode("utf-8")
        ).decode("ascii"),
        "branch": ref(),
    }
    if sha:
        payload["sha"] = sha
    put = requests.put(api, headers=headers, json=payload, timeout=20)
    if put.status_code not in (200, 201):
        return {
            "spec": SPEC,
            "ok": False,
            "error": "github_put_failed",
            "status": put.status_code,
            "plain": (put.text or "")[:240],
        }
    return {
        "spec": SPEC,
        "ok": True,
        "repo": r,
        "blob_url": blob_url(),
        "tree_size": int(tree_size),
        "root_hash": root_hash,
        "plain": "STH committed to the external GitHub repo.",
    }


def push_live(rows: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    try:
        from gate import db as db_mod
    except ImportError:
        import db as db_mod
    rows = rows if rows is not None else db_mod.list_bind_events_chronological(limit=100000)
    leaves = evidence_log_mod.log_from_rows(rows)
    head = evidence_log_mod.signed_tree_head(leaves)
    return push(tree_size=int(head.get("tree_size") or 0), root_hash=str(head.get("root_hash") or ""))
