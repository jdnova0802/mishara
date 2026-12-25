"""CHIPS alive vs FDIC failed — not a credit score.

Finding, not a list. Unique CHIPS ON LIST and unique closed FDIC charter
is CONFLICT. Unique on one hop and not the other is CLEAR. Ambiguous is
HALT. Missing both is NOT ON BOOK.
"""
from __future__ import annotations

import uuid
from typing import Any

try:
    from gate import chips as chips_mod
    from gate import fail as fail_mod
except ImportError:
    import chips as chips_mod
    import fail as fail_mod

SPEC = "gate-conflict-v1"
CLAIM_CONFLICT = (
    "This paste uniquely matches a hashed CHIPS participant and a hashed FDIC failed bank. "
    "Alive on the HVPS book and closed at FDIC is CONFLICT, not a score."
)
CLAIM_CLEAR = (
    "This paste uniquely answers both hops, and they are not both true. "
    "That is CLEAR for this conflict, not a finding that the name is safe. Not a credit score."
)
CLAIM_OFF = (
    "This paste is not unique on either hop, so CHIPS versus FDIC failed cannot be compared. "
    "That is NOT ON BOOK, not a pass. Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match on the CHIPS book or the FDIC failed book. "
    "That is HALT, not a pick-list."
)
SCOPE = (
    "Finding, not a list: hashed CHIPS participant versus hashed FDIC Failed Bank List. "
    "Unique on both and both true is CONFLICT. Unique answers that are not both true is CLEAR. "
    "Ambiguous is HALT. Missing both is NOT ON BOOK. Not a credit score."
)
NAME_RESOLVE = (
    "A name, CHIPS id, or FDIC cert has to uniquely match on each hop used in the compare. "
    "Ambiguous is HALT, not a pick-list."
)


def lookup(ident: str) -> dict[str, Any]:
    q = (ident or "").strip()
    chips_found = chips_mod.resolve(q)
    fail_found = fail_mod.resolve(q)
    chips_match = chips_found.get("match")
    fail_match = fail_found.get("match")
    chips_as = str(chips_mod.load().get("as_of") or "")
    fail_as = str(fail_mod.load().get("as_of") or "")
    body: dict[str, Any] = {
        "spec": SPEC,
        "q": q,
        "as_of": f"{chips_as}/{fail_as}",
        "scope": SCOPE,
        "not_a_score": True,
        "their_production": False,
        "chips": {"match": chips_match, "id": chips_found.get("id")},
        "fail": {"match": fail_match, "id": fail_found.get("id")},
        "name_resolve": {"chips": chips_found, "fail": fail_found},
    }
    if chips_match == "ambiguous" or fail_match == "ambiguous":
        body["error"] = "ambiguous"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = CLAIM_NAME
        body["reason"] = CLAIM_NAME
        return body
    chips_on = chips_match == "unique"
    fail_on = fail_match == "unique"
    if not chips_on and not fail_on:
        body["word"] = "NOT ON BOOK"
        body["halt"] = False
        body["claim"] = CLAIM_OFF
        body["reason"] = CLAIM_OFF
        return body
    conflict = chips_on and fail_on
    body["word"] = "CONFLICT" if conflict else "CLEAR"
    body["halt"] = conflict
    body["claim"] = CLAIM_CONFLICT if conflict else CLAIM_CLEAR
    body["reason"] = body["claim"]
    chips_inst = chips_found.get("institution") or {}
    fail_inst = fail_found.get("institution") or {}
    body["id"] = fail_found.get("id") or chips_found.get("id")
    body["institution"] = {
        "chips_name": chips_inst.get("name"),
        "chips_ids": chips_inst.get("chips_ids"),
        "fail_name": fail_inst.get("name"),
        "fail_cert": fail_inst.get("cert"),
        "fail_closed": fail_inst.get("closed"),
    }
    return body


def public_box(q: str) -> dict[str, Any]:
    text = (q or "").strip()
    out: dict[str, Any] = {
        "spec": SPEC,
        "q": text,
        "ran": bool(text),
        "word": None,
        "current_as_of": f"{chips_mod.load().get('as_of')}/{fail_mod.load().get('as_of')}",
        "name_rule": NAME_RESOLVE,
        "scope": SCOPE,
        "result": {},
    }
    if not text:
        return out
    found = lookup(text)
    out["result"] = found
    out["word"] = found.get("word")
    out["halt"] = found.get("word") in {"HALT", "CONFLICT"}
    out["claim"] = found.get("claim")
    return out


def head(public_url: str = "") -> dict[str, Any]:
    chips_data = chips_mod.load()
    fail_data = fail_mod.load()
    base = (public_url or "").rstrip("/")
    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": (
            "Whether this paste is a hashed CHIPS participant and a hashed failed FDIC charter. "
            "Not a credit score. Not a new hashed list."
        ),
        "as_of": f"{chips_data.get('as_of')}/{fail_data.get('as_of')}",
        "chips_count": len(chips_data.get("banks") or []),
        "fail_count": len(fail_data.get("banks") or []),
        "sources": {
            "chips_names_sha256": (chips_data.get("sources") or {}).get("names_sha256"),
            "fail_names_sha256": (fail_data.get("sources") or {}).get("names_sha256"),
        },
        "urls": {
            "head": f"{base}/.well-known/conflict.json" if base else "/.well-known/conflict.json",
            "lookup": f"{base}/v1/conflict" if base else "/v1/conflict",
            "page": f"{base}/conflict" if base else "/conflict",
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
        fuse_id="fuse_conflict",
        decision=str(word),
        job_id=str(body.get("id") or "conflict"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word in {"HALT", "CONFLICT"} or bool(body.get("halt")),
            "verdict": word,
            "chips_name": str(inst.get("chips_name") or ""),
            "fail_name": str(inst.get("fail_name") or ""),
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
