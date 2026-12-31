"""FSB G-SIB book — extra CET1 bucket, not a credit score.

Hashed 2026 Financial Stability Board list. On the book: ON LIST with bucket
and HLA percent from 1 January 2028. Off the book or ambiguous: HALT.
Not a rating. Not a QUSFI LOC check.
"""
from __future__ import annotations

import json
import os
import re
import uuid
from typing import Any

SPEC = "gate-gsib-v1"
CLAIM_OFF = (
    "This name is not on the hashed 2026 FSB G-SIB list. It does not carry a "
    "G-SIB higher-loss-absorbency bucket or the TLAC standard that attaches to "
    "that list. Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match one hashed G-SIB label. That is HALT, not a score."
)
SCOPE = (
    "Financial Stability Board 2026 list of global systemically important banks. "
    "Bucket is additional CET1 as a percentage of risk-weighted assets from "
    "1 January 2028. Not a credit score. Not a rating. Not a QUSFI LOC check."
)
NAME_RESOLVE = (
    "A name has to uniquely match one hashed G-SIB. Ambiguous is HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "gsib_lists.json")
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
        if nq and (nq in nl or nl in nq) and min(len(nq), len(nl)) >= 4:
            hits.append(row)
    if len(hits) == 1:
        row = hits[0]
        out["match"] = "unique"
        out["id"] = row["name"]
        out["institution"] = row
        return out
    out["match"] = "ambiguous" if hits else "unmatched"
    out["candidates"] = [{"name": h["name"], "bucket": h["bucket"]} for h in hits[:12]]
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
        "hla_from": data.get("hla_from"),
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
    body["bucket"] = inst["bucket"]
    body["hla_pct"] = inst["hla_pct"]
    body["source_url"] = (data.get("sources") or {}).get("pdf")
    body["institution"] = {
        "name": inst["name"],
        "bucket": inst["bucket"],
        "hla_pct": inst["hla_pct"],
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
        "hla_from": load().get("hla_from"),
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
            "G-SIB bucket on the hashed FSB list. Extra CET1 from 1 January 2028. "
            "Not a credit score."
        ),
        "as_of": data.get("as_of"),
        "hla_from": data.get("hla_from"),
        "count": len(data.get("banks") or []),
        "sources": data.get("sources"),
        "urls": {
            "head": f"{base}/.well-known/gsib.json" if base else "/.well-known/gsib.json",
            "lookup": f"{base}/v1/gsib" if base else "/v1/gsib",
            "page": f"{base}/gsib" if base else "/gsib",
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
        fuse_id="fuse_gsib",
        decision=str(word),
        job_id=str(body.get("id") or (body.get("result") or {}).get("id") or "gsib"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word == "HALT" or bool(body.get("halt")),
            "verdict": word,
            "list_as_of": str(load().get("as_of") or ""),
            "bucket": body.get("bucket") or (body.get("result") or {}).get("bucket"),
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
