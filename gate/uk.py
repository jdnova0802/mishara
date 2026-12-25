"""OpenAI Help vs EU Terms UK provider — not a credit score.

Finding, not a catalog. Unique UK residence is MISMATCH when Help is silent
on the UK provider and EU Terms name OpenAI OpCo, LLC. Unique EEA or
Switzerland is MATCH when both pages name Ireland Ltd. Ambiguous is HALT.
Off this join is NOT ON BOOK.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
import uuid
from typing import Any

SPEC = "gate-uk-v1"
CLAIM_MATCH = (
    "This paste uniquely matches one residence on OpenAI's EU Terms of Use and "
    "Help Center summary, and those two public pages name the same provider. "
    "That is MATCH, not a score."
)
CLAIM_MISMATCH = (
    "This paste uniquely matches the UK residence. EU Terms name OpenAI OpCo, LLC "
    "as the UK provider. The Help Center names OpenAI Ireland Limited for the EEA "
    "and Switzerland and is silent on the UK. That is MISMATCH, not a pick-list. "
    "Not a credit score."
)
CLAIM_OFF = (
    "This paste is not uniquely on this OpenAI Help versus EU Terms join, so the "
    "two public providers cannot be compared. That is NOT ON BOOK, not a pass. "
    "Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match one residence on this join. That is HALT, "
    "not a pick-list."
)
SCOPE = (
    "Finding, not a list: OpenAI EU Terms of Use versus Help Center provider "
    "summary for one unique residence. Unique UK with Help silent and Terms naming "
    "OpCo is MISMATCH. Unique EEA or Switzerland with both naming Ireland Ltd is "
    "MATCH. Ambiguous is HALT. Off this join is NOT ON BOOK. Not a catalog. "
    "Not a credit score."
)
NAME_RESOLVE = (
    "A residence, entity, or company number has to uniquely match one row on this "
    "join. OpenAI, Europe, and Help are HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "uk_lists.json")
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


def providers_same(terms_entity: str, help_entity: str) -> bool:
    a = _fold(terms_entity)
    b = _fold(help_entity)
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
                [node.get("id"), node.get("label"), node.get("residence"), node.get("terms_entity")]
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
            "terms_url": data.get("terms_url"),
            "help_url": data.get("help_url"),
            "terms_updated": data.get("terms_updated"),
            "help_updated": data.get("help_updated"),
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
    terms_entity = str(node.get("terms_entity") or "")
    help_entity = str(node.get("help_entity") or "")
    same = providers_same(terms_entity, help_entity)
    word = "MATCH" if same else "MISMATCH"
    body["id"] = node.get("id")
    body["word"] = word
    body["halt"] = not same
    body["claim"] = CLAIM_MATCH if same else CLAIM_MISMATCH
    body["reason"] = body["claim"]
    body["institution"] = {
        "name": node.get("label"),
        "residence": node.get("residence"),
        "terms_entity": terms_entity,
        "help_entity": help_entity or "(Help silent)",
        "terms_quote": node.get("terms_quote"),
        "help_quote": node.get("help_quote"),
        "terms_url": data.get("terms_url"),
        "help_url": data.get("help_url"),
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
            "Whether this paste uniquely matches a residence whose OpenAI EU Terms "
            "provider agrees with the Help Center summary. Not a credit score. "
            "Not a catalog."
        ),
        "as_of": data.get("as_of"),
        "count": len(data.get("nodes") or []),
        "sources": data.get("sources") or {},
        "urls": {
            "head": f"{base}/.well-known/uk.json" if base else "/.well-known/uk.json",
            "lookup": f"{base}/v1/uk" if base else "/v1/uk",
            "page": f"{base}/uk" if base else "/uk",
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
        fuse_id="fuse_uk",
        decision=str(word),
        job_id=str(body.get("id") or inst.get("residence") or "uk"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word in {"HALT", "MISMATCH"} or bool(body.get("halt")),
            "verdict": word,
            "terms_entity": str(inst.get("terms_entity") or ""),
            "help_entity": str(inst.get("help_entity") or ""),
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
