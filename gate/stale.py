"""QUSFI paste vs keep pulse — not a credit score.

Finding, not ingest. Unique QUSFI ON LIST is CURRENT if the production PDF
hash still matches the vendored book, STALE if the pulse says the PDF moved,
UNPROBED if this process did not fetch. Ambiguous is HALT. Off QUSFI is
NOT ON BOOK.
"""
from __future__ import annotations

import uuid
from typing import Any

try:
    from gate import keep as keep_mod
    from gate import qusfi as qusfi_mod
    from gate import watch_qusfi as watch_mod
except ImportError:
    import keep as keep_mod
    import qusfi as qusfi_mod
    import watch_qusfi as watch_mod

SPEC = "gate-stale-v1"
CLAIM_CURRENT = (
    "This paste uniquely matches the current hashed QUSFI book, and the keep pulse "
    "still matches the vendored production PDF hash. That is CURRENT, not a score."
)
CLAIM_STALE = (
    "This paste uniquely matches a hashed QUSFI issuer, and the keep pulse says the "
    "production PDF hash moved. The bound book is STALE. Not a credit score."
)
CLAIM_UNPROBED = (
    "This paste uniquely matches the current hashed QUSFI book. This process did not "
    "fetch the production PDF. That is UNPROBED, not CURRENT. Not a credit score."
)
CLAIM_OFF = (
    "This paste is not uniquely on the current QUSFI book, so pulse versus bound hash "
    "cannot be compared. That is NOT ON BOOK, not a pass. Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match one hashed QUSFI issuer. That is HALT, not a pick-list."
)
SCOPE = (
    "Finding, not ingest: unique QUSFI paste versus the keep pulse PDF hash. "
    "CURRENT if the live PDF still matches the vendored book. STALE if it moved. "
    "UNPROBED if this process skipped the fetch. Ambiguous is HALT. Off QUSFI is "
    "NOT ON BOOK. Not a credit score."
)
NAME_RESOLVE = (
    "A name or ABA has to uniquely match one hashed QUSFI issuer on the current book. "
    "Ambiguous is HALT, not a pick-list."
)


def lookup(ident: str, beat: dict[str, Any] | None = None) -> dict[str, Any]:
    q = (ident or "").strip()
    box = qusfi_mod.public_box(q)
    found = dict(box.get("result") or {})
    pulse = dict(beat) if beat is not None else keep_mod.pulse()
    vendored = watch_mod.vendored_current()
    body: dict[str, Any] = {
        "spec": SPEC,
        "q": q,
        "as_of": box.get("current_as_of") or qusfi_mod.CURRENT_AS_OF,
        "scope": SCOPE,
        "not_a_score": True,
        "their_production": False,
        "qusfi_word": box.get("word"),
        "pulse": {
            "probed": pulse.get("probed"),
            "pdf_match": pulse.get("pdf_match"),
            "word": pulse.get("word"),
            "current_as_of": pulse.get("current_as_of"),
        },
        "vendored_pdf_sha256": vendored.get("pdf_sha256"),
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
    inst = found.get("institution") or found
    body["id"] = found.get("id") or inst.get("id")
    body["institution"] = {"name": inst.get("label") or inst.get("name"), "id": found.get("id")}
    if pulse.get("pdf_match") is False:
        body["word"] = "STALE"
        body["halt"] = True
        body["claim"] = CLAIM_STALE
        body["reason"] = CLAIM_STALE
        return body
    if pulse.get("probed") and pulse.get("pdf_match") is True:
        body["word"] = "CURRENT"
        body["halt"] = False
        body["claim"] = CLAIM_CURRENT
        body["reason"] = CLAIM_CURRENT
        return body
    body["word"] = "UNPROBED"
    body["halt"] = False
    body["claim"] = CLAIM_UNPROBED
    body["reason"] = CLAIM_UNPROBED
    return body


def public_box(q: str, beat: dict[str, Any] | None = None) -> dict[str, Any]:
    text = (q or "").strip()
    out: dict[str, Any] = {
        "spec": SPEC,
        "q": text,
        "ran": bool(text),
        "word": None,
        "current_as_of": qusfi_mod.CURRENT_AS_OF,
        "name_rule": NAME_RESOLVE,
        "scope": SCOPE,
        "result": {},
    }
    if not text:
        return out
    found = lookup(text, beat=beat)
    out["result"] = found
    out["word"] = found.get("word")
    out["halt"] = found.get("word") in {"HALT", "STALE"}
    out["claim"] = found.get("claim")
    return out


def head(public_url: str = "") -> dict[str, Any]:
    vendored = watch_mod.vendored_current()
    beat = keep_mod.pulse()
    base = (public_url or "").rstrip("/")
    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": (
            "Whether the unique QUSFI paste is still bound to a production PDF the pulse matches. "
            "Not a credit score. Not ingest."
        ),
        "as_of": vendored.get("as_of"),
        "sources": {"pdf_sha256": vendored.get("pdf_sha256")},
        "pulse": {
            "probed": beat.get("probed"),
            "pdf_match": beat.get("pdf_match"),
            "word": beat.get("word"),
        },
        "urls": {
            "head": f"{base}/.well-known/stale.json" if base else "/.well-known/stale.json",
            "lookup": f"{base}/v1/stale" if base else "/v1/stale",
            "page": f"{base}/stale" if base else "/stale",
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
        fuse_id="fuse_stale",
        decision=str(word),
        job_id=str(body.get("id") or inst.get("id") or "stale"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word in {"HALT", "STALE"} or bool(body.get("halt")),
            "verdict": word,
            "pdf_match": (body.get("pulse") or {}).get("pdf_match"),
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
