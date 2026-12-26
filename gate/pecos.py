"""PECOS × LEIE sieve mouth — residue is last-mile, never UNPAID.

Hashed extract of the filter in pecos_leie.py. A unique chain PAC is DROP.
A unique residue row is RESIDUE, not a same-person finding and not UNPAID.
Off the extract is NOT ON BOOK, not a pass. Ambiguous is HALT, not a pick-list.
Not a search engine. Medicaid ownership-tie is not on this page.
"""
from __future__ import annotations

import json
import os
import re
import uuid
from typing import Any

SPEC = "gate-pecos-v1"
CLAIM_DROP = (
    "This paste uniquely matches a chain-officer PAC on the hashed sieve extract. "
    "One PAC ID on more than three CCNs is DROP. That is the John Mitchell failure "
    "mode. Not UNPAID. Not a same-person finding. Not a credit score."
)
CLAIM_RESIDUE = (
    "This paste uniquely matches a residue row on the hashed sieve extract. "
    "Last-mile is still required. The filter does not say UNPAID. Same-person is "
    "false here. Not a credit score."
)
CLAIM_OFF = (
    "This paste is not on the hashed PECOS × LEIE sieve extract. That is NOT ON BOOK, "
    "not a pass, and not a finding that the name is clear. This page is not a "
    "put-in-a-name fraud search. Not UNPAID. Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match one hashed sieve row. That is HALT, not a pick-list."
)
SCOPE = (
    "PECOS 855A All Owners × OIG LEIE sieve: unique last+first, keeper role, "
    "owner/operator/exec class, middle-initial agreement, Medicare ≥ $1M, PAC ID "
    "on at most three CCNs. Residue is last-mile. The filter never emits UNPAID. "
    "Not a catalog of findings. Not a credit score."
)
NAME_RESOLVE = (
    "A PAC ID, CCN, or owner name has to uniquely match one hashed sieve row. "
    "Ambiguous is HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "pecos_lists.json")
_CACHE: dict[str, Any] | None = None


def load() -> dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        with open(_DATA, encoding="utf-8") as fh:
            _CACHE = json.load(fh)
    return _CACHE


def _norm(raw: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "", (raw or "").upper())


def resolve(raw: str) -> dict[str, Any]:
    q = (raw or "").strip()
    out: dict[str, Any] = {"q": q, "match": "empty", "not_a_score": True}
    if not q:
        return out
    nq = _norm(q)
    rows = load().get("rows") or []
    id_hits = [r for r in rows if _norm(r.get("id") or "") == nq]
    if len(id_hits) == 1:
        out["match"] = "unique"
        out["id"] = id_hits[0]["id"]
        out["institution"] = id_hits[0]
        return out
    if len(id_hits) > 1:
        out["match"] = "ambiguous"
        out["candidates"] = [{"name": h["name"], "id": h["id"]} for h in id_hits[:12]]
        out["candidate_count"] = len(id_hits)
        out["reason"] = CLAIM_NAME
        return out
    hits: list[dict[str, Any]] = []
    for row in rows:
        nl = _norm(row.get("name") or "")
        if nq == nl:
            out["match"] = "unique"
            out["id"] = row["id"]
            out["institution"] = row
            return out
        if nq and (nq in nl or nl in nq) and min(len(nq), len(nl)) >= 6:
            hits.append(row)
    if len(hits) == 1:
        row = hits[0]
        out["match"] = "unique"
        out["id"] = row["id"]
        out["institution"] = row
        return out
    out["match"] = "ambiguous" if hits else "unmatched"
    out["candidates"] = [{"name": h["name"], "id": h["id"]} for h in hits[:12]]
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
        "scope": SCOPE,
        "not_a_score": True,
        "their_production": False,
        "same_person": False,
        "word_never": "UNPAID",
    }
    if found.get("match") == "unique":
        inst = found["institution"]
        word = str(inst.get("word") or "RESIDUE")
        if word == "UNPAID":
            word = "RESIDUE"
        body["id"] = inst["id"]
        body["word"] = word
        body["halt"] = word in {"DROP", "RESIDUE", "HALT"}
        body["claim"] = CLAIM_DROP if word == "DROP" else CLAIM_RESIDUE
        body["reason"] = body["claim"]
        body["institution"] = {
            "name": inst.get("name"),
            "id": inst.get("id"),
            "word": word,
            "kind": inst.get("kind"),
            "n_ccn_pac": inst.get("n_ccn_pac"),
            "role": inst.get("role"),
        }
        return body
    body["name_resolve"] = found
    if found.get("match") == "unmatched":
        body["word"] = "NOT ON BOOK"
        body["halt"] = False
        body["claim"] = CLAIM_OFF
        body["reason"] = CLAIM_OFF
        return body
    body["error"] = found.get("match") or "unmatched"
    body["word"] = "HALT"
    body["halt"] = True
    body["claim"] = found.get("reason") or CLAIM_NAME
    body["reason"] = body["claim"]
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
    out["halt"] = bool(found.get("halt"))
    out["claim"] = found.get("claim")
    return out


def head(public_url: str = "") -> dict[str, Any]:
    data = load()
    base = (public_url or "").rstrip("/")
    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": (
            "Whether this paste is on the hashed PECOS × LEIE sieve extract. "
            "Chain PAC is DROP. Residue is last-mile, never UNPAID. Off the book "
            "is not a pass. Not a credit score."
        ),
        "as_of": data.get("as_of"),
        "count": len(data.get("rows") or []),
        "same_person": False,
        "word_never": "UNPAID",
        "sources": data.get("sources"),
        "urls": {
            "head": f"{base}/.well-known/pecos.json" if base else "/.well-known/pecos.json",
            "lookup": f"{base}/v1/pecos" if base else "/v1/pecos",
            "page": f"{base}/pecos" if base else "/pecos",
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
        fuse_id="fuse_pecos",
        decision=str(word),
        job_id=str(body.get("id") or inst.get("id") or "pecos"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": bool(body.get("halt")),
            "verdict": word,
            "list_as_of": str(load().get("as_of") or ""),
            "id": inst.get("id"),
            "kind": inst.get("kind"),
            "same_person": False,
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
