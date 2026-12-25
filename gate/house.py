"""House book — this desk's names, not a public list.

A seat is one desk. Unique QUSFI ON LIST can be put on that desk. A check
that is on QUSFI but not on this house is HALT for this seat. Empty house
is HALT. Ambiguous is HALT. Not a credit score. Not a second QUSFI list.
"""
from __future__ import annotations

import uuid
from typing import Any

SPEC = "gate-house-v1"
MAX_NAMES = 8
CLAIM_EMPTY = (
    "This desk has no names on its house yet. That is HALT, not a pass. "
    "Put a unique QUSFI ON LIST name on this seat first. Not a credit score."
)
CLAIM_OFF_HOUSE = (
    "This name is not on this desk's house. Even a QUSFI ON LIST name is HALT "
    "here unless this seat put it on. Not a credit score. Not a second public list."
)
CLAIM_NOT_QUSFI = (
    "This name is not a unique QUSFI ON LIST issuer. It cannot go on a house. "
    "Ambiguous is HALT, not a pick-list. Not a credit score."
)
CLAIM_FULL = (
    "This desk already has eight names. That is HALT, not a dump. Bind Room "
    "is the named check if this seat needs a different house."
)
CLAIM_ON = (
    "On this desk's house. Unique QUSFI ON LIST and put on this seat. "
    "Not a credit score. Not a finding that a letter is genuine."
)
SCOPE = (
    "One seat, this desk's hashed QUSFI names. Put requires a unique QUSFI ON LIST "
    "issuer. Check against this house: on it is ON HOUSE; off it is HALT even if "
    "QUSFI would say ON LIST. Empty house is HALT. Not a credit score. Not a "
    "public 17-name book."
)
NAME_RESOLVE = (
    "A name has to uniquely match one QUSFI issuer before it can sit on this house. "
    "Ambiguous is HALT, not a pick-list."
)

try:
    from gate import db as db_mod
    from gate import qusfi as qusfi_mod
except ImportError:
    import db as db_mod
    import qusfi as qusfi_mod


