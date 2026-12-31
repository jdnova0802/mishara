"""Desk file — one paste across the live books, not a credit score.

Each hashed book answers for itself. Ambiguous is HALT, not a pick-list.
Unmatched is NOT ON BOOK, not a pass. A closed FDIC charter is HALT on that
row. The file word is HALT if any row stops the desk; otherwise FILE.
"""
from __future__ import annotations

import uuid
from typing import Any

SPEC = "gate-file-v1"
SCOPE = (
    "One paste against the live hashed books: QUSFI, CRIN, JDX, IID, G-SIB, "
    "IRES, NY Fed primary dealers, FDIC failed banks, CHIPS, CHAPS, Basel 0% MDBs, QUSFI control tree, GLEIF ultimate parent, FDIC vs GLEIF parent mismatch, CHIPS vs FDIC failed, QUSFI vs keep pulse, OCC open vs QUSFI, GLEIF LEI clock, GLEIF reporting exception vs FDIC parent, OpenAI Help vs EU Terms UK provider, Stripe Inc vs LLC, Google Cloud header vs addendum. Each row is that "
    "book's word. Ambiguous is HALT, not a pick-list. Unmatched is NOT ON BOOK, "
    "not a finding that the name is safe. Not a credit score."
)
NAME_RESOLVE = (
    "A paste has to uniquely match on a book, or that row is HALT. "
    "Ambiguous is not a pick-list. Off a book is NOT ON BOOK, not a pass."
)
CLAIM_FILE = (
    "This is a desk file, not a score. Read each row. NOT ON BOOK is not a pass. "
    "Not a credit score."
)
CLAIM_HALT = (
    "At least one hashed book HALTs this paste. Ambiguous, off-list QUSFI, or a "
    "closed FDIC charter stops the desk. Not a credit score."
)

BOOKS: tuple[tuple[str, str, str], ...] = (
    ("qusfi", "QUSFI LOC issuers", "/qusfi"),
    ("crin", "CRIN passport", "/crin"),
    ("jdx", "RJ / QJ jurisdictions", "/jdx"),
    ("iid", "IID alien insurers", "/iid"),
    ("gsib", "FSB G-SIBs", "/gsib"),
    ("ires", "FSB insurer resolution", "/ires"),
    ("pdeal", "NY Fed primary dealers", "/pdeal"),
    ("fail", "FDIC failed banks", "/fail"),
    ("chips", "CHIPS HVPS", "/chips"),
    ("chaps", "CHAPS sterling HVPS", "/chaps"),
    ("mdb", "Basel 0% MDBs", "/mdb"),
    ("tree", "QUSFI control tree", "/tree"),
    ("parent", "GLEIF ultimate parent", "/parent"),
    ("mismatch", "FDIC vs GLEIF parent", "/mismatch"),
    ("conflict", "CHIPS vs FDIC failed", "/conflict"),
    ("stale", "QUSFI vs keep pulse", "/stale"),
    ("open", "OCC open vs QUSFI", "/open"),
    ("lei", "GLEIF LEI clock", "/lei"),
    ("exception", "GLEIF exception vs FDIC", "/exception"),
    ("uk", "OpenAI Help vs EU Terms", "/uk"),
    ("inc", "Stripe Inc vs LLC", "/inc"),
    ("began", "Google header vs addendum", "/began"),
)


def _load(name: str):
    try:
        from gate import (
            chaps,
            chips,
            conflict,
            crin,
            fail,
            gsib,
            iid,
            ires,
            jdx,
            mismatch,
            mdb,
            pdeal,
            parent,
            qusfi,
            stale,
            tree,
        )
        from gate import lei as lei_mod
        from gate import exception as exception_mod
        from gate import open as open_mod
        from gate import uk as uk_mod
        from gate import inc as inc_mod
        from gate import began as began_mod
    except ImportError:
        import chaps
        import chips
        import conflict
        import crin
        import fail
        import gsib
        import iid
        import ires
        import jdx
        import mismatch
        import mdb
        import pdeal
        import parent
        import qusfi
        import stale
        import tree
        import lei as lei_mod
        import exception as exception_mod
        import open as open_mod
        import uk as uk_mod
        import inc as inc_mod
        import began as began_mod
    return {
        "qusfi": qusfi,
        "crin": crin,
        "jdx": jdx,
        "iid": iid,
        "gsib": gsib,
        "ires": ires,
        "pdeal": pdeal,
        "fail": fail,
        "chips": chips,
        "chaps": chaps,
        "mdb": mdb,
        "tree": tree,
        "parent": parent,
        "mismatch": mismatch,
        "conflict": conflict,
        "stale": stale,
        "open": open_mod,
        "lei": lei_mod,
        "exception": exception_mod,
        "uk": uk_mod,
        "inc": inc_mod,
        "began": began_mod,
    }[name]


