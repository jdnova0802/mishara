"""Ceded desk — this desk's states, not a public CRIN list.

A seat is one ceding desk. Put a US state this desk writes. A CRIN name that
is ON LIST in some other state but not in this desk's states is HALT here.
Empty desk is HALT on a check. Not a credit score. Not a second CRIN book.
"""
from __future__ import annotations

import uuid
from typing import Any

SPEC = "gate-ceded-v1"
MAX_STATES = 8
CLAIM_EMPTY = (
    "This desk has no states yet. That is HALT, not a pass. Put the US state "
    "this ceding company writes first. Not a credit score."
)
CLAIM_OFF = (
    "This reinsurer is not passported in this desk's states. It may be ON LIST "
    "in another state. That is HALT here. Not a credit score. Not a second CRIN book."
)
CLAIM_STATE = (
    "Put a US state this desk writes. Two letters. Unknown is HALT, not a pick-list."
)
CLAIM_FULL = (
    "This desk already has eight states. That is HALT, not a dump. Bind Room "
    "is the named check if this seat needs a different map."
)
CLAIM_ON = (
    "On this desk. Unique CRIN name and passported in at least one state this "
    "seat put on. Not a credit score. Not a finding that a cession is bound."
)
CLAIM_NAME = (
    "The paste did not uniquely match one hashed CRIN reinsurer. That is HALT, not a pick-list."
)
SCOPE = (
    "One seat, this ceding desk's US states. Put a state this company writes. "
    "Check a CRIN name against those states only. ON LIST in another state is "
    "HALT here. Empty desk is HALT. Not a credit score. Not a public CRIN list."
)
NAME_RESOLVE = (
    "A name has to uniquely match one hashed CRIN reinsurer. Ambiguous is HALT, not a pick-list."
)

try:
    from gate import crin as crin_mod
    from gate import db as db_mod
except ImportError:
    import crin as crin_mod
    import db as db_mod

US = crin_mod.US


