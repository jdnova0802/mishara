"""GLEIF registrationStatus vs QUSFI — not a credit score.

Finding, not the Golden Copy. Unique QUSFI ON LIST with a unique LEI is
ISSUED or LAPSED. Ambiguous is HALT. Off QUSFI or no unique LEI is
NOT ON BOOK.
"""
from __future__ import annotations

import json
import os
import uuid
from typing import Any

try:
    from gate import qusfi as qusfi_mod
except ImportError:
    import qusfi as qusfi_mod

SPEC = "gate-lei-v1"
CLAIM_ISSUED = (
    "This paste uniquely matches a hashed QUSFI issuer and a unique GLEIF LEI "
    "whose registrationStatus is ISSUED. That is ISSUED, not a score."
)
CLAIM_LAPSED = (
    "This paste uniquely matches a hashed QUSFI issuer and a unique GLEIF LEI "
    "whose registrationStatus is LAPSED. The renewal date passed. That is LAPSED, "
    "not a pick-list. Not a credit score."
)
CLAIM_OFF = (
    "This paste is not uniquely on the current QUSFI book, or it has no unique LEI, "
    "so registrationStatus cannot be read. That is NOT ON BOOK, not a pass. Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match one hashed QUSFI issuer. That is HALT, not a pick-list."
)
CLAIM_OTHER = (
    "This paste uniquely matches a hashed QUSFI issuer and a unique GLEIF LEI, "
    "but registrationStatus is not ISSUED or LAPSED. That is HALT, not a score."
)
SCOPE = (
    "Finding, not a list: unique QUSFI ON LIST versus GLEIF registrationStatus. "
    "Unique LEI ISSUED is ISSUED. Unique LEI LAPSED is LAPSED. Ambiguous is HALT. "
    "Off QUSFI or no unique LEI is NOT ON BOOK. Not a credit score. Not the Golden Copy."
)
NAME_RESOLVE = (
    "A name or ABA has to uniquely match one hashed QUSFI issuer on the current book. "
    "Ambiguous is HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "lei_lists.json")
_CACHE: dict[str, Any] | None = None


def load() -> dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        with open(_DATA, encoding="utf-8") as fh:
            _CACHE = json.load(fh)
    return _CACHE


def _by_qusfi_id() -> dict[str, dict[str, Any]]:
    data = load()
    return {str(n.get("qusfi_id")): n for n in (data.get("nodes") or [])}


def lookup(ident: str) -> dict[str, Any]:
    q = (ident or "").strip()
    box = qusfi_mod.public_box(q)
    found = dict(box.get("result") or {})
    data = load()
    gleif_as = str(data.get("as_of") or "")
    qusfi_as = str(box.get("current_as_of") or qusfi_mod.CURRENT_AS_OF)
    body: dict[str, Any] = {
        "spec": SPEC,
        "q": q,
        "as_of": f"{gleif_as}/{qusfi_as}",
        "scope": SCOPE,
        "not_a_score": True,
        "their_production": False,
        "qusfi_word": box.get("word"),
        "name_resolve": found.get("name_resolve") or box.get("name_resolve") or {},
    }
    word = box.get("word")
    nr = body["name_resolve"] if isinstance(body["name_resolve"], dict) else {}
    match = nr.get("match") or found.get("error")
    if match == "ambiguous":
        body["error"] = "ambiguous"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = CLAIM_NAME
        body["reason"] = CLAIM_NAME
        return body
    if word != "ON LIST" or match != "unique":
        body["word"] = "NOT ON BOOK"
        body["halt"] = False
        body["claim"] = CLAIM_OFF
        body["reason"] = CLAIM_OFF
        return body
    nr_inst = nr.get("institution") if isinstance(nr, dict) else {}
    inst = found.get("institution") or nr_inst or found
    if not isinstance(inst, dict):
        inst = {}
    qid = str(found.get("id") or inst.get("id") or nr.get("id") or "")
    qusfi_name = inst.get("label") or inst.get("name")
    body["id"] = qid
    node = _by_qusfi_id().get(qid)
    if not node:
        body["word"] = "NOT ON BOOK"
        body["halt"] = False
        body["claim"] = CLAIM_OFF
        body["reason"] = CLAIM_OFF
        body["institution"] = {"name": qusfi_name, "qusfi_id": qid}
        return body
    status = str(node.get("registration_status") or "")
    body["institution"] = {
        "name": node.get("lei_name") or qusfi_name,
        "qusfi_id": qid,
        "lei": node.get("lei"),
        "registration_status": status,
        "entity_status": node.get("entity_status"),
        "next_renewal": node.get("next_renewal"),
    }
    if status == "ISSUED":
        body["word"] = "ISSUED"
        body["halt"] = False
        body["claim"] = CLAIM_ISSUED
        body["reason"] = CLAIM_ISSUED
        return body
    if status == "LAPSED":
        body["word"] = "LAPSED"
        body["halt"] = True
        body["claim"] = CLAIM_LAPSED
        body["reason"] = CLAIM_LAPSED
        return body
    body["word"] = "HALT"
    body["halt"] = True
    body["claim"] = CLAIM_OTHER
    body["reason"] = CLAIM_OTHER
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
    out["halt"] = found.get("word") in {"HALT", "LAPSED"}
    out["claim"] = found.get("claim")
    return out


def head(public_url: str = "") -> dict[str, Any]:
    data = load()
    base = (public_url or "").rstrip("/")
    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": (
            "Whether this paste is a hashed QUSFI issuer with a unique GLEIF LEI that is ISSUED or LAPSED. "
            "Not a credit score. Not the Golden Copy."
        ),
        "as_of": f"{data.get('as_of')}/{data.get('qusfi_as_of')}",
        "count": len(data.get("nodes") or []),
        "sources": data.get("sources") or {},
        "urls": {
            "head": f"{base}/.well-known/lei.json" if base else "/.well-known/lei.json",
            "lookup": f"{base}/v1/lei" if base else "/v1/lei",
            "page": f"{base}/lei" if base else "/lei",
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
        fuse_id="fuse_lei",
        decision=str(word),
        job_id=str(body.get("id") or inst.get("lei") or "lei"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word in {"HALT", "LAPSED"} or bool(body.get("halt")),
            "verdict": word,
            "lei": str(inst.get("lei") or ""),
            "registration_status": str(inst.get("registration_status") or ""),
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
