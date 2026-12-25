"""Object panel — one paste as an object, not a score.

Palantir-shaped: nodes and edges. Google-shaped: one box, typed facts.
Not the receipt hop graph at /graph. Not a credit score.
"""
from __future__ import annotations

import hashlib
import uuid
from typing import Any

SPEC = "gate-object-v1"
CLAIM_FILE = (
    "This is one object. No hashed book halted the paste. Read the nodes. "
    "NOT ON BOOK is not a pass. Not a credit score."
)
CLAIM_HALT = (
    "This object is HALT. At least one hashed book stopped the paste. "
    "Ambiguous is not a pick-list. Not a credit score."
)
SCOPE = (
    "One paste becomes one object: a center node and an edge to each live hashed "
    "book. That is not the receipt hop graph. Not a credit score."
)
NAME_RESOLVE = (
    "A paste has to uniquely match on a book, or that node is HALT. "
    "Ambiguous is not a pick-list. Off a book is NOT ON BOOK, not a pass."
)

try:
    from gate import desk as desk_mod
    from gate import db as db_mod
except ImportError:
    import desk as desk_mod
    import db as db_mod


def _object_id(q: str, rows: list[dict[str, Any]]) -> str:
    parts = [q.strip().upper()]
    for row in rows:
        parts.append(f"{row.get('book')}:{(row.get('id') or row.get('word') or '')}")
    raw = "|".join(parts).encode()
    return hashlib.sha256(raw).hexdigest()[:32]


def lookup(ident: str) -> dict[str, Any]:
    q = (ident or "").strip()
    found = desk_mod.lookup(q)
    rows = list(found.get("rows") or [])
    nodes = [
        {
            "id": "paste",
            "kind": "object",
            "label": q or "(empty)",
            "word": found.get("word"),
        }
    ]
    edges: list[dict[str, str]] = []
    for row in rows:
        nid = str(row.get("book") or "")
        nodes.append(
            {
                "id": nid,
                "kind": "book",
                "label": str(row.get("label") or nid),
                "word": str(row.get("word") or ""),
                "path": str(row.get("path") or ""),
                "name": row.get("name"),
                "as_of": row.get("as_of"),
            }
        )
        if q:
            edges.append({"src": "paste", "dst": nid, "rel": str(row.get("word") or "")})
    body: dict[str, Any] = {
        "spec": SPEC,
        "q": q,
        "scope": SCOPE,
        "name_rule": NAME_RESOLVE,
        "not_a_score": True,
        "their_production": False,
        "object_id": _object_id(q, rows) if q else None,
        "word": found.get("word"),
        "halt": found.get("halt"),
        "claim": found.get("claim") or (CLAIM_HALT if found.get("word") == "HALT" else CLAIM_FILE),
        "nodes": nodes,
        "edges": edges,
        "on_list_nodes": sum(1 for r in rows if r.get("word") == "ON LIST"),
        "halt_nodes": sum(1 for r in rows if r.get("halt")),
    }
    if not q:
        body["error"] = "empty"
        body["word"] = None
        body["claim"] = None
        body["nodes"] = []
        body["edges"] = []
        return body
    if found.get("word") == "HALT":
        body["claim"] = CLAIM_HALT
    else:
        body["claim"] = CLAIM_FILE
    body["reason"] = body["claim"]
    if found.get("error"):
        body["error"] = found["error"]
    return body


def public_box(q: str) -> dict[str, Any]:
    text = (q or "").strip()
    out: dict[str, Any] = {
        "spec": SPEC,
        "q": text,
        "ran": bool(text),
        "word": None,
        "name_rule": NAME_RESOLVE,
        "scope": SCOPE,
        "result": {},
        "nodes": [],
        "edges": [],
        "object_id": None,
    }
    if not text:
        return out
    found = lookup(text)
    out["result"] = found
    out["word"] = found.get("word")
    out["halt"] = found.get("halt")
    out["claim"] = found.get("claim")
    out["nodes"] = found.get("nodes") or []
    out["edges"] = found.get("edges") or []
    out["object_id"] = found.get("object_id")
    out["on_list_nodes"] = found.get("on_list_nodes")
    out["halt_nodes"] = found.get("halt_nodes")
    return out


def head(public_url: str = "") -> dict[str, Any]:
    base = (public_url or "").rstrip("/")
    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": (
            "One paste as one object with a node per live hashed book. "
            "Not the receipt hop graph. Not a credit score."
        ),
        "urls": {
            "head": f"{base}/.well-known/object.json" if base else "/.well-known/object.json",
            "lookup": f"{base}/v1/object" if base else "/v1/object",
            "page": f"{base}/object" if base else "/object",
        },
        "their_production": False,
    }


def stamp_receipt(body: dict[str, Any], *, public_url: str) -> dict[str, Any]:
    word = body.get("word")
    if not word:
        return body
    base = (public_url or "").rstrip("/")
    event_id = str(uuid.uuid4())
    verify = f"{base}/v1/verify?event_id={event_id}" if base else f"/v1/verify?event_id={event_id}"
    event_id = db_mod.record_bind_event(
        fuse_id="fuse_object",
        decision=str(word),
        job_id=str(body.get("object_id") or (body.get("result") or {}).get("object_id") or "object"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word == "HALT" or bool(body.get("halt")),
            "verdict": word,
            "object_id": str(body.get("object_id") or (body.get("result") or {}).get("object_id") or ""),
        },
    )
    try:
        row = db_mod.get_bind_event(event_id) or {}
    except Exception:
        row = {}
    body["event_id"] = event_id
    body["verify_url"] = verify
    body["receipt_json"] = (
        f"{base}/v1/qusfi/receipt.json?event_id={event_id}"
        if base
        else f"/v1/qusfi/receipt.json?event_id={event_id}"
    )
    body["receipt_hash"] = row.get("receipt_hash")
    body["receipt_signature"] = row.get("receipt_signature")
    return body
