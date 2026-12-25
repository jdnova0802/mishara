"""CRIN passport lookup — Model 785/786 collateral credit, not a rating.

Reciprocal jurisdiction reinsurer on the dated NAIC book, passported in the
named US state, unexpired: 0% collateral credit. Certified: reduced collateral.
Off the book, expired, or not passported in that state: HALT.
"""
from __future__ import annotations

import json
import os
import re
import uuid
from datetime import date
from typing import Any

SPEC = "gate-crin-v1"
CLAIM_OFF = (
    "This reinsurer is not passported in the named state on the current CRIN book, "
    "or the passport is expired. That cession cannot take reciprocal 0% collateral "
    "credit on this name."
)
CLAIM_NO_STATE = "Name the US state taking statutory credit. Blank state is HALT."
CLAIM_NAME = (
    "The name did not uniquely match one hashed CRIN label. That is HALT, not a score."
)
SCOPE = (
    "NAIC Credit for Reinsurance Model Law (#785) and Model Regulation (#786) — "
    "reciprocal jurisdiction reinsurers (0% collateral) and certified reinsurers "
    "(reduced collateral). Not a credit rating. Not a QUSFI LOC check."
)
NAME_RESOLVE = (
    "A name has to uniquely match one hashed label. Ambiguous is HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "crin_lists.json")
_CACHE: dict[str, Any] | None = None
US = set(
    "AL AK AZ AR CA CO CT DC DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS "
    "MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
)


def load() -> dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        with open(_DATA, encoding="utf-8") as fh:
            _CACHE = json.load(fh)
    return _CACHE


def _iso_mdy(raw: str) -> str:
    text = (raw or "").strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    m = re.fullmatch(r"(\d{2})-(\d{2})-(\d{4})", text)
    if m:
        return f"{m.group(3)}-{m.group(1)}-{m.group(2)}"
    return text


def _alive(row: dict[str, Any], as_of: str) -> bool:
    until = _iso_mdy(str(row.get("until") or ""))
    return bool(until) and until >= as_of


def _norm(raw: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "", (raw or "").upper())


def _tokens(raw: str) -> list[str]:
    return [t for t in re.split(r"[^A-Za-z0-9]+", (raw or "").upper()) if t]


def _index() -> list[dict[str, Any]]:
    data = load()
    return list(data.get("reciprocal") or []) + list(data.get("certified") or [])


def resolve_name(raw: str) -> dict[str, Any]:
    q = (raw or "").strip()
    out: dict[str, Any] = {"q": q, "match": "empty", "not_a_score": True}
    if not q:
        return out
    nq = _norm(q)
    tokens = _tokens(q)
    prefix: list[dict[str, Any]] = []
    substr: list[dict[str, Any]] = []
    for row in _index():
        label = str(row.get("name") or "")
        nl = _norm(label)
        lt = _tokens(label)
        if nq == nl:
            out["match"] = "unique"
            out["id"] = row["id"]
            out["institution"] = row
            return out
        if tokens and (tokens == lt[: len(tokens)] or lt == tokens[: len(lt)]):
            prefix.append(row)
        if nq and (nq in nl or nl in nq):
            substr.append(row)
    hits = prefix if len(prefix) == 1 else (substr if len(substr) == 1 else (prefix or substr))
    if len(hits) == 1:
        row = hits[0]
        out["match"] = "unique"
        out["id"] = row["id"]
        out["institution"] = row
        return out
    out["match"] = "ambiguous" if hits else "unmatched"
    out["candidates"] = [{"id": h["id"], "name": h["name"]} for h in hits[:12]]
    out["candidate_count"] = len(hits)
    out["reason"] = CLAIM_NAME
    return out


def _find(ident: str) -> list[dict[str, Any]]:
    key = _norm(ident)
    if not key:
        return []
    hits: list[dict[str, Any]] = []
    aliens: set[str] = set()
    for row in _index():
        ids = {_norm(str(row.get("id") or "")), _norm(str(row.get("alien") or ""))}
        if key in ids:
            hits.append(row)
            alien = _norm(str(row.get("alien") or ""))
            if alien:
                aliens.add(alien)
    if not aliens:
        return hits
    seen = {id(r) for r in hits}
    for row in _index():
        if id(row) in seen:
            continue
        if _norm(str(row.get("alien") or "")) in aliens:
            hits.append(row)
    return hits


def lookup(
    ident: str,
    *,
    state: str | None = None,
    name: str | None = None,
    as_of: str | None = None,
) -> dict[str, Any]:
    data = load()
    day = (as_of or date.today().isoformat()).strip()
    st = (state or "").strip().upper()
    resolved = resolve_name(name) if name else None
    key = (ident or "").strip()
    if not key and resolved and resolved.get("match") == "unique":
        key = str(resolved["id"])
    if not key:
        err = {
            "spec": SPEC,
            "error": "missing_id" if not name else (resolved or {}).get("match") or "unmatched",
            "hint": "GET /v1/crin?id=RJ-1320178&state=NY",
            "scope": SCOPE,
            "not_a_score": True,
        }
        if resolved:
            err["name_resolve"] = resolved
            err["reason"] = resolved.get("reason") or CLAIM_NAME
        return err
    rows = _find(key)
    if not rows and resolved and resolved.get("match") == "unique":
        rows = _find(str(resolved["id"]))
        key = str(resolved["id"])
    if not rows:
        named = resolve_name(key)
        if named.get("match") == "unique":
            rows = [named["institution"]]
            resolved = named
            key = str(named["id"])
        elif named.get("match") in {"ambiguous", "unmatched"}:
            return {
                "spec": SPEC,
                "error": named["match"],
                "name_resolve": named,
                "reason": CLAIM_NAME,
                "scope": SCOPE,
                "not_a_score": True,
            }
    if st and st not in US:
        return {
            "spec": SPEC,
            "error": "unknown_state",
            "reason": CLAIM_NO_STATE,
            "scope": SCOPE,
        }
    reciprocal = next((r for r in rows if r.get("kind") == "reciprocal"), None)
    certified = next((r for r in rows if r.get("kind") == "certified"), None)
    inst = reciprocal or certified or (rows[0] if rows else None)
    body: dict[str, Any] = {
        "spec": SPEC,
        "id": (inst or {}).get("id") or key,
        "as_of": data.get("as_of"),
        "certified_as_of": data.get("certified_as_of"),
        "state": st or None,
        "reciprocal": None,
        "certified": None,
        "qualified_via": None,
        "scope": SCOPE,
        "not_a_score": True,
        "their_production": False,
    }
    if resolved:
        body["name_resolve"] = resolved
    if inst:
        body["institution"] = {
            "id": inst.get("id"),
            "alien": inst.get("alien"),
            "name": inst.get("name"),
            "domicile": inst.get("domicile"),
            "until": _iso_mdy(str(inst.get("until") or "")),
            "states": inst.get("states") or [],
            "kind": inst.get("kind"),
        }
    def exhibit(row: dict[str, Any] | None) -> dict[str, Any] | None:
        if not row:
            return None
        alive = _alive(row, day)
        states = list(row.get("states") or [])
        in_state = (not st) or (st in states)
        return {
            "id": row.get("id"),
            "alien": row.get("alien"),
            "name": row.get("name"),
            "until": _iso_mdy(str(row.get("until") or "")),
            "states": states,
            "alive": alive,
            "in_state": in_state,
            "on_book": bool(alive and in_state and st),
        }

    body["reciprocal"] = exhibit(reciprocal)
    body["certified"] = exhibit(certified)
    rec = body["reciprocal"] or {}
    cer = body["certified"] or {}
    if rec.get("on_book"):
        body["qualified_via"] = "reciprocal"
        body["word"] = "ON LIST"
        body["collateral"] = "none"
    elif cer.get("on_book"):
        body["qualified_via"] = "certified"
        body["word"] = "ON LIST"
        body["collateral"] = "reduced"
    else:
        body["word"] = "HALT"
        body["halt"] = True
        body["collateral"] = None
        if not st:
            body["claim"] = CLAIM_NO_STATE
            body["reason"] = CLAIM_NO_STATE
        else:
            body["claim"] = CLAIM_OFF
            body["reason"] = CLAIM_OFF
    return body


def public_box(q: str, state: str) -> dict[str, Any]:
    text = (q or "").strip()
    st = (state or "").strip()
    out: dict[str, Any] = {
        "spec": SPEC,
        "q": text,
        "state": st,
        "ran": bool(text),
        "word": None,
        "current_as_of": load().get("as_of"),
        "name_rule": NAME_RESOLVE,
        "scope": SCOPE,
        "result": {},
    }
    if not text:
        return out
    found = lookup(text, state=st, name=text)
    out["result"] = found
    if found.get("error"):
        out["word"] = "HALT"
        out["halt"] = True
        out["claim"] = found.get("reason") or CLAIM_NAME
    else:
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
        "purpose": "Collateral credit for reinsurance. Reciprocal is 0%. Certified is reduced. Not a rating.",
        "as_of": data.get("as_of"),
        "certified_as_of": data.get("certified_as_of"),
        "reciprocal_count": len(data.get("reciprocal") or []),
        "certified_count": len(data.get("certified") or []),
        "sources": data.get("sources"),
        "urls": {
            "head": f"{base}/.well-known/crin.json" if base else "/.well-known/crin.json",
            "lookup": f"{base}/v1/crin" if base else "/v1/crin",
            "page": f"{base}/crin" if base else "/crin",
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
        fuse_id="fuse_crin",
        decision=str(word),
        job_id=str(body.get("id") or (body.get("result") or {}).get("id") or "crin"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word == "HALT" or bool(body.get("halt")),
            "verdict": word,
            "list_as_of": str(load().get("as_of") or ""),
            "collateral": body.get("collateral") or (body.get("result") or {}).get("collateral"),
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
