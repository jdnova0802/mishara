"""GLEIF reporting exception vs FDIC named parent — not a credit score.

Finding, not the Golden Copy. Unique QUSFI with a unique LEI that filed a
GLEIF ultimate-parent reporting exception, and an FDIC named high holder, is
EXCEPTION. Unique on both hops with a reported GLEIF parent is NAMED.
Ambiguous is HALT. Off either hop is NOT ON BOOK.
"""
from __future__ import annotations

import json
import os
import uuid
from typing import Any

try:
    from gate import lei as lei_mod
    from gate import qusfi as qusfi_mod
    from gate import tree as tree_mod
except ImportError:
    import lei as lei_mod
    import qusfi as qusfi_mod
    import tree as tree_mod

SPEC = "gate-exception-v1"
CLAIM_EXCEPTION = (
    "This paste uniquely matches a hashed QUSFI issuer with a unique GLEIF LEI "
    "that filed an ultimate-parent reporting exception, and FDIC names a high holder. "
    "That is EXCEPTION, not a pick-list. Not a credit score."
)
CLAIM_NAMED = (
    "This paste uniquely matches a hashed QUSFI issuer with a unique GLEIF LEI "
    "that reports an ultimate parent, and FDIC names a high holder. That is NAMED, "
    "not a score."
)
CLAIM_OFF = (
    "This paste is not unique on both hops, so a GLEIF reporting exception cannot "
    "be read against an FDIC named parent. That is NOT ON BOOK, not a pass. Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match one hashed QUSFI issuer. That is HALT, not a pick-list."
)
SCOPE = (
    "Finding, not a list: unique QUSFI ON LIST versus GLEIF ultimate-parent reporting "
    "exception versus an FDIC named high holder. Unique on both hops with an exception "
    "is EXCEPTION. Unique on both hops with a reported GLEIF parent is NAMED. Ambiguous "
    "is HALT. Off either hop is NOT ON BOOK. Not a credit score. Not the Golden Copy."
)
NAME_RESOLVE = (
    "A name or ABA has to uniquely match one hashed QUSFI issuer on the current book. "
    "Ambiguous is HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "exception_lists.json")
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
    tree_as = str(data.get("tree_as_of") or tree_mod.load().get("as_of") or "")
    body: dict[str, Any] = {
        "spec": SPEC,
        "q": q,
        "as_of": f"{gleif_as}/{tree_as}",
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
    if node:
        body["word"] = "EXCEPTION"
        body["halt"] = True
        body["claim"] = CLAIM_EXCEPTION
        body["reason"] = CLAIM_EXCEPTION
        body["institution"] = {
            "name": node.get("fdic_name") or node.get("lei_name") or qusfi_name,
            "qusfi_id": qid,
            "lei": node.get("lei"),
            "exception_reason": node.get("exception_reason"),
            "fdic_parent": node.get("fdic_parent"),
            "fdic_parent_rssd": node.get("fdic_parent_rssd"),
        }
        return body
    tree_body = tree_mod.lookup(q)
    lei_body = lei_mod.lookup(q)
    tree_inst = tree_body.get("institution") or {}
    lei_inst = lei_body.get("institution") or {}
    tree_word = tree_body.get("word")
    lei_word = lei_body.get("word")
    fdic_parent = tree_inst.get("parent_name") if isinstance(tree_inst, dict) else None
    if (
        tree_word == "ON TREE"
        and fdic_parent
        and lei_word in {"ISSUED", "LAPSED"}
    ):
        body["word"] = "NAMED"
        body["halt"] = False
        body["claim"] = CLAIM_NAMED
        body["reason"] = CLAIM_NAMED
        body["institution"] = {
            "name": (tree_inst.get("name") if isinstance(tree_inst, dict) else None)
            or (lei_inst.get("name") if isinstance(lei_inst, dict) else None)
            or qusfi_name,
            "qusfi_id": qid,
            "lei": lei_inst.get("lei") if isinstance(lei_inst, dict) else None,
            "fdic_parent": fdic_parent,
            "gleif_parent": None,
            "lei_word": lei_word,
        }
        return body
    body["word"] = "NOT ON BOOK"
    body["halt"] = False
    body["claim"] = CLAIM_OFF
    body["reason"] = CLAIM_OFF
    body["institution"] = {"name": qusfi_name, "qusfi_id": qid}
    return body


def public_box(q: str) -> dict[str, Any]:
    text = (q or "").strip()
    out: dict[str, Any] = {
        "spec": SPEC,
        "q": text,
        "ran": bool(text),
        "word": None,
        "current_as_of": f"{load().get('as_of')}/{load().get('tree_as_of')}",
        "name_rule": NAME_RESOLVE,
        "scope": SCOPE,
        "result": {},
    }
    if not text:
        return out
    found = lookup(text)
    out["result"] = found
    out["word"] = found.get("word")
    out["halt"] = found.get("word") in {"HALT", "EXCEPTION"}
    out["claim"] = found.get("claim")
    return out


def head(public_url: str = "") -> dict[str, Any]:
    data = load()
    tree_data = tree_mod.load()
    base = (public_url or "").rstrip("/")
    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": (
            "Whether this paste is a hashed QUSFI issuer whose GLEIF LEI filed an "
            "ultimate-parent reporting exception while FDIC names a high holder. "
            "Not a credit score. Not the Golden Copy."
        ),
        "as_of": f"{data.get('as_of')}/{data.get('tree_as_of')}",
        "count": len(data.get("nodes") or []),
        "sources": {
            "exception_lei_sha256": (data.get("sources") or {}).get("exception_lei_sha256"),
            "rssd_sha256": (tree_data.get("sources") or {}).get("rssd_sha256"),
        },
        "urls": {
            "head": f"{base}/.well-known/exception.json" if base else "/.well-known/exception.json",
            "lookup": f"{base}/v1/exception" if base else "/v1/exception",
            "page": f"{base}/exception" if base else "/exception",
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
        fuse_id="fuse_exception",
        decision=str(word),
        job_id=str(body.get("id") or inst.get("lei") or "exception"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word in {"HALT", "EXCEPTION"} or bool(body.get("halt")),
            "verdict": word,
            "lei": str(inst.get("lei") or ""),
            "exception_reason": str(inst.get("exception_reason") or ""),
            "fdic_parent": str(inst.get("fdic_parent") or ""),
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