def _ensure() -> None:
    with db_mod.db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ceded_seats (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ceded_states (
                seat_id TEXT NOT NULL,
                state TEXT NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (seat_id, state),
                FOREIGN KEY (seat_id) REFERENCES ceded_seats(id)
            )
            """
        )


def mint_seat() -> str:
    _ensure()
    seat = uuid.uuid4().hex
    with db_mod.db() as conn:
        conn.execute(
            "INSERT INTO ceded_seats (id, created_at) VALUES (?, ?)",
            (seat, db_mod.utc_now()),
        )
    return seat


def _states(seat: str) -> list[str]:
    _ensure()
    with db_mod.db() as conn:
        rows = conn.execute(
            "SELECT state FROM ceded_states WHERE seat_id = ? ORDER BY created_at",
            (seat,),
        ).fetchall()
    return [r["state"] for r in rows]


def _seat_exists(seat: str) -> bool:
    _ensure()
    if not seat:
        return False
    with db_mod.db() as conn:
        row = conn.execute("SELECT id FROM ceded_seats WHERE id = ?", (seat,)).fetchone()
    return bool(row)


def put(seat: str, raw: str) -> dict[str, Any]:
    seat = (seat or "").strip()
    st = (raw or "").strip().upper()
    body: dict[str, Any] = {
        "spec": SPEC,
        "seat": seat,
        "q": st,
        "scope": SCOPE,
        "not_a_score": True,
        "their_production": False,
    }
    if not _seat_exists(seat):
        body["error"] = "missing_seat"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = "This seat is not a ceded desk. Mint one first. Not a credit score."
        body["reason"] = body["claim"]
        return body
    states = _states(seat)
    body["states"] = states
    if st not in US:
        body["error"] = "unknown_state"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = CLAIM_STATE
        body["reason"] = CLAIM_STATE
        return body
    if st in states:
        body["word"] = "ON DESK"
        body["halt"] = False
        body["claim"] = CLAIM_ON
        return body
    if len(states) >= MAX_STATES:
        body["error"] = "full"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = CLAIM_FULL
        body["reason"] = CLAIM_FULL
        return body
    with db_mod.db() as conn:
        conn.execute(
            "INSERT INTO ceded_states (seat_id, state, created_at) VALUES (?, ?, ?)",
            (seat, st, db_mod.utc_now()),
        )
    body["states"] = _states(seat)
    body["word"] = "ON DESK"
    body["halt"] = False
    body["id"] = st
    body["claim"] = CLAIM_ON
    return body


def lookup(seat: str, q: str = "") -> dict[str, Any]:
    seat = (seat or "").strip()
    q = (q or "").strip()
    body: dict[str, Any] = {
        "spec": SPEC,
        "seat": seat,
        "q": q,
        "scope": SCOPE,
        "name_rule": NAME_RESOLVE,
        "not_a_score": True,
        "their_production": False,
    }
    if not _seat_exists(seat):
        body["error"] = "missing_seat"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = "This seat is not a ceded desk. Mint one first. Not a credit score."
        body["reason"] = body["claim"]
        return body
    states = _states(seat)
    body["states"] = states
    if not q:
        body["word"] = None
        body["halt"] = False
        if not states:
            body["claim"] = CLAIM_EMPTY
        return body
    if not states:
        body["error"] = "empty_desk"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = CLAIM_EMPTY
        body["reason"] = CLAIM_EMPTY
        return body
    named = crin_mod.resolve_name(q)
    if named.get("match") != "unique":
        ident = q if q.upper().startswith("RJ-") or q.upper().startswith("CR-") else ""
        if not ident:
            body["error"] = named.get("match") or "unmatched"
            body["word"] = "HALT"
            body["halt"] = True
            body["claim"] = CLAIM_NAME
            body["reason"] = CLAIM_NAME
            return body
        key = ident
        label = ident
    else:
        key = str(named.get("id") or "")
        label = str((named.get("institution") or named).get("name") or key)
    hits: list[str] = []
    elsewhere = False
    sample = None
    for st in states:
        found = crin_mod.lookup(key, state=st)
        sample = found
        if found.get("word") == "ON LIST":
            hits.append(st)
        elif found.get("institution"):
            elsewhere = True
    if hits:
        inst = (sample or {}).get("institution") or {"name": label, "id": key}
        body["word"] = "ON DESK"
        body["halt"] = False
        body["id"] = key
        body["in_states"] = hits
        body["institution"] = {"name": inst.get("name") or label, "id": inst.get("id") or key}
        body["claim"] = CLAIM_ON
        return body
    body["error"] = "off_desk"
    body["word"] = "HALT"
    body["halt"] = True
    body["claim"] = CLAIM_OFF if elsewhere or sample else CLAIM_NAME
    body["reason"] = body["claim"]
    return body


def public_box(seat: str, q: str = "", action: str = "check") -> dict[str, Any]:
    action = (action or "check").strip().lower()
    seat = (seat or "").strip()
    q = (q or "").strip()
    out: dict[str, Any] = {
        "spec": SPEC,
        "seat": seat,
        "q": q,
        "action": action,
        "ran": bool(q),
        "word": None,
        "name_rule": NAME_RESOLVE,
        "scope": SCOPE,
        "result": {},
        "states": [],
    }
    if not seat:
        return out
    found = put(seat, q) if action == "put" else lookup(seat, q)
    out["result"] = found
    out["word"] = found.get("word")
    out["halt"] = found.get("word") == "HALT"
    out["claim"] = found.get("claim")
    out["states"] = found.get("states") or []
    return out


def head(public_url: str = "") -> dict[str, Any]:
    base = (public_url or "").rstrip("/")
    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": (
            "Whether this reinsurer is passported in this ceding desk's states. "
            "CRIN ON LIST in another state is not enough. Not a credit score."
        ),
        "max_states": MAX_STATES,
        "urls": {
            "head": f"{base}/.well-known/ceded.json" if base else "/.well-known/ceded.json",
            "lookup": f"{base}/v1/ceded" if base else "/v1/ceded",
            "page": f"{base}/ceded" if base else "/ceded",
        },
        "their_production": False,
    }


def stamp_receipt(body: dict[str, Any], *, public_url: str) -> dict[str, Any]:
    word = body.get("word")
    if not word:
        return body
    base = (public_url or "").rstrip("/")
    event_id = str(uuid.uuid4())
    verify = f"{base}/v1/verify?event_id={event_id}" if base else f"/v1/verify?event_id={event_id}"
    event_id = db_mod.record_bind_event(
        fuse_id="fuse_ceded",
        decision=str(word),
        job_id=str(body.get("seat") or (body.get("result") or {}).get("seat") or "ceded"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word == "HALT" or bool(body.get("halt")),
            "verdict": word,
            "seat": str(body.get("seat") or (body.get("result") or {}).get("seat") or ""),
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
