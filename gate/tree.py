"""Bounded QUSFI × FDIC control tree — RSSD parent, not a credit score.

Not the whole NIC dump. A unique join is ON TREE. Ambiguous is HALT.
Not on this join is NOT ON BOOK, not a finding that the name has no parent.
"""
from __future__ import annotations

import json
import os
import re
import uuid
from typing import Any

SPEC = "gate-tree-v1"
CLAIM_ON = (
    "This paste uniquely matches one hashed QUSFI × FDIC charter. RSSD is the "
    "Fed join key. Parent is the FDIC high holder. Not a credit score."
)
CLAIM_OFF = (
    "This name is not on the bounded hashed control tree. Farm Credit, foreign "
    "branches, and any QUSFI issuer that did not uniquely match one active FDIC "
    "charter are not on this book. That is not a finding that the name has no "
    "parent. Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match one hashed control-tree node. That is HALT, not a pick-list."
)
SCOPE = (
    "Bounded FDIC/NIC control tree for QUSFI issuers that uniquely match one "
    "active FDIC-insured charter. Unique is ON TREE. Ambiguous is HALT. Off "
    "this join is NOT ON BOOK. Not a credit score. Not the whole NIC dump."
)
NAME_RESOLVE = (
    "A name, ABA, RSSD, or FDIC cert has to uniquely match one hashed tree node. "
    "Ambiguous is HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "tree_lists.json")
_CACHE: dict[str, Any] | None = None


def load() -> dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        with open(_DATA, encoding="utf-8") as fh:
            _CACHE = json.load(fh)
    return _CACHE


def _norm(raw: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "", (raw or "").upper())


def _names(row: dict[str, Any]) -> list[str]:
    out = [row.get("fdic_name") or "", row.get("qusfi_label") or "", row.get("parent_name") or ""]
    out.extend(row.get("qusfi_labels") or [])
    return [x for x in out if x]


def resolve(raw: str) -> dict[str, Any]:
    q = (raw or "").strip()
    out: dict[str, Any] = {"q": q, "match": "empty", "not_a_score": True}
    if not q:
        return out
    data = load()
    nq = _norm(q)
    digits = re.sub(r"\D+", "", q)
    nodes = list(data.get("nodes") or [])
    if digits:
        hits_id = [
            n
            for n in nodes
            if digits in {n.get("rssd"), n.get("parent_rssd"), n.get("cert"), n.get("qusfi_id")}
            or digits in set(n.get("qusfi_ids") or [])
        ]
        if len(hits_id) == 1:
            row = hits_id[0]
            out["match"] = "unique"
            out["id"] = row["rssd"]
            out["institution"] = row
            return out
        if len(hits_id) > 1:
            out["match"] = "ambiguous"
            out["candidates"] = [{"name": h["fdic_name"], "rssd": h["rssd"]} for h in hits_id[:12]]
            out["candidate_count"] = len(hits_id)
            out["reason"] = CLAIM_NAME
            return out
    exact: list[dict[str, Any]] = []
    hits: list[dict[str, Any]] = []
    for row in nodes:
        norms = {_norm(x) for x in _names(row)}
        if nq in norms:
            exact.append(row)
            continue
        if any(nq and (nq in nl or nl in nq) and min(len(nq), len(nl)) >= 8 for nl in norms if nl):
            hits.append(row)
    pool = exact or hits
    uniq = {n["rssd"]: n for n in pool}
    pool = list(uniq.values())
    if len(pool) == 1:
        row = pool[0]
        out["match"] = "unique"
        out["id"] = row["rssd"]
        out["institution"] = row
        return out
    out["match"] = "ambiguous" if pool else "unmatched"
    out["candidates"] = [{"name": h["fdic_name"], "rssd": h["rssd"]} for h in pool[:12]]
    out["candidate_count"] = len(pool)
    out["reason"] = CLAIM_NAME
    return out


def lookup(ident: str) -> dict[str, Any]:
    data = load()
    found = resolve(ident)
    body: dict[str, Any] = {
        "spec": SPEC,
        "q": (ident or "").strip(),
        "as_of": data.get("as_of"),
        "scope": SCOPE,
        "not_a_score": True,
        "their_production": False,
        "name_resolve": found,
    }
    if found.get("match") == "unique":
        inst = found["institution"]
        body["id"] = inst["rssd"]
        body["word"] = "ON TREE"
        body["halt"] = False
        body["claim"] = CLAIM_ON
        body["reason"] = CLAIM_ON
        body["institution"] = {
            "name": inst.get("fdic_name"),
            "rssd": inst.get("rssd"),
            "parent_rssd": inst.get("parent_rssd"),
            "parent_name": inst.get("parent_name"),
            "cert": inst.get("cert"),
            "city": inst.get("city"),
            "state": inst.get("state"),
        }
        body["nodes"] = [
            {"id": inst.get("rssd"), "kind": "charter", "label": inst.get("fdic_name")},
            {
                "id": inst.get("parent_rssd") or "no-parent",
                "kind": "parent",
                "label": inst.get("parent_name") or "no high holder on the FDIC row",
            },
        ]
        body["edges"] = [
            {
                "src": inst.get("rssd"),
                "dst": inst.get("parent_rssd") or "no-parent",
                "rel": "controlled_by",
            }
        ]
        return body
    if found.get("match") == "ambiguous":
        body["error"] = "ambiguous"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = CLAIM_NAME
        body["reason"] = CLAIM_NAME
        return body
    body["word"] = "NOT ON BOOK"
    body["halt"] = False
    body["claim"] = CLAIM_OFF
    body["reason"] = CLAIM_OFF
    return body


def public_box(q: str) -> dict[str, Any]:
    text = (q or "").strip()
    out: dict[str, Any] = {
        "spec": SPEC,
        "q": text,
        "ran": bool(text),
        "word": None,
        "current_as_of": load().get("as_of"),
        "name_rule": NAME_RESOLVE,
        "scope": SCOPE,
        "result": {},
    }
    if not text:
        return out
    found = lookup(text)
    out["result"] = found
    out["word"] = found.get("word")
    out["halt"] = found.get("word") == "HALT"
    out["claim"] = found.get("claim")
    return out


def head(public_url: str = "") -> dict[str, Any]:
    data = load()
    base = (public_url or "").rstrip("/")
    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": (
            "Whether this QUSFI issuer uniquely matches one hashed FDIC charter "
            "and its high-holder RSSD. Not a credit score. Not the whole NIC dump."
        ),
        "as_of": data.get("as_of"),
        "count": data.get("count"),
        "sources": data.get("sources"),
        "urls": {
            "head": f"{base}/.well-known/tree.json" if base else "/.well-known/tree.json",
            "lookup": f"{base}/v1/tree" if base else "/v1/tree",
            "page": f"{base}/tree" if base else "/tree",
        },
        "their_production": False,
    }


def stamp_receipt(body: dict[str, Any], *, public_url: str) -> dict[str, Any]:
    word = body.get("word")
    if not word:
        return body
    try:
        from gate import db as db_mod
    except ImportError:
        import db as db_mod
    base = (public_url or "").rstrip("/")
    event_id = str(uuid.uuid4())
    verify = f"{base}/v1/verify?event_id={event_id}" if base else f"/v1/verify?event_id={event_id}"
    inst = body.get("institution") or (body.get("result") or {}).get("institution") or {}
    event_id = db_mod.record_bind_event(
        fuse_id="fuse_tree",
        decision=str(word),
        job_id=str(body.get("id") or inst.get("rssd") or "tree"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word == "HALT" or bool(body.get("halt")),
            "verdict": word,
            "rssd": str(inst.get("rssd") or ""),
            "parent_rssd": str(inst.get("parent_rssd") or ""),
            "list_as_of": str(load().get("as_of") or ""),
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
