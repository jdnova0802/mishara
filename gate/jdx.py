"""Reciprocal jurisdiction book — 2026-17-L perimeter, not a rating.

Hashed NAIC Reciprocal Jurisdiction list and Qualified Jurisdiction list.
Reciprocal (with Bermuda class when required): ON LIST — outside the
recapture-charge perimeter. Not reciprocal: HALT. Qualified is not Reciprocal.
Proposal 2026-17-L is not in force. This is the list.
"""
from __future__ import annotations

import json
import os
import re
import uuid
from typing import Any

SPEC = "gate-jdx-v1"
CLAIM_OFF = (
    "This assuming jurisdiction is not on the hashed NAIC Reciprocal Jurisdiction "
    "list. Proposal 2026-17-L puts non-reciprocal life and annuity reserve credit "
    "in a recapture-charge perimeter. That proposal is not in force. This is the "
    "list, not a score."
)
CLAIM_CLASS = (
    "Bermuda reciprocal status is limited to Class 3A, 3B, 4, C, D, and E. "
    "Blank class is HALT."
)
CLAIM_NAME = (
    "The paste did not uniquely match one hashed jurisdiction or one CRIN domicile. "
    "That is HALT, not a score."
)
CLAIM_COLLATERAL = (
    "A letter of credit, XOL, affiliate guarantee, contingent note, or comfort "
    "trust is not qualifying offset under the 2026-17-L exposure."
)
SCOPE = (
    "NAIC Credit for Reinsurance Model Law (#785) and Model Regulation (#786) — "
    "Reciprocal Jurisdiction list and Qualified Jurisdiction list. Reciprocal is "
    "the 2026-17-L recapture-charge perimeter. Qualified is not Reciprocal. Not a "
    "rating. Proposal 2026-17-L is not in force."
)
NAME_RESOLVE = (
    "A name has to uniquely match one hashed jurisdiction or one CRIN domicile. "
    "Ambiguous is HALT, not a pick-list."
)
EXCLUDED_COLLATERAL = (
    "letter of credit",
    "letters of credit",
    "loc",
    "locs",
    "xol",
    "excess of loss",
    "affiliate guarantee",
    "parental guarantee",
    "comfort trust",
    "contingent note",
    "contingent notes",
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "jdx_lists.json")
_CACHE: dict[str, Any] | None = None


def load() -> dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        with open(_DATA, encoding="utf-8") as fh:
            _CACHE = json.load(fh)
    return _CACHE


def _norm(raw: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "", (raw or "").upper())


def _bermuda_class(raw: str) -> str | None:
    text = (raw or "").upper()
    hit = re.search(r"\bCLASS\s*(3A|3B|4|C|D|E)\b", text)
    if hit:
        return hit.group(1)
    hit = re.search(r"\b(3A|3B)\b", text)
    if hit:
        return hit.group(1)
    return None


def _collateral_kind(raw: str) -> str | None:
    text = (raw or "").strip().lower()
    if not text:
        return None
    compact = re.sub(r"[^a-z0-9]+", " ", text)
    for token in EXCLUDED_COLLATERAL:
        if token in compact.split() or token in compact:
            if token == "loc" and "loc" not in compact.split() and "locs" not in compact.split():
                continue
            return "excluded"
    return "named"


def _index() -> list[dict[str, Any]]:
    data = load()
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in list(data.get("reciprocal_table") or []) + list(data.get("covered_agreement") or []):
        name = str(row.get("name") or "")
        key = _norm(name)
        if not key or key in seen:
            continue
        seen.add(key)
        item = dict(row)
        if key == "BERMUDA":
            item["classes"] = list(data.get("bermuda_classes") or [])
            item["via"] = item.get("via") or "qualified_rj"
        rows.append(item)
    return rows


def _qualified_names() -> set[str]:
    return {_norm(str(r.get("name") or "")) for r in (load().get("qualified") or [])}


def resolve_jurisdiction(raw: str) -> dict[str, Any]:
    q = (raw or "").strip()
    out: dict[str, Any] = {"q": q, "match": "empty", "not_a_score": True}
    if not q:
        return out
    data = load()
    aliases = { _norm(k): v for k, v in (data.get("aliases") or {}).items() }
    nq = _norm(q)
    # Strip Bermuda class tokens so "Bermuda Class E" still maps.
    stripped = _norm(re.sub(r"CLASS\s*(3A|3B|4|C|D|E)", "", q, flags=re.I))
    key = aliases.get(nq) or aliases.get(stripped)
    if key:
        out["match"] = "unique"
        out["name"] = key
        return out
    hits: list[str] = []
    for row in _index():
        name = str(row.get("name") or "")
        nl = _norm(name)
        if nq == nl or stripped == nl or (stripped and stripped in nl) or (nq and nq in nl):
            hits.append(name)
    hits = list(dict.fromkeys(hits))
    if len(hits) == 1:
        out["match"] = "unique"
        out["name"] = hits[0]
        return out
    # CRIN domicile fallback — unique company, then its domicile.
    try:
        from gate import crin as crin_mod
    except ImportError:
        import crin as crin_mod
    named = crin_mod.resolve_name(q)
    if named.get("match") == "unique":
        dom = str((named.get("institution") or {}).get("domicile") or "").strip()
        if not dom:
            out["match"] = "unmatched"
            out["reason"] = CLAIM_NAME
            return out
        out["match"] = "unique"
        out["name"] = aliases.get(_norm(dom), dom)
        out["via_crin"] = named
        out["domicile"] = dom
        return out
    if named.get("match") == "ambiguous":
        out["match"] = "ambiguous"
        out["candidates"] = named.get("candidates") or []
        out["reason"] = CLAIM_NAME
        return out
    out["match"] = "ambiguous" if hits else "unmatched"
    out["candidates"] = [{"name": h} for h in hits[:12]]
    out["candidate_count"] = len(hits)
    out["reason"] = CLAIM_NAME
    return out


