"""Bounded GLEIF ultimate-parent hop — not a credit score.

Not the Golden Copy. Unique child LEI with a reported ultimate parent is
ON PARENT. Ambiguous is HALT. Off this join is NOT ON BOOK.
"""
from __future__ import annotations

import json
import os
import re
import uuid
from typing import Any

SPEC = "gate-parent-v1"
CLAIM_ON = (
    "This paste uniquely matches one hashed QUSFI charter LEI with a reported "
    "GLEIF ultimate parent. That is hop 2, not a score."
)
CLAIM_OFF = (
    "This name is not on the bounded hashed GLEIF parent hop. No LEI, no "
    "reported ultimate parent, Farm Credit, and most foreign branches are not "
    "on this book. That is not a finding that the name has no parent. Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match one hashed ultimate parent. That is HALT, not a pick-list."
)
SCOPE = (
    "Bounded GLEIF ultimate-parent hop for QUSFI charters that uniquely matched "
    "FDIC and have an ISSUED LEI with a reported ultimate parent. Unique is ON PARENT. "
    "Ambiguous is HALT. Off this join is NOT ON BOOK. Not a credit score."
)
NAME_RESOLVE = (
    "A name, ABA, RSSD, FDIC cert, or LEI has to uniquely match one hashed parent hop. "
    "Two children of the same ultimate parent are one parent. Ambiguous is HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "parent_lists.json")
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
    return [
        x
        for x in (
            row.get("fdic_name"),
            row.get("lei_name"),
            row.get("qusfi_label"),
            row.get("parent_name"),
        )
        if x
    ]


def _unique(pool: list[dict[str, Any]]) -> dict[str, Any]:
    by_parent = {n["parent_lei"]: n for n in pool}
    if len(by_parent) == 1:
        row = next(iter(by_parent.values()))
        return {"match": "unique", "id": row["parent_lei"], "institution": row}
    if not pool:
        return {"match": "unmatched"}
    return {
        "match": "ambiguous",
        "candidates": [
            {"name": h.get("parent_name") or h.get("fdic_name"), "parent_lei": h.get("parent_lei")}
            for h in list(by_parent.values())[:12]
        ],
        "candidate_count": len(by_parent),
        "reason": CLAIM_NAME,
    }


def resolve(raw: str) -> dict[str, Any]:
    q = (raw or "").strip()
    out: dict[str, Any] = {"q": q, "match": "empty", "not_a_score": True}
    if not q:
        return out
    data = load()
    nodes = list(data.get("nodes") or [])
    nq = _norm(q)
    compact = re.sub(r"[^A-Z0-9]+", "", q.upper())
    if re.fullmatch(r"[A-Z0-9]{20}", compact):
        hits = [n for n in nodes if compact in {n.get("lei"), n.get("parent_lei")}]
        out.update(_unique(hits))
        if out.get("match") != "empty":
            return out
    digits = re.sub(r"\D+", "", q)
    if digits:
        hits = [n for n in nodes if digits in {n.get("rssd"), n.get("cert"), n.get("qusfi_id")}]
        if hits:
            out.update(_unique(hits))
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
    out.update(_unique(exact or hits))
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
        body["id"] = inst["parent_lei"]
        body["word"] = "ON PARENT"
        body["halt"] = False
        body["claim"] = CLAIM_ON
        body["reason"] = CLAIM_ON
        body["institution"] = {
            "name": inst.get("lei_name") or inst.get("fdic_name"),
            "lei": inst.get("lei"),
            "parent_lei": inst.get("parent_lei"),
            "parent_name": inst.get("parent_name"),
            "rssd": inst.get("rssd"),
        }
        body["nodes"] = [
            {"id": inst.get("lei"), "kind": "charter", "label": inst.get("lei_name") or inst.get("fdic_name")},
            {"id": inst.get("parent_lei"), "kind": "ultimate_parent", "label": inst.get("parent_name")},
        ]
        body["edges"] = [{"src": inst.get("lei"), "dst": inst.get("parent_lei"), "rel": "ultimate_parent"}]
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
            "Whether this QUSFI charter uniquely has a reported GLEIF ultimate parent. "
            "Not a credit score. Not the Golden Copy."
        ),
        "as_of": data.get("as_of"),
        "count": data.get("count"),
        "sources": data.get("sources"),
        "urls": {
            "head": f"{base}/.well-known/parent.json" if base else "/.well-known/parent.json",
            "lookup": f"{base}/v1/parent" if base else "/v1/parent",
            "page": f"{base}/parent" if base else "/parent",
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
        fuse_id="fuse_parent",
        decision=str(word),
        job_id=str(body.get("id") or inst.get("parent_lei") or "parent"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word == "HALT" or bool(body.get("halt")),
            "verdict": word,
            "lei": str(inst.get("lei") or ""),
            "parent_lei": str(inst.get("parent_lei") or ""),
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