def _ask(name: str, q: str) -> dict[str, Any]:
    mod = _load(name)
    if name == "qusfi":
        box = mod.public_box(q)
        found = dict(box.get("result") or {})
        found["word"] = box.get("word")
        found["as_of"] = box.get("current_as_of") or found.get("as_of")
        return found
    if name == "crin":
        return mod.lookup(q)
    if name == "jdx":
        return mod.lookup(q)
    return mod.lookup(q)


def _row_word(found: dict[str, Any]) -> str:
    err = found.get("error")
    match = (found.get("name_resolve") or {}).get("match")
    if err == "ambiguous" or match == "ambiguous":
        return "HALT"
    if err in {"unmatched", "missing_id", "empty"} or match in {"unmatched", "empty"}:
        return "NOT ON BOOK"
    word = str(found.get("word") or "")
    if word == "OFF LIST":
        return "OFF LIST"
    if word in {
        "ON LIST",
        "ON TREE",
        "ON PARENT",
        "MATCH",
        "MISMATCH",
        "CLEAR",
        "CONFLICT",
        "CURRENT",
        "STALE",
        "UNPROBED",
        "OPEN",
        "ISSUED",
        "LAPSED",
        "NAMED",
        "EXCEPTION",
        "HALT",
        "NOT ON BOOK",
    }:
        return word
    if found.get("halt"):
        return "HALT"
    if found.get("institution") and not word:
        return "ON LIST"
    if not word:
        return "NOT ON BOOK"
    return word


def _row_halt(word: str) -> bool:
    return word in {"HALT", "OFF LIST", "MISMATCH", "CONFLICT", "STALE", "OPEN", "LAPSED", "EXCEPTION"}


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _row_exhibit(key: str, found: dict[str, Any], word: str) -> dict[str, Any]:
    """Identifier, matched label, deciding PDF, and QUSFI drop — so a stranger can check the row."""
    inst = _as_dict(found.get("institution"))
    name_res = _as_dict(found.get("name_resolve"))
    current = _as_dict(found.get("current"))
    prior = _as_dict(found.get("prior"))
    curr_inst = _as_dict(current.get("institution"))
    prior_inst = _as_dict(prior.get("institution"))
    sources = _as_dict(found.get("sources"))
    ident = found.get("id") or inst.get("id") or curr_inst.get("id") or prior_inst.get("id")
    matched = (
        inst.get("name")
        or inst.get("label")
        or curr_inst.get("label")
        or curr_inst.get("name")
        or prior_inst.get("label")
        or prior_inst.get("name")
        or (name_res.get("id") if name_res.get("match") == "unique" else None)
    )
    source = (
        found.get("source_url")
        or current.get("source_url")
        or sources.get("pdf")
    )
    if key == "qusfi" and word == "OFF LIST":
        source = current.get("source_url") or source
        ident = found.get("id") or ident
        matched = prior_inst.get("label") or curr_inst.get("label") or matched
    as_of = found.get("as_of") or found.get("current_as_of")
    if not as_of and current.get("as_of"):
        as_of = current.get("as_of")
    out: dict[str, Any] = {
        "id": ident,
        "matched": matched,
        "source_url": source,
        "as_of": as_of,
    }
    if key == "qusfi" and prior.get("on_list") and not current.get("on_list"):
        try:
            from gate import qusfi as qusfi_mod
        except ImportError:
            import qusfi as qusfi_mod
        out["change"] = {
            "kind": "dropped",
            "from": prior.get("as_of"),
            "to": current.get("as_of"),
            "id": ident,
            "label": prior_inst.get("label") or matched,
            "note": found.get("not_a_claim") or qusfi_mod.NOT_A_CLAIM,
            "statute": found.get("grandfather") or qusfi_mod.GRANDFATHER,
        }
    return out


