"""CHIPS book — high-value USD participant, not a credit score.

Hashed The Clearing House CHIPS participant directory. Unique routing
number or name: ON LIST. Off the book or not unique: HALT. Not a Fedwire
membership check. Not a QUSFI LOC check.
"""
from __future__ import annotations

import json
import os
import re
import uuid
from typing import Any

SPEC = "gate-chips-v1"
CLAIM_OFF = (
    "This name is not on the hashed CHIPS participant book. It is not a direct "
    "CHIPS settler for high-value USD. Not a credit score. Not a Fedwire check."
)
CLAIM_NAME = (
    "The paste did not uniquely match one hashed CHIPS participant. That is HALT, not a pick-list."
)
SCOPE = (
    "The Clearing House Interbank Payments System (CHIPS) direct participants. "
    "High-value USD. A unique CHIPS routing number or name on the hashed book is "
    "ON LIST. Off the book or not unique is HALT. Not a credit score. Not a "
    "Fedwire membership check. Not a QUSFI LOC check."
)
NAME_RESOLVE = (
    "A CHIPS routing number or name has to uniquely match one hashed participant. "
    "Ambiguous is HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "chips_lists.json")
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
    digits = re.sub(r"\D+", "", q)
    if len(digits) == 4:
        hits = [b for b in data.get("banks") or [] if digits in (b.get("chips_ids") or [])]
        if len(hits) == 1:
            row = hits[0]
            out["match"] = "unique"
            out["id"] = digits
            out["institution"] = row
            return out
    nq = _norm(q)
    aliases = {_norm(k): v for k, v in (data.get("aliases") or {}).items()}
    if nq in aliases:
        name = aliases[nq]
        row = next(b for b in data["banks"] if b["name"] == name)
        out["match"] = "unique"
        out["id"] = (row.get("chips_ids") or [name])[0]
        out["institution"] = row
        return out
    hits: list[dict[str, Any]] = []
    for row in data.get("banks") or []:
        nl = _norm(row["name"])
        if nq == nl:
            out["match"] = "unique"
            out["id"] = (row.get("chips_ids") or [row["name"]])[0]
            out["institution"] = row
            return out
        if nq and (nq in nl or nl in nq) and min(len(nq), len(nl)) >= 4:
            hits.append(row)
    if len(hits) == 1:
        row = hits[0]
        out["match"] = "unique"
        out["id"] = (row.get("chips_ids") or [row["name"]])[0]
        out["institution"] = row
        return out
    out["match"] = "ambiguous" if hits else "unmatched"
    out["candidates"] = [{"name": h["name"], "chips_ids": h.get("chips_ids")} for h in hits[:12]]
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
    body["id"] = found.get("id") or inst["name"]
    body["word"] = "ON LIST"
    body["halt"] = False
    body["chips_ids"] = inst.get("chips_ids")
    body["institution"] = {
        "name": inst["name"],
        "chips_ids": inst.get("chips_ids"),
        "country": inst.get("country"),
    }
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
    banks = data.get("banks") or []
    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": (
            "Whether this name is a hashed CHIPS direct participant for high-value USD. "
            "Not a credit score."
        ),
        "as_of": data.get("as_of"),
        "count": sum(len(b.get("chips_ids") or []) for b in banks),
        "sources": data.get("sources"),
        "urls": {
            "head": f"{base}/.well-known/chips.json" if base else "/.well-known/chips.json",
            "lookup": f"{base}/v1/chips" if base else "/v1/chips",
            "page": f"{base}/chips" if base else "/chips",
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
        fuse_id="fuse_chips",
        decision=str(word),
        job_id=str(body.get("id") or (body.get("result") or {}).get("id") or "chips"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word == "HALT" or bool(body.get("halt")),
            "verdict": word,
            "list_as_of": str(load().get("as_of") or ""),
            "chips_ids": body.get("chips_ids") or (body.get("result") or {}).get("chips_ids"),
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
