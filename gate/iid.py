"""IID Quarterly Listing — surplus lines alien eligibility, not a rating.

Hashed NAIC International Insurers Department book. On the dated listing:
eligible for surplus lines placement under NRRA / Model 870. Off the book,
deleted this edition, or ambiguous: HALT. Not a CRIN passport. Not a JDX
recapture check. Not a QUSFI LOC issuer check.
"""
from __future__ import annotations

import json
import os
import re
import uuid
from typing import Any

SPEC = "gate-iid-v1"
CLAIM_OFF = (
    "This name is not on the hashed NAIC Quarterly Listing of Alien Insurers. "
    "NRRA / Model 870 surplus lines placement with a non-U.S. insurer or Lloyd's "
    "syndicate that is off this book is HALT. Not a rating."
)
CLAIM_NAME = (
    "The paste did not uniquely match one hashed IID label. That is HALT, not a score."
)
SCOPE = (
    "NAIC International Insurers Department Quarterly Listing of Alien Insurers. "
    "NRRA / Nonadmitted Insurance Model Act (#870) surplus lines eligibility for "
    "non-U.S. insurers and Lloyd's syndicates. Not a rating. Not a CRIN passport. "
    "Not a reciprocal-jurisdiction recapture check. Not a QUSFI LOC check."
)
NAME_RESOLVE = (
    "A name has to uniquely match one hashed IID company or syndicate. "
    "Ambiguous is HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "iid_lists.json")
_CACHE: dict[str, Any] | None = None


def load() -> dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        with open(_DATA, encoding="utf-8") as fh:
            _CACHE = json.load(fh)
    return _CACHE


def _norm(raw: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "", (raw or "").upper())


def _index() -> list[dict[str, Any]]:
    data = load()
    return list(data.get("companies") or []) + list(data.get("syndicates") or [])


def resolve(raw: str) -> dict[str, Any]:
    q = (raw or "").strip()
    out: dict[str, Any] = {"q": q, "match": "empty", "not_a_score": True}
    if not q:
        return out
    nq = _norm(q)
    digits = re.fullmatch(r"(?:SYNDICATE|LLOYDS|LLOYD)?\s*#?\s*(\d{3,5})\s*$", q, re.I)
    hits: list[dict[str, Any]] = []
    for row in _index():
        ids = {_norm(str(row.get("id") or ""))}
        if nq in ids:
            out["match"] = "unique"
            out["id"] = row["id"]
            out["institution"] = row
            return out
        if digits and str(row.get("syndicate") or "") == digits.group(1):
            hits.append(row)
            continue
        nl = _norm(str(row.get("name") or ""))
        if nq == nl:
            hits.append(row)
            continue
        if nq and (nq in nl or nl in nq) and min(len(nq), len(nl)) >= 8:
            hits.append(row)
    # unique by id
    uniq: dict[str, dict[str, Any]] = {}
    for h in hits:
        uniq[str(h.get("id"))] = h
    hits = list(uniq.values())
    if len(hits) == 1:
        row = hits[0]
        out["match"] = "unique"
        out["id"] = row["id"]
        out["institution"] = row
        return out
    out["match"] = "ambiguous" if hits else "unmatched"
    out["candidates"] = [
        {"id": h.get("id"), "name": h.get("name"), "syndicate": h.get("syndicate")}
        for h in hits[:12]
    ]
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
        "edition": data.get("edition"),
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
    body["id"] = inst.get("id")
    body["word"] = "ON LIST"
    body["halt"] = False
    body["qualified_via"] = inst.get("kind")
    body["institution"] = {
        "id": inst.get("id"),
        "name": inst.get("name"),
        "domicile": inst.get("domicile"),
        "kind": inst.get("kind"),
        "syndicate": inst.get("syndicate"),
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
        "edition": load().get("edition"),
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
            "Surplus lines alien eligibility. On the dated IID Quarterly Listing, "
            "or HALT. Not a rating."
        ),
        "as_of": data.get("as_of"),
        "edition": data.get("edition"),
        "company_count": len(data.get("companies") or []),
        "syndicate_count": len(data.get("syndicates") or []),
        "sources": data.get("sources"),
        "urls": {
            "head": f"{base}/.well-known/iid.json" if base else "/.well-known/iid.json",
            "lookup": f"{base}/v1/iid" if base else "/v1/iid",
            "page": f"{base}/iid" if base else "/iid",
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
        fuse_id="fuse_iid",
        decision=str(word),
        job_id=str(body.get("id") or (body.get("result") or {}).get("id") or "iid"),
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
