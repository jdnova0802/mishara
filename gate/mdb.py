"""Basel 0% MDB book — CRE20.14 footnote 8, not a credit score.

Hashed BIS list of multilateral development banks eligible for a 0% risk
weight. Unique name: ON LIST. Off the book or not unique: HALT. IMF, New
Development Bank, and Afreximbank are not on this book. Not a QUSFI LOC
check. Not an OFAC screen.
"""
from __future__ import annotations

import json
import os
import re
import uuid
from typing import Any

SPEC = "gate-mdb-v1"
CLAIM_OFF = (
    "This name is not on the hashed Basel CRE20.14 0% MDB book. It is not a "
    "multilateral development bank eligible for a 0% risk weight. IMF, New "
    "Development Bank, and Afreximbank are not on this book. Not a credit score. "
    "Not an OFAC screen. Not a finding that a letter is genuine."
)
CLAIM_NAME = (
    "The paste did not uniquely match one hashed 0% MDB. That is HALT, not a pick-list."
)
SCOPE = (
    "Basel Committee CRE20.14 footnote 8 as of 2026-11-30, including IDB Invest. "
    "A unique name on the hashed 0% MDB book is ON LIST. Off the book or not unique "
    "is HALT. Not a credit score. Not a QUSFI LOC check. Not an OFAC screen."
)
NAME_RESOLVE = (
    "A name has to uniquely match one hashed 0% MDB. Ambiguous is HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "mdb_lists.json")
_CACHE: dict[str, Any] | None = None


def load() -> dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        with open(_DATA, encoding="utf-8") as fh:
            _CACHE = json.load(fh)
    return _CACHE


def _norm(raw: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "", (raw or "").upper())


def resolve(raw: str) -> dict[str, Any]:
    q = (raw or "").strip()
    out: dict[str, Any] = {"q": q, "match": "empty", "not_a_score": True}
    if not q:
        return out
    data = load()
    nq = _norm(q)
    aliases = {_norm(k): v for k, v in (data.get("aliases") or {}).items()}
    if nq in aliases:
        name = aliases[nq]
        row = next(b for b in data["banks"] if b["name"] == name)
        out["match"] = "unique"
        out["id"] = name
        out["institution"] = row
        return out
    hits: list[dict[str, Any]] = []
    for row in data.get("banks") or []:
        nl = _norm(row["name"])
        if nq == nl:
            out["match"] = "unique"
            out["id"] = row["name"]
            out["institution"] = row
            return out
        if nq and (nq in nl or nl in nq) and min(len(nq), len(nl)) >= 5:
            hits.append(row)
    if len(hits) == 1:
        row = hits[0]
        out["match"] = "unique"
        out["id"] = row["name"]
        out["institution"] = row
        return out
    out["match"] = "ambiguous" if hits else "unmatched"
    out["candidates"] = [{"name": h["name"]} for h in hits[:12]]
    out["candidate_count"] = len(hits)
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
    }
    if found.get("match") != "unique":
        body["error"] = found.get("match") or "unmatched"
        body["name_resolve"] = found
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = found.get("reason") or CLAIM_OFF
        body["reason"] = body["claim"]
        if found.get("match") == "unmatched":
            body["claim"] = CLAIM_OFF
            body["reason"] = CLAIM_OFF
        return body
    inst = found["institution"]
    body["id"] = inst["name"]
    body["word"] = "ON LIST"
    body["halt"] = False
    body["institution"] = {"name": inst["name"]}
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
            "Whether this name is a hashed Basel CRE20.14 0% multilateral development bank. "
            "Not a credit score."
        ),
        "as_of": data.get("as_of"),
        "count": len(data.get("banks") or []),
        "sources": data.get("sources"),
        "urls": {
            "head": f"{base}/.well-known/mdb.json" if base else "/.well-known/mdb.json",
            "lookup": f"{base}/v1/mdb" if base else "/v1/mdb",
            "page": f"{base}/mdb" if base else "/mdb",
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
    event_id = db_mod.record_bind_event(
        fuse_id="fuse_mdb",
        decision=str(word),
        job_id=str(body.get("id") or (body.get("result") or {}).get("id") or "mdb"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word == "HALT" or bool(body.get("halt")),
            "verdict": word,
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
