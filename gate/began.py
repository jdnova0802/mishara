"""Google Cloud header start vs addendum start — not a credit score.

Finding, not a status dashboard. Unique incident J5ia5t9p3g9Q5Wi7r8Ev is
MISMATCH when the header says the incident began at 07:42 and the addendum
says 07:41. Ambiguous is HALT. Off this join is NOT ON BOOK.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
import uuid
from typing import Any

SPEC = "gate-began-v1"
CLAIM_MATCH = (
    "This paste uniquely matches one public Google Cloud incident, and the header "
    "start agrees with the addendum start. That is MATCH, not a score."
)
CLAIM_MISMATCH = (
    "This paste uniquely matches incident J5ia5t9p3g9Q5Wi7r8Ev. The header says the "
    "incident began at 2026-09-01 07:42 US/Pacific. The 29 Sep 2026 addendum says "
    "between 07:41 and 11:52. That is MISMATCH, not a pick-list. Not a credit score."
)
CLAIM_OFF = (
    "This paste is not uniquely on this Google Cloud header versus addendum join, "
    "so the two public starts cannot be compared. That is NOT ON BOOK, not a pass. "
    "Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match one incident on this join. That is HALT, "
    "not a pick-list."
)
SCOPE = (
    "Finding, not a list: Google Cloud incident header start versus addendum start "
    "for one unique public incident. Unique J5ia5t9p3g9Q5Wi7r8Ev with header 07:42 "
    "and addendum 07:41 is MISMATCH. Ambiguous is HALT. Off this join is NOT ON BOOK. "
    "Not a status dashboard. Not a credit score."
)
NAME_RESOLVE = (
    "An incident ID or URL has to uniquely match one row on this join. Google, GCP, "
    "and status are HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "began_lists.json")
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
    return re.sub(r"[^A-Z0-9]+", "", s)


def clocks_same(header_start: str, addendum_start: str) -> bool:
    a = _fold(header_start)
    b = _fold(addendum_start)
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
            for a in ([node.get("id"), node.get("label")] + list(node.get("aliases") or []))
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
            "incident_url": data.get("incident_url"),
            "timezone": data.get("timezone"),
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
    header_start = str(node.get("header_start") or "")
    addendum_start = str(node.get("addendum_start") or "")
    same = clocks_same(header_start, addendum_start)
    word = "MATCH" if same else "MISMATCH"
    body["id"] = node.get("id")
    body["word"] = word
    body["halt"] = not same
    body["claim"] = CLAIM_MATCH if same else CLAIM_MISMATCH
    body["reason"] = body["claim"]
    body["institution"] = {
        "name": node.get("label"),
        "incident_id": node.get("id"),
        "header_start": header_start,
        "addendum_start": addendum_start,
        "ended": node.get("ended"),
        "gke_window": node.get("gke_window"),
        "header_quote": node.get("header_quote"),
        "addendum_quote": node.get("addendum_quote"),
        "incident_url": data.get("incident_url"),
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
            "Whether this paste uniquely matches a Google Cloud incident whose "
            "header start agrees with the addendum start. Not a credit score. "
            "Not a status dashboard."
        ),
        "as_of": data.get("as_of"),
        "count": len(data.get("nodes") or []),
        "sources": data.get("sources") or {},
        "urls": {
            "head": f"{base}/.well-known/began.json" if base else "/.well-known/began.json",
            "lookup": f"{base}/v1/began" if base else "/v1/began",
            "page": f"{base}/began" if base else "/began",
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
        fuse_id="fuse_began",
        decision=str(word),
        job_id=str(body.get("id") or inst.get("incident_id") or "began"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word in {"HALT", "MISMATCH"} or bool(body.get("halt")),
            "verdict": word,
            "header_start": str(inst.get("header_start") or ""),
            "addendum_start": str(inst.get("addendum_start") or ""),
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
