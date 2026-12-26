"""FDIC failed-bank book — closed charter is HALT, not a credit score.

Hashed FDIC Failed Bank List since 1 October 2000. A unique hit is HALT:
that charter is closed. Off the book is not a finding that the name is safe.
Not a QUSFI LOC check. Not a G-SIB bucket.
"""
from __future__ import annotations

import json
import os
import re
import uuid
from typing import Any

SPEC = "gate-fail-v1"
CLAIM_HIT = (
    "This name is on the hashed FDIC Failed Bank List. The insured charter "
    "was closed. Treating it as a living issuer is HALT. Not a credit score."
)
CLAIM_OFF = (
    "This name is not on the hashed FDIC Failed Bank List. That is not a "
    "finding that the name is safe, open, or a QUSFI LOC issuer. Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match one hashed failed-bank label. That is HALT, not a pick-list."
)
SCOPE = (
    "FDIC list of insured banks that failed since 1 October 2000. On this book "
    "the charter is closed. That is HALT for treating the name as a living issuer. "
    "Not a credit score. Not a QUSFI LOC check. Not on this book is not a finding "
    "that the name is safe."
)
NAME_RESOLVE = (
    "A name or FDIC cert has to uniquely match one hashed failed bank. "
    "Ambiguous is HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "fail_lists.json")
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
    digits = re.sub(r"\D+", "", q)
    if digits and 3 <= len(digits) <= 6:
        hits_c = [b for b in data.get("banks") or [] if b.get("cert") == digits]
        if len(hits_c) == 1:
            row = hits_c[0]
            out["match"] = "unique"
            out["id"] = row["cert"]
            out["institution"] = row
            return out
        if len(hits_c) > 1:
            out["match"] = "ambiguous"
            out["candidates"] = [{"name": h["name"], "cert": h["cert"]} for h in hits_c[:12]]
            out["candidate_count"] = len(hits_c)
            out["reason"] = CLAIM_NAME
            return out
    hits: list[dict[str, Any]] = []
    for row in data.get("banks") or []:
        nl = _norm(row["name"])
        if nq == nl:
            out["match"] = "unique"
            out["id"] = row["cert"]
            out["institution"] = row
            return out
        if nq and (nq in nl or nl in nq) and min(len(nq), len(nl)) >= 6:
            hits.append(row)
    if len(hits) == 1:
        row = hits[0]
        out["match"] = "unique"
        out["id"] = row["cert"]
        out["institution"] = row
        return out
    out["match"] = "ambiguous" if hits else "unmatched"
    out["candidates"] = [{"name": h["name"], "cert": h["cert"]} for h in hits[:12]]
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
    if found.get("match") == "unique":
        inst = found["institution"]
        body["id"] = inst["cert"]
        body["word"] = "HALT"
        body["halt"] = True
        body["on_failed_list"] = True
        body["claim"] = CLAIM_HIT
        body["reason"] = CLAIM_HIT
        body["institution"] = {
            "name": inst["name"],
            "cert": inst["cert"],
            "city": inst.get("city"),
            "state": inst.get("state"),
            "closed": inst.get("closed"),
            "acquirer": inst.get("acquirer"),
        }
        return body
    body["name_resolve"] = found
    body["on_failed_list"] = False
    if found.get("match") == "unmatched":
        body["word"] = "NOT ON BOOK"
        body["halt"] = False
        body["claim"] = CLAIM_OFF
        body["reason"] = CLAIM_OFF
        return body
    body["error"] = found.get("match") or "unmatched"
    body["word"] = "HALT"
    body["halt"] = True
    body["claim"] = found.get("reason") or CLAIM_NAME
    body["reason"] = body["claim"]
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
            "Whether this insured charter is on the hashed FDIC failed-bank list. "
            "Closed is HALT. Not on the book is not a pass. Not a credit score."
        ),
        "as_of": data.get("as_of"),
        "count": len(data.get("banks") or []),
        "sources": data.get("sources"),
        "urls": {
            "head": f"{base}/.well-known/fail.json" if base else "/.well-known/fail.json",
            "lookup": f"{base}/v1/fail" if base else "/v1/fail",
            "page": f"{base}/fail" if base else "/fail",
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
        fuse_id="fuse_fail",
        decision=str(word),
        job_id=str(body.get("id") or inst.get("cert") or "fail"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word == "HALT" or bool(body.get("halt")),
            "verdict": word,
            "list_as_of": str(load().get("as_of") or ""),
            "cert": inst.get("cert"),
            "closed": inst.get("closed"),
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
