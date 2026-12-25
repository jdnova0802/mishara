"""FDIC high holder vs GLEIF ultimate parent — not a credit score.

Not a new hashed list. Unique on both hops is MATCH or MISMATCH.
Ambiguous is HALT. Missing either hop is NOT ON BOOK.
"""
from __future__ import annotations

import re
import unicodedata
import uuid
from typing import Any

try:
    from gate import parent as parent_mod
    from gate import tree as tree_mod
except ImportError:
    import parent as parent_mod
    import tree as tree_mod

SPEC = "gate-mismatch-v1"
CLAIM_MATCH = (
    "This paste uniquely matches one FDIC high holder and one GLEIF ultimate parent, "
    "and those two public parents name the same person after legal-name fold. That is MATCH, not a score."
)
CLAIM_MISMATCH = (
    "This paste uniquely matches on both hops, and the FDIC high holder does not name "
    "the same person as the GLEIF ultimate parent. That is MISMATCH, not a pick-list. Not a credit score."
)
CLAIM_OFF = (
    "This paste is not unique on both hops, so the two public parents cannot be compared. "
    "That is NOT ON BOOK, not a finding that the parents agree. Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match one charter on the control tree or the GLEIF parent hop. "
    "That is HALT, not a pick-list."
)
SCOPE = (
    "Finding, not a list: FDIC RSSD high holder versus GLEIF ultimate parent on the same QUSFI charter. "
    "Unique on both is MATCH or MISMATCH. Ambiguous is HALT. Missing either hop is NOT ON BOOK. "
    "Not a credit score. Not the Golden Copy. Not the whole NIC dump."
)
NAME_RESOLVE = (
    "A name, ABA, RSSD, cert, or LEI has to uniquely match one control-tree node and one GLEIF parent hop. "
    "Ambiguous is HALT, not a pick-list. Off either hop is NOT ON BOOK, not a comparison."
)

_PHRASES = (
    ("NATIONAL ASSOCIATION", ""),
    ("BANCORPORATION", "BANCORP"),
    ("INCORPORATED", "INC"),
    ("CORPORATION", "CORP"),
    ("BANCSHARES", "BANCORP"),
    ("BCORP", "BANCORP"),
    ("FINL", "FINANCIAL"),
    ("NEW YORK", "NY"),
    ("AKTIENGESELLSCHAFT", ""),
    ("COMPANY", "CO"),
)


def _fold_parent(raw: str) -> str:
    s = unicodedata.normalize("NFKD", raw or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).upper()
    s = s.replace("&", " AND ")
    for src, dst in _PHRASES:
        s = s.replace(src, dst)
    s = re.sub(r"\bTHE\b", " ", s)
    s = re.sub(r"\bBK\b", "BANK", s)
    return re.sub(r"[^A-Z0-9]+", "", s)


def parents_same(fdic_name: str, gleif_name: str) -> bool:
    a = _fold_parent(fdic_name)
    b = _fold_parent(gleif_name)
    if not a or not b:
        return False
    if a == b:
        return True
    return min(len(a), len(b)) >= 10 and (a in b or b in a)


def lookup(ident: str) -> dict[str, Any]:
    q = (ident or "").strip()
    tree_body = tree_mod.lookup(q)
    parent_body = parent_mod.lookup(q)
    tree_as = str(tree_mod.load().get("as_of") or "")
    parent_as = str(parent_mod.load().get("as_of") or "")
    body: dict[str, Any] = {
        "spec": SPEC,
        "q": q,
        "as_of": f"{tree_as}/{parent_as}",
        "scope": SCOPE,
        "not_a_score": True,
        "their_production": False,
        "tree": {
            "word": tree_body.get("word"),
            "parent_name": (tree_body.get("institution") or {}).get("parent_name"),
            "parent_rssd": (tree_body.get("institution") or {}).get("parent_rssd"),
        },
        "parent": {
            "word": parent_body.get("word"),
            "parent_name": (parent_body.get("institution") or {}).get("parent_name"),
            "parent_lei": (parent_body.get("institution") or {}).get("parent_lei"),
        },
        "name_resolve": {
            "tree": tree_body.get("name_resolve"),
            "parent": parent_body.get("name_resolve"),
        },
    }
    tree_word = tree_body.get("word")
    parent_word = parent_body.get("word")
    if tree_word == "HALT" or parent_word == "HALT":
        body["error"] = "ambiguous"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = CLAIM_NAME
        body["reason"] = CLAIM_NAME
        return body
    if tree_word != "ON TREE" or parent_word != "ON PARENT":
        body["word"] = "NOT ON BOOK"
        body["halt"] = False
        body["claim"] = CLAIM_OFF
        body["reason"] = CLAIM_OFF
        return body
    fdic = (tree_body.get("institution") or {}).get("parent_name") or ""
    gleif = (parent_body.get("institution") or {}).get("parent_name") or ""
    same = parents_same(fdic, gleif)
    body["id"] = (parent_body.get("institution") or {}).get("parent_lei") or tree_body.get("id")
    body["word"] = "MATCH" if same else "MISMATCH"
    body["halt"] = not same
    body["claim"] = CLAIM_MATCH if same else CLAIM_MISMATCH
    body["reason"] = body["claim"]
    body["institution"] = {
        "name": (tree_body.get("institution") or {}).get("name")
        or (parent_body.get("institution") or {}).get("name"),
        "rssd": (tree_body.get("institution") or {}).get("rssd"),
        "lei": (parent_body.get("institution") or {}).get("lei"),
        "fdic_parent": fdic,
        "fdic_parent_rssd": (tree_body.get("institution") or {}).get("parent_rssd"),
        "gleif_parent": gleif,
        "gleif_parent_lei": (parent_body.get("institution") or {}).get("parent_lei"),
        "folded_fdic": _fold_parent(fdic),
        "folded_gleif": _fold_parent(gleif),
    }
    return body


def public_box(q: str) -> dict[str, Any]:
    text = (q or "").strip()
    out: dict[str, Any] = {
        "spec": SPEC,
        "q": text,
        "ran": bool(text),
        "word": None,
        "current_as_of": f"{tree_mod.load().get('as_of')}/{parent_mod.load().get('as_of')}",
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
    tree_data = tree_mod.load()
    parent_data = parent_mod.load()
    base = (public_url or "").rstrip("/")
    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": (
            "Whether the FDIC high holder and the GLEIF ultimate parent name the same person. "
            "Not a credit score. Not a new hashed list."
        ),
        "as_of": f"{tree_data.get('as_of')}/{parent_data.get('as_of')}",
        "tree_count": tree_data.get("count"),
        "parent_count": parent_data.get("count"),
        "sources": {
            "rssd_sha256": (tree_data.get("sources") or {}).get("rssd_sha256"),
            "parent_lei_sha256": (parent_data.get("sources") or {}).get("parent_lei_sha256"),
        },
        "urls": {
            "head": f"{base}/.well-known/mismatch.json" if base else "/.well-known/mismatch.json",
            "lookup": f"{base}/v1/mismatch" if base else "/v1/mismatch",
            "page": f"{base}/mismatch" if base else "/mismatch",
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
        fuse_id="fuse_mismatch",
        decision=str(word),
        job_id=str(body.get("id") or inst.get("gleif_parent_lei") or "mismatch"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word in {"HALT", "MISMATCH"} or bool(body.get("halt")),
            "verdict": word,
            "fdic_parent": str(inst.get("fdic_parent") or ""),
            "gleif_parent": str(inst.get("gleif_parent") or ""),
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
