"""Stripe, Inc. vs Stripe, LLC on the consumer contracting page — not a credit score.

Finding, not a catalog. Unique Financial Connections is MISMATCH when the
consumer page names Stripe, Inc. and the SSA / legal-process guide name
Stripe, LLC after the January 2026 conversion. Unique Link is MATCH when
both name Stripe, LLC. Ambiguous is HALT. Off this join is NOT ON BOOK.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
import uuid
from typing import Any

SPEC = "gate-inc-v1"
CLAIM_MATCH = (
    "This paste uniquely matches one Stripe consumer product, and the consumer "
    "contracting-entity page names the same US entity as the Services Agreement. "
    "That is MATCH, not a score."
)
CLAIM_MISMATCH = (
    "This paste uniquely matches US Financial Connections. The consumer page names "
    "Stripe, Inc., a U.S. corporation. The legal-process guide and SSA name Stripe, "
    "LLC after the January 2026 conversion, and the sub-processor list says Stripe, "
    "Inc. no longer exists. That is MISMATCH, not a pick-list. Not a credit score."
)
CLAIM_OFF = (
    "This paste is not uniquely on this Stripe, Inc. versus Stripe, LLC join, so the "
    "two public entities cannot be compared. That is NOT ON BOOK, not a pass. "
    "Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match one Stripe consumer product on this join. "
    "That is HALT, not a pick-list."
)
SCOPE = (
    "Finding, not a list: Stripe consumer contracting-entity page versus Stripe "
    "Services Agreement / legal-process guide for one unique US product. Unique "
    "Financial Connections with the consumer page naming Inc and the SSA naming LLC "
    "is MISMATCH. Unique Link with both naming LLC is MATCH. Ambiguous is HALT. "
    "Off this join is NOT ON BOOK. Not a catalog. Not a credit score."
)
NAME_RESOLVE = (
    "A product or entity has to uniquely match one row on this join. Stripe is HALT, "
    "not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "inc_lists.json")
_CACHE: dict[str, Any] | None = None


def load() -> dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        with open(_DATA, encoding="utf-8") as fh:
            _CACHE = json.load(fh)
    return _CACHE


def _fold(raw: str) -> str:
    s = unicodedata.normalize("NFKD", raw or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).upper()
    s = s.replace("&", " AND ")
    s = s.replace("LIMITED", "LTD")
    s = s.replace("INCORPORATED", "INC")
    s = s.replace("CORPORATION", "CORP")
    s = s.replace("COMPANY", "CO")
    return re.sub(r"[^A-Z0-9]+", "", s)


def entities_same(page_entity: str, book_entity: str) -> bool:
    a = _fold(page_entity)
    b = _fold(book_entity)
    if not a or not b:
        return False
    return a == b


def resolve(raw: str) -> dict[str, Any]:
    q = (raw or "").strip()
    out: dict[str, Any] = {"q": q, "match": "empty", "not_a_score": True}
    if not q:
        return out
    data = load()
    nq = _fold(q)
    if not nq:
        out["match"] = "unmatched"
        return out
    shared = {_fold(a) for a in (data.get("shared_halt_aliases") or []) if a}
    if nq in shared:
        out["match"] = "ambiguous"
        out["reason"] = CLAIM_NAME
        return out
    hits: list[dict[str, Any]] = []
    seen: set[str] = set()
    for node in data.get("nodes") or []:
        aliases = [
            _fold(a)
            for a in (
                [node.get("id"), node.get("label"), node.get("product"), node.get("page_entity")]
                + list(node.get("aliases") or [])
            )
            if a
        ]
        if nq in aliases:
            nid = str(node.get("id"))
            if nid not in seen:
                seen.add(nid)
                hits.append(node)
    if len(hits) == 1:
        row = hits[0]
        out["match"] = "unique"
        out["id"] = row.get("id")
        out["institution"] = row
        return out
    if not hits:
        out["match"] = "unmatched"
        return out
    out["match"] = "ambiguous"
    out["reason"] = CLAIM_NAME
    out["candidate_count"] = len(hits)
    return out


def lookup(ident: str) -> dict[str, Any]:
    q = (ident or "").strip()
    nr = resolve(q)
    data = load()
    body: dict[str, Any] = {
        "spec": SPEC,
        "q": q,
        "as_of": str(data.get("as_of") or ""),
        "scope": SCOPE,
        "not_a_score": True,
        "their_production": False,
        "name_resolve": nr,
        "sources": {
            "consumer_url": data.get("consumer_url"),
            "book_url": data.get("book_url"),
            "ssa_url": data.get("ssa_url"),
            "affiliates_url": data.get("affiliates_url"),
            "conversion": data.get("conversion"),
        },
    }
    match = nr.get("match")
    if match == "ambiguous":
        body["error"] = "ambiguous"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = CLAIM_NAME
        body["reason"] = CLAIM_NAME
        return body
    if match != "unique":
        body["word"] = "NOT ON BOOK"
        body["halt"] = False
        body["claim"] = CLAIM_OFF
        body["reason"] = CLAIM_OFF
        return body
    node = nr.get("institution") or {}
    page_entity = str(node.get("page_entity") or "")
    book_entity = str(node.get("book_entity") or "")
    same = entities_same(page_entity, book_entity)
    word = "MATCH" if same else "MISMATCH"
    body["id"] = node.get("id")
    body["word"] = word
    body["halt"] = not same
    body["claim"] = CLAIM_MATCH if same else CLAIM_MISMATCH
    body["reason"] = body["claim"]
    body["institution"] = {
        "name": node.get("label"),
        "product": node.get("product"),
        "page_entity": page_entity,
        "book_entity": book_entity,
        "page_quote": node.get("page_quote"),
        "book_quote": node.get("book_quote"),
        "consumer_url": data.get("consumer_url"),
        "book_url": data.get("book_url"),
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
    out["halt"] = found.get("word") in {"HALT", "MISMATCH"}
    out["claim"] = found.get("claim")
    return out


def head(public_url: str = "") -> dict[str, Any]:
    data = load()
    base = (public_url or "").rstrip("/")
    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": (
            "Whether this paste uniquely matches a Stripe consumer product whose "
            "contracting-entity page agrees with Stripe, LLC after conversion. "
            "Not a credit score. Not a catalog."
        ),
        "as_of": data.get("as_of"),
        "count": len(data.get("nodes") or []),
        "sources": data.get("sources") or {},
        "urls": {
            "head": f"{base}/.well-known/inc.json" if base else "/.well-known/inc.json",
            "lookup": f"{base}/v1/inc" if base else "/v1/inc",
            "page": f"{base}/inc" if base else "/inc",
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
        fuse_id="fuse_inc",
        decision=str(word),
        job_id=str(body.get("id") or inst.get("product") or "inc"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word in {"HALT", "MISMATCH"} or bool(body.get("halt")),
            "verdict": word,
            "page_entity": str(inst.get("page_entity") or ""),
            "book_entity": str(inst.get("book_entity") or ""),
            "list_as_of": str(body.get("as_of") or ""),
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