def lookup(
    ident: str,
    *,
    cls: str | None = None,
    collateral: str | None = None,
) -> dict[str, Any]:
    data = load()
    resolved = resolve_jurisdiction(ident)
    body: dict[str, Any] = {
        "spec": SPEC,
        "q": (ident or "").strip(),
        "as_of": data.get("as_of"),
        "scope": SCOPE,
        "not_a_score": True,
        "their_production": False,
        "proposal": "2026-17-L",
        "proposal_in_force": False,
    }
    if resolved.get("match") != "unique":
        body["error"] = resolved.get("match") or "unmatched"
        body["name_resolve"] = resolved
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = resolved.get("reason") or CLAIM_NAME
        body["reason"] = body["claim"]
        return body
    name = str(resolved.get("name") or "")
    body["jurisdiction"] = name
    body["name_resolve"] = resolved
    row = next((r for r in _index() if r.get("name") == name), None)
    bclass = (cls or "").strip().upper() or _bermuda_class(ident) or None
    if bclass == "4":
        bclass = "4"
    body["class"] = bclass
    coll = _collateral_kind(collateral or "")
    body["collateral_kind"] = coll
    qj = _norm(name) in _qualified_names()
    body["qualified"] = qj
    if row:
        via = str(row.get("via") or "reciprocal")
        classes = list(row.get("classes") or [])
        if classes:
            if not bclass:
                body["word"] = "HALT"
                body["halt"] = True
                body["qualified_via"] = None
                body["claim"] = CLAIM_CLASS
                body["reason"] = CLAIM_CLASS
                body["reciprocal"] = False
                return body
            if bclass not in classes:
                body["word"] = "HALT"
                body["halt"] = True
                body["claim"] = CLAIM_CLASS
                body["reason"] = CLAIM_CLASS
                body["reciprocal"] = False
                return body
        body["word"] = "ON LIST"
        body["halt"] = False
        body["qualified_via"] = via
        body["reciprocal"] = True
        body["institution"] = {
            "name": name,
            "via": via,
            "class": bclass,
            "ratio": row.get("ratio"),
            "qualified": qj,
        }
        return body
    body["word"] = "HALT"
    body["halt"] = True
    body["reciprocal"] = False
    body["qualified_via"] = "qualified" if qj else None
    claim = CLAIM_OFF
    if coll == "excluded":
        claim = f"{CLAIM_OFF} {CLAIM_COLLATERAL}"
    body["claim"] = claim
    body["reason"] = claim
    body["institution"] = {"name": name, "via": None, "qualified": qj}
    return body


def public_box(q: str, cls: str, collateral: str) -> dict[str, Any]:
    text = (q or "").strip()
    out: dict[str, Any] = {
        "spec": SPEC,
        "q": text,
        "cls": (cls or "").strip(),
        "collateral": (collateral or "").strip(),
        "ran": bool(text),
        "word": None,
        "current_as_of": load().get("as_of"),
        "name_rule": NAME_RESOLVE,
        "scope": SCOPE,
        "result": {},
    }
    if not text:
        return out
    found = lookup(text, cls=cls or None, collateral=collateral or None)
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
            "Reciprocal jurisdiction book. Reciprocal is outside the 2026-17-L "
            "recapture-charge perimeter. Qualified is not Reciprocal. Not a rating. "
            "Proposal is not in force."
        ),
        "as_of": data.get("as_of"),
        "reciprocal_table_count": len(data.get("reciprocal_table") or []),
        "covered_agreement_count": len(data.get("covered_agreement") or []),
        "qualified_count": len(data.get("qualified") or []),
        "sources": data.get("sources"),
        "urls": {
            "head": f"{base}/.well-known/jdx.json" if base else "/.well-known/jdx.json",
            "lookup": f"{base}/v1/jdx" if base else "/v1/jdx",
            "page": f"{base}/jdx" if base else "/jdx",
        },
        "their_production": False,
        "proposal_in_force": False,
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
        fuse_id="fuse_jdx",
        decision=str(word),
        job_id=str(
            body.get("jurisdiction")
            or (body.get("result") or {}).get("jurisdiction")
            or "jdx"
        ),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word == "HALT" or bool(body.get("halt")),
            "verdict": word,
            "list_as_of": str(load().get("as_of") or ""),
            "jurisdiction": body.get("jurisdiction")
            or (body.get("result") or {}).get("jurisdiction"),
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