def _ensure() -> None:
    with db_mod.db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS house_seats (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS house_names (
                seat_id TEXT NOT NULL,
                aba TEXT NOT NULL,
                label TEXT NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (seat_id, aba),
                FOREIGN KEY (seat_id) REFERENCES house_seats(id)
            )
            """
        )


def mint_seat() -> str:
    _ensure()
    seat = uuid.uuid4().hex
    with db_mod.db() as conn:
        conn.execute(
            "INSERT INTO house_seats (id, created_at) VALUES (?, ?)",
            (seat, db_mod.utc_now()),
        )
    return seat


def _names(seat: str) -> list[dict[str, str]]:
    _ensure()
    with db_mod.db() as conn:
        rows = conn.execute(
            "SELECT aba, label FROM house_names WHERE seat_id = ? ORDER BY created_at",
            (seat,),
        ).fetchall()
    return [{"id": r["aba"], "name": r["label"]} for r in rows]


def _seat_exists(seat: str) -> bool:
    _ensure()
    if not seat:
        return False
    with db_mod.db() as conn:
        row = conn.execute("SELECT id FROM house_seats WHERE id = ?", (seat,)).fetchone()
    return bool(row)


def _qusfi_unique_on(q: str) -> dict[str, Any]:
    box = qusfi_mod.public_box(q)
    found = box.get("result") or {}
    inst = ((found.get("current") or {}).get("institution")) or {}
    return {
        "q": q,
        "word": box.get("word"),
        "id": found.get("id") or inst.get("id"),
        "label": inst.get("label") or inst.get("name") or found.get("id"),
        "name_resolve": found.get("name_resolve") or box.get("result"),
    }


def put(seat: str, q: str) -> dict[str, Any]:
    seat = (seat or "").strip()
    q = (q or "").strip()
    body: dict[str, Any] = {
        "spec": SPEC,
        "seat": seat,
        "q": q,
        "scope": SCOPE,
        "not_a_score": True,
        "their_production": False,
    }
    if not _seat_exists(seat):
        body["error"] = "missing_seat"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = "This seat is not a house. Mint one first. Not a credit score."
        body["reason"] = body["claim"]
        return body
    names = _names(seat)
    body["house"] = names
    if not q:
        body["error"] = "empty"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = CLAIM_EMPTY if not names else NAME_RESOLVE
        body["reason"] = body["claim"]
        return body
    hit = _qusfi_unique_on(q)
    if hit.get("word") != "ON LIST" or not hit.get("id"):
        body["error"] = "not_qusfi"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = CLAIM_NOT_QUSFI
        body["reason"] = CLAIM_NOT_QUSFI
        body["qusfi"] = hit
        return body
    aba = str(hit["id"])
    if any(n["id"] == aba for n in names):
        body["word"] = "ON HOUSE"
        body["halt"] = False
        body["id"] = aba
        body["institution"] = {"name": hit["label"], "id": aba}
        body["claim"] = CLAIM_ON
        return body
    if len(names) >= MAX_NAMES:
        body["error"] = "full"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = CLAIM_FULL
        body["reason"] = CLAIM_FULL
        return body
    with db_mod.db() as conn:
        conn.execute(
            "INSERT INTO house_names (seat_id, aba, label, created_at) VALUES (?, ?, ?, ?)",
            (seat, aba, str(hit["label"]), db_mod.utc_now()),
        )
    body["house"] = _names(seat)
    body["word"] = "ON HOUSE"
    body["halt"] = False
    body["id"] = aba
    body["institution"] = {"name": hit["label"], "id": aba}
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
        body["claim"] = "This seat is not a house. Mint one first. Not a credit score."
        body["reason"] = body["claim"]
        return body
    names = _names(seat)
    body["house"] = names
    if not q:
        body["word"] = None
        body["halt"] = False
        if not names:
            body["claim"] = CLAIM_EMPTY
        return body
    hit = _qusfi_unique_on(q)
    aba = str(hit.get("id") or "")
    if hit.get("word") == "ON LIST" and aba and any(n["id"] == aba for n in names):
        body["word"] = "ON HOUSE"
        body["halt"] = False
        body["id"] = aba
        body["institution"] = {"name": hit["label"], "id": aba}
        body["claim"] = CLAIM_ON
        return body
    body["error"] = "off_house"
    body["word"] = "HALT"
    body["halt"] = True
    body["qusfi"] = {"word": hit.get("word"), "id": aba or None}
    body["claim"] = CLAIM_OFF_HOUSE if hit.get("word") == "ON LIST" else CLAIM_NOT_QUSFI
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
        "ran": bool(q) or action == "put",
        "word": None,
        "name_rule": NAME_RESOLVE,
        "scope": SCOPE,
        "result": {},
        "house": [],
    }
    if not seat:
        return out
    if action == "put":
        found = put(seat, q)
    else:
        found = lookup(seat, q)
    out["result"] = found
    out["word"] = found.get("word")
    out["halt"] = found.get("word") == "HALT"
    out["claim"] = found.get("claim")
    out["house"] = found.get("house") or _names(seat) if _seat_exists(seat) else []
    out["verify_url"] = found.get("verify_url")
    out["receipt_hash"] = found.get("receipt_hash")
    out["receipt_json"] = found.get("receipt_json")
    out["event_id"] = found.get("event_id")
    return out


def head(public_url: str = "") -> dict[str, Any]:
    base = (public_url or "").rstrip("/")
    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": (
            "Whether this name is on this desk's house. QUSFI ON LIST is not enough. "
            "Not a credit score."
        ),
        "max_names": MAX_NAMES,
        "urls": {
            "head": f"{base}/.well-known/house.json" if base else "/.well-known/house.json",
            "lookup": f"{base}/v1/house" if base else "/v1/house",
            "page": f"{base}/house" if base else "/house",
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
        fuse_id="fuse_house",
        decision=str(word),
        job_id=str(body.get("seat") or (body.get("result") or {}).get("seat") or "house"),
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