def _lead_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Halt rows first (QUSFI if present), then G-SIB still on list — not the whole grid."""
    halt = [r for r in rows if r.get("halt")]
    halt.sort(key=lambda r: 0 if r.get("book") == "qusfi" else 1)
    if not halt:
        return []
    seen = {r.get("book") for r in halt}
    extra = [
        r
        for r in rows
        if r.get("book") == "gsib" and r.get("word") == "ON LIST" and r.get("book") not in seen
    ]
    return halt + extra


def lookup(ident: str) -> dict[str, Any]:
    q = (ident or "").strip()
    body: dict[str, Any] = {
        "spec": SPEC,
        "q": q,
        "scope": SCOPE,
        "name_rule": NAME_RESOLVE,
        "not_a_score": True,
        "their_production": False,
        "rows": [],
    }
    if not q:
        body["error"] = "empty"
        return body
    halt_n = 0
    on_n = 0
    for key, label, path in BOOKS:
        found = _ask(key, q)
        word = _row_word(found)
        halt = _row_halt(word)
        if halt:
            halt_n += 1
        if word in {"ON LIST", "ON TREE", "ON PARENT", "MATCH", "CLEAR", "CURRENT", "UNPROBED", "ISSUED", "NAMED"}:
            on_n += 1
        exhibit = _row_exhibit(key, found, word)
        row: dict[str, Any] = {
            "book": key,
            "label": label,
            "path": path,
            "word": word,
            "halt": halt,
            "as_of": exhibit.get("as_of"),
            "id": exhibit.get("id"),
            "matched": exhibit.get("matched"),
            "source_url": exhibit.get("source_url"),
            "name": exhibit.get("matched"),
            "claim": found.get("claim") or found.get("reason"),
        }
        if exhibit.get("change"):
            row["change"] = exhibit["change"]
        body["rows"].append(row)
    if halt_n:
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = CLAIM_HALT
    else:
        body["word"] = "FILE"
        body["halt"] = False
        body["claim"] = CLAIM_FILE
    body["halt_rows"] = halt_n
    body["on_list_rows"] = on_n
    body["lead"] = _lead_rows(body["rows"])
    body["reason"] = body["claim"]
    return body


def public_box(q: str) -> dict[str, Any]:
    text = (q or "").strip()
    out: dict[str, Any] = {
        "spec": SPEC,
        "q": text,
        "ran": bool(text),
        "word": None,
        "name_rule": NAME_RESOLVE,
        "scope": SCOPE,
        "result": {},
        "rows": [],
        "lead": [],
    }
    if not text:
        return out
    found = lookup(text)
    out["result"] = found
    out["word"] = found.get("word")
    out["halt"] = found.get("halt")
    out["claim"] = found.get("claim")
    out["rows"] = found.get("rows") or []
    out["lead"] = found.get("lead") or []
    return out


def head(public_url: str = "") -> dict[str, Any]:
    base = (public_url or "").rstrip("/")
    books: dict[str, Any] = {}
    for key, _label, path in BOOKS:
        mod = _load(key)
        h = mod.head(base)
        books[key] = {"as_of": h.get("as_of"), "path": path, "count": h.get("count")}
    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": (
            "One paste across the live hashed books. Each row is that book's word. "
            "Not a credit score."
        ),
        "books": books,
        "urls": {
            "head": f"{base}/.well-known/file.json" if base else "/.well-known/file.json",
            "lookup": f"{base}/v1/file" if base else "/v1/file",
            "page": f"{base}/file" if base else "/file",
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
    rows = body.get("rows") or (body.get("result") or {}).get("rows") or []
    event_id = db_mod.record_bind_event(
        fuse_id="fuse_desk",
        decision=str(word),
        job_id=str(body.get("q") or (body.get("result") or {}).get("q") or "desk"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word == "HALT" or bool(body.get("halt")),
            "verdict": word,
            "rows": [
                {
                    "book": r.get("book"),
                    "word": r.get("word"),
                    "as_of": r.get("as_of"),
                    "id": r.get("id"),
                    "matched": r.get("matched"),
                    "source_url": r.get("source_url"),
                }
                for r in rows
            ],
            "lead": [
                {"book": r.get("book"), "word": r.get("word"), "id": r.get("id")}
                for r in (body.get("lead") or (body.get("result") or {}).get("lead") or [])
            ],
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
