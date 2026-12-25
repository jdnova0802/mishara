"""QUSFI lookup — Model 785 credit-for-reinsurance LOC issuers, not a bank score.

Public NAIC SVO lists, dated, hashed. Confirmation by phone or email-on-the-instrument
is HALT. Off the current list means the next evergreen/renewal cannot support surplus
credit; Model 786 §11A(3) grandfathers paper that was acceptable at issuance until
expiry, extension, renewal, modification, or amendment.
"""
from __future__ import annotations

import calendar
import json
import os
import re
import uuid
from datetime import date
from typing import Any

SPEC = "gate-qusfi-v1"
CURRENT_AS_OF = "2026-11-30"
PRIOR_AS_OF = "2025-12-31"
CLAIM_ABA_CHECKSUM = (
    "ABA check digit failed (weights 3-7-1). That is a typo, not a list word."
)
CLAIM_LEI_CHECKSUM = (
    "LEI check digit failed (ISO 17442 mod 97-10). That is a typo, not a list word."
)
CLAIM_EVERGREEN = (
    "Model 786 §13 requires a term of at least one year and an evergreen clause "
    "with at least 30 days' written notice before expiry or non-renewal. "
    "A shorter window is HALT. This is the face of the letter, not a list date."
)
PART4_CAP = 40
PART4_SPEC = "gate-qusfi-part4-v1"
CCB_NY_ABA = "26014685"
BOC_NY_ABA = "26003269"
ABC_NY_ABA = "133951245"
FINEMARK_ABA = "067016231"
COMERICA_ABA = "111000753"
FIRST_INTERSTATE_EIN = "810192860"
FIRST_INTERSTATE_ABA = "092901683"
# SVO listed First Interstate under EIN. Schedule F wants the routing ABA.
ID_ALIASES = {
    FIRST_INTERSTATE_EIN: FIRST_INTERSTATE_ABA,
}
# Dropped current-list ABA → successor still on the book. 8-K dates are charter facts.
SUCCESSORS = {
    COMERICA_ABA: {
        "successor_name": "Fifth Third Bank, National Association",
        "successor_aba": "042000314",
        "event": "Merged into Fifth Third. Charter ceased.",
        "effective": "2026-02-01",
        "source": "https://www.sec.gov/Archives/edgar/data/35527/000119312526032625/d642888d8k.htm",
    },
    "084201278": {
        "successor_name": "The Huntington National Bank",
        "successor_aba": "044000024",
        "event": "Merged into Huntington. Charter ceased.",
        "effective": "2026-02-01",
        "source": "https://www.sec.gov/Archives/edgar/data/49196/000114036126003083/ef20064500_8k.htm",
    },
    "113024164": {
        "successor_name": "The Huntington National Bank",
        "successor_aba": "044000024",
        "event": "Merged into Huntington. Charter ceased.",
        "effective": "2025-10-20",
        "source": "https://www.sec.gov/Archives/edgar/data/49196/000114036125038574/ef20057398_8k.htm",
    },
    "113025723": {
        "successor_name": "Prosperity Bank",
        "successor_aba": "111093715",
        "event": "Merged into Prosperity. Brand stays until March 2027.",
        "effective": "2026-07-01",
        "source": "https://www.sec.gov/Archives/edgar/data/1068851/000119312526291486/d109409d8k.htm",
    },
    FINEMARK_ABA: {
        "successor_name": "Commerce Bank",
        "successor_aba": "101000019",
        "event": "Merged into Commerce. Charter ceased.",
        "effective": "2026-01-01",
        "source": "https://www.sec.gov/Archives/edgar/data/22356/000110465926000016/tm2534427d1_8k.htm",
    },
}

CURRENT_URL = "https://staspoprodcus01.blob.core.windows.net/svo/svo_qusfi_list.pdf"
PRIOR_URL = (
    "https://content.naic.org/sites/default/files/"
    "svo-archive-2025-qualified-us-financial-institutions-qufsi.pdf"
)
MODEL_785 = "https://content.naic.org/sites/default/files/model-law-785.pdf"
MODEL_786 = "https://content.naic.org/sites/default/files/model-law-786.pdf"
ARTEMIS_CORINTHIAN = (
    "https://www.artemis.bm/news/"
    "vesttoo-collateral-loc-issues-werent-spotted-by-multiple-parties-involved/"
)
AIRROC_VESTTOO = (
    "https://www.airrocupdate.org/letters-of-credit-the-good-the-bad-and-the-vesttoo"
)
Y5410 = (
    "https://assets.lloyds.com/media/37cc57c7-df41-4058-a085-628c4b0ad478/Y5410.pdf"
)
Y5410_DATED = "2023-10-03"
Y5410_SPEC = "lloyds-y5410-v1"

SCOPE = (
    "NAIC Credit for Reinsurance Model Law (#785) section 3C(1) and section 4A — "
    "issuers of letters of credit as collateral in reinsurance arrangements. "
    "Not a general bank creditworthiness score. The SVO list footer forbids other uses."
)
GRANDFATHER = (
    "Letters of credit meeting applicable standards of issuer acceptability as of "
    "the dates of their issuance (or confirmation) shall, notwithstanding the "
    "issuing (or confirming) institution's subsequent failure to meet applicable "
    "standards of issuer acceptability, continue to be acceptable as security until "
    "their expiration, extension, renewal, modification or amendment, whichever "
    "first occurs. (NAIC Model 786 §11A(3).)"
)
CLAIM_OFF_LIST = (
    "This issuer is off the current list, so the next evergreen/renewal cannot "
    "support surplus credit."
)
CLAIM_NEITHER = (
    "Neither the issuer nor the named confirmer is on the current list, so the next "
    "evergreen/renewal cannot support surplus credit."
)
SECTION_13 = (
    "NAIC Model 786 §13 — a letter of credit is acceptable as security when it is "
    "issued or confirmed by a qualified U.S. financial institution."
)
BLANK_CONFIRMER = (
    "A blank confirmer is not BLOCK. Model 786 §13 tests issuer or confirmer; "
    "an unnamed confirmer leaves the issuer-only check in place."
)
CLAIM_NAME = (
    "Issuer name did not uniquely match one hashed QUSFI label. "
    "Ambiguous or unmatched names are HALT. This is not a similarity score."
)
NAME_RESOLVE = (
    "A Schedule F or LOC bank name is resolved only when it uniquely matches one "
    "hashed label on the dated lists. Ambiguous or unmatched names are HALT. "
    "This is not a similarity score and not a bank rating."
)
_NAME_SKIP = frozenset(
    {
        "THE",
        "INC",
        "LTD",
        "LLC",
        "CORP",
        "CORPORATION",
        "INCORPORATED",
        "LIMITED",
        "BRANCH",
    }
)
NOT_A_CLAIM = (
    "Existing letters issued while the issuer was qualified are not automatically dead."
)
CLAIM_Y5410 = (
    "Issuing-bank six-month confirm is missing or overdue. Lloyd's Y5410 "
    "(3 Oct 2023) may discount this LOC in the member's Funds at Lloyd's until "
    "the bank confirms."
)
NOT_A_CLAIM_Y5410 = (
    "Y5410 is a Lloyd's FAL discount right. It is not NAIC Model 785 surplus credit "
    "and it does not by itself kill a grandfathered US credit-for-reinsurance letter."
)

DEAD_CHANNELS = frozenset(
    {
        "phone",
        "voice",
        "call",
        "call_to_confirm",
        "voice_confirm",
        "email_on_instrument",
        "email",
        "domain_email",
        "fax",
    }
)
OWN_BANK_CHANNELS = frozenset(
    {
        "advised_mt760_via_own_bank",
        "mt760",
        "swift_advised_own_bank",
    }
)
PDF_CHANNELS = frozenset(
    {
        "pdf",
        "counterparty_pdf",
        "email",
        "courier",
        "email_on_instrument",
    }
)
MT799_CHANNELS = frozenset({"mt799", "mt759", "swift_pdf", "free_format"})
CLAIM_CHANNEL_PDF = (
    "A PDF is not delivery. Vesttoo letters were Word, letterhead, and a signature "
    "saved as PDF. Confirm has to come as an MT760 advised through the beneficiary's "
    "own bank."
)
CLAIM_CHANNEL_MT799 = (
    "MT799 is free-format narrative. ICE NGX (15 Jul 2025) rejects MT799 for "
    "collateral standby letters: issue is MT760, amend is MT767. A PDF of a SWIFT "
    "is not an advised MT760."
)
CLAIM_CHANNEL_PHONE = (
    "Phone, voice, or email-on-the-instrument confirmation is HALT. "
    "Corinthian voice- and email-confirmed CCB letters; AIRROC describes a "
    "fictitious employee and a spoofed bank phone. Only an MT760 advised "
    "through the beneficiary's own bank is an allowed channel."
)
RENEWAL_EVENTS = frozenset(
    {
        "renewal",
        "extension",
        "modification",
        "amendment",
        "evergreen",
        "new_issuance",
    }
)

def _parse_date(raw: str | None) -> date | None:
    s = (raw or "").strip()[:10]
    if not s:
        return None
    try:
        return date.fromisoformat(s)
    except ValueError:
        return None


def _add_calendar_months(d: date, months: int) -> date:
    total = d.month - 1 + months
    y = d.year + total // 12
    m = total % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def clocks() -> dict[str, Any]:
    return {
        "next_svo_list": (
            "QUSFI membership is the dated PDF. A later list replaces the set; "
            "it does not by itself kill paper grandfathered under Model 786 §11A(3)."
        ),
        "next_786_event": (
            "Grandfather ends at expiry, extension, renewal, modification, or "
            "amendment — whichever first occurs."
        ),
        "publication": {
            "cadence": "monthly",
            "live_url": CURRENT_URL,
            "note": (
                "SVO updates the list in real time internally and publishes the PDF "
                "monthly (QUSFI FAQ). Gate vendors the dated PDF hash. "
                "python3 gate/watch_qusfi.py hashes the live PDF and fails if it moved."
            ),
            "watch": "/watch/qusfi.py",
            "faq": "https://content.naic.org/sites/default/files/svo-qusfi-faq.pdf",
        },
        "lloyds_six_month_confirm": {
            "spec": Y5410_SPEC,
            "bulletin": "Y5410",
            "dated": Y5410_DATED,
            "months": 6,
            "scope": (
                "Member Funds at Lloyd's / ECA Tier 2 letters of credit, bank "
                "guarantees and life policies. Not NAIC Model 785 surplus credit."
            ),
            "rule": (
                "Lloyd's require all issuing banks to confirm the validity of each "
                "LOC issued on behalf of members on a six-monthly basis. If this "
                "confirmation is not provided, Lloyd's reserves the right to discount "
                "the value of the LOC as part of a member's FAL until the bank "
                "confirms. (Y5410, 3 Oct 2023.)"
            ),
            "lodging": (
                "LOCs supporting an Economic Capital Assessment must be lodged in "
                "accordance with the May/November FAL timetable."
            ),
            "source": Y5410,
            "apply": (
                "POST /v1/qusfi/check with lloyds_fal=yes and "
                "issuing_bank_confirm_at=YYYY-MM-DD"
            ),
            "not_a_claim": NOT_A_CLAIM_Y5410,
        },
    }


def lloyds_confirm(body: dict[str, Any]) -> dict[str, Any]:
    """Six-month issuing-bank confirm. FAL only. Opt-in via lloyds_fal=yes."""
    as_of = _parse_date(str(body.get("as_of") or "")) or date.today()
    out: dict[str, Any] = {
        "spec": Y5410_SPEC,
        "applied": False,
        "as_of": as_of.isoformat(),
        "not_naic_surplus_credit": True,
        "not_a_claim": NOT_A_CLAIM_Y5410,
        "source": Y5410,
    }
    flag = str(body.get("lloyds_fal") or "").strip().lower()
    if flag not in {"yes", "true", "1", "fal"}:
        out["hint"] = (
            "Set lloyds_fal=yes to apply the six-month issuing-bank confirm. "
            "This clock is Funds at Lloyd's, not Model 785 surplus credit."
        )
        return out
    out["applied"] = True
    confirm = _parse_date(
        str(body.get("issuing_bank_confirm_at") or body.get("lloyds_six_month_confirm_at") or "")
    )
    if confirm is None:
        out["ok"] = False
        out["confirm_at"] = None
        out["due"] = None
        out["reason"] = CLAIM_Y5410
        return out
    due = _add_calendar_months(confirm, 6)
    out["confirm_at"] = confirm.isoformat()
    out["due"] = due.isoformat()
    out["ok"] = as_of <= due
    if not out["ok"]:
        out["reason"] = CLAIM_Y5410
    return out


_DATA: dict[str, Any] | None = None


def _data_path() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "data", "qusfi_lists.json")


def load_lists() -> dict[str, Any]:
    global _DATA
    if _DATA is None:
        with open(_data_path(), encoding="utf-8") as fh:
            _DATA = json.load(fh)
    return _DATA


def _list_by_as_of(as_of: str) -> dict[str, Any]:
    for row in load_lists()["lists"]:
        if row["as_of"] == as_of:
            return row
    raise KeyError(as_of)


def _raw_index(as_of: str) -> dict[str, dict[str, Any]]:
    return {inst["id"]: inst for inst in _list_by_as_of(as_of)["institutions"]}


def _index(as_of: str) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for inst in _list_by_as_of(as_of)["institutions"]:
        for key in _id_keys(inst["id"]):
            out[key] = inst
    return out


def normalize_id(raw: str) -> str:
    text = (raw or "").strip().upper().replace("-", "").replace(" ", "")
    if text.isdigit():
        return text.lstrip("0") or "0"
    return text


def _id_keys(raw: str) -> list[str]:
    compact = (raw or "").strip().upper().replace("-", "").replace(" ", "")
    keys: list[str] = []
    for item in (compact, normalize_id(compact)):
        if item and item not in keys:
            keys.append(item)
        if item.isdigit() and 1 <= len(item) <= 9:
            padded = item.zfill(9)
            if padded not in keys:
                keys.append(padded)
    mapped = ID_ALIASES.get(compact) or ID_ALIASES.get(normalize_id(compact))
    if mapped:
        for item in _id_keys(mapped):
            if item not in keys:
                keys.append(item)
    else:
        for ein, aba in ID_ALIASES.items():
            aba_keys = [aba, normalize_id(aba), aba.zfill(9) if aba.isdigit() else aba]
            if compact in aba_keys or normalize_id(compact) in {normalize_id(aba), aba.zfill(9)}:
                for item in (ein, normalize_id(ein)):
                    if item and item not in keys:
                        keys.append(item)
    return keys


def canonical_id(raw: str) -> str:
    compact = (raw or "").strip().upper().replace("-", "").replace(" ", "")
    mapped = ID_ALIASES.get(compact) or ID_ALIASES.get(normalize_id(compact))
    if mapped:
        return mapped
    return compact or normalize_id(raw)


def aba_check_digit_ok(raw: str) -> bool | None:
    """Nine-digit ABA uses weights 3-7-1. Shorter ids and LEIs skip. False = typo."""
    compact = (raw or "").strip().replace("-", "").replace(" ", "")
    if not compact.isdigit() or len(compact) != 9:
        return None
    weights = (3, 7, 1, 3, 7, 1, 3, 7, 1)
    total = sum(int(digit) * weight for digit, weight in zip(compact, weights))
    return total % 10 == 0


def lei_check_digit_ok(raw: str) -> bool | None:
    """ISO 17442: 20-char LEI, letters A=10..Z=35, whole number mod 97 equals 1."""
    text = (raw or "").strip().upper().replace(" ", "").replace("-", "")
    if not re.fullmatch(r"[A-Z0-9]{20}", text):
        return None
    digits = "".join(str(ord(ch) - 55) if ch.isalpha() else ch for ch in text)
    return int(digits) % 97 == 1


def _checksum_fail(raw: str) -> dict[str, Any] | None:
    compact = (raw or "").strip().replace("-", "").replace(" ", "")
    if compact in ID_ALIASES or normalize_id(compact) in {
        normalize_id(k) for k in ID_ALIASES
    }:
        return None
    if aba_check_digit_ok(raw) is False:
        return {
            "match": "unmatched",
            "reason": CLAIM_ABA_CHECKSUM,
            "not_a_score": True,
            "checksum": False,
        }
    if lei_check_digit_ok(raw) is False:
        return {
            "match": "unmatched",
            "reason": CLAIM_LEI_CHECKSUM,
            "not_a_score": True,
            "checksum": False,
        }
    return None


def _name_tokens(raw: str) -> list[str]:
    parts = re.sub(r"[^A-Z0-9]+", " ", (raw or "").upper()).split()
    return [p for p in parts if p not in _NAME_SKIP]


def _name_norm(raw: str) -> str:
    return " ".join(_name_tokens(raw))


def _union_institutions() -> list[dict[str, Any]]:
    seen: dict[str, dict[str, Any]] = {}
    for row in load_lists()["lists"]:
        for inst in row.get("institutions") or []:
            ident = inst.get("id")
            if ident and ident not in seen:
                seen[ident] = inst
    return list(seen.values())


def resolve_name(raw: str | None) -> dict[str, Any]:
    """Unique hashed-label match only. Ambiguous is HALT. Not a score."""
    query = (raw or "").strip()
    tokens = _name_tokens(query)
    nq = " ".join(tokens)
    out: dict[str, Any] = {
        "query": query or None,
        "normalized": nq or None,
        "match": "skipped",
        "not_a_score": True,
        "id": None,
        "candidates": [],
        "rule": NAME_RESOLVE,
    }
    if not query:
        return out
    if len(nq) < 8 or not tokens:
        out["match"] = "unmatched"
        out["reason"] = CLAIM_NAME
        return out
    prefix: list[dict[str, Any]] = []
    substr: list[dict[str, Any]] = []
    for inst in _union_institutions():
        label = str(inst.get("label") or "")
        lt = _name_tokens(label)
        nl = " ".join(lt)
        if not nl:
            continue
        if tokens == lt[: len(tokens)] or lt == tokens[: len(lt)]:
            prefix.append(inst)
        if nq == nl or nq in nl or nl in nq:
            substr.append(inst)
    if len(prefix) == 1:
        hits = prefix
    elif len(substr) == 1:
        hits = substr
    elif len(prefix) > 1:
        hits = prefix
    else:
        hits = substr
    if len(hits) == 1:
        inst = hits[0]
        out["match"] = "unique"
        out["id"] = inst["id"]
        out["institution"] = inst
        return out
    out["match"] = "ambiguous" if hits else "unmatched"
    out["candidates"] = [{"id": h["id"], "label": h["label"]} for h in hits[:12]]
    out["candidate_count"] = len(hits)
    out["reason"] = CLAIM_NAME
    return out


def _ident_from_body(body: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
    raw_aba = str(body.get("aba") or body.get("id") or "")
    failed = _checksum_fail(raw_aba)
    if failed:
        return "", failed
    ident = canonical_id(raw_aba) if (raw_aba or "").strip() else ""
    name = str(body.get("issuer_name") or body.get("name") or "").strip()
    resolved = resolve_name(name) if name else None
    if ident and resolved and resolved.get("match") == "unique" and resolved.get("id") != ident:
        if not (set(_id_keys(ident)) & set(_id_keys(str(resolved.get("id") or "")))):
            return ident, {**resolved, "conflict": True, "reason": CLAIM_NAME}
    if not ident and resolved and resolved.get("match") == "unique":
        return str(resolved["id"]), resolved
    return ident, resolved


def _confirmer_from_body(body: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
    raw = str(body.get("confirmer_aba") or "").strip()
    failed = _checksum_fail(raw) or _checksum_fail(str(body.get("confirmer") or ""))
    if failed:
        return "", failed
    if not raw and str(body.get("confirmer") or "").strip().replace("-", "").replace(" ", "").isdigit():
        raw = str(body.get("confirmer") or "")
    name = str(body.get("confirmer_name") or "").strip()
    resolved = resolve_name(name) if name else None
    ident = canonical_id(raw) if raw else normalize_id(raw)
    if ident and resolved and resolved.get("match") == "unique" and resolved.get("id") != ident:
        if not (set(_id_keys(ident)) & set(_id_keys(str(resolved.get("id") or "")))):
            return ident, {**resolved, "conflict": True, "reason": CLAIM_NAME}
    if not ident and resolved and resolved.get("match") == "unique":
        return str(resolved["id"]), resolved
    return ident, resolved


def _list_meta(as_of: str) -> dict[str, Any]:
    row = _list_by_as_of(as_of)
    return {
        "as_of": row["as_of"],
        "title": row["title"],
        "source_url": row["source_url"],
        "pdf_sha256": row["pdf_sha256"],
        "institution_count": row["institution_count"],
    }


def _membership(as_of: str, ident: str) -> dict[str, Any]:
    idx = _index(as_of)
    inst = None
    for key in _id_keys(ident):
        inst = idx.get(key)
        if inst:
            break
    meta = _list_meta(as_of)
    out = dict(meta)
    out["on_list"] = inst is not None
    if inst:
        out["institution"] = inst
    return out


def successor_exhibit(ident: str) -> dict[str, Any] | None:
    keys = set(_id_keys(ident))
    dropped = None
    spec = None
    for aba, row in SUCCESSORS.items():
        if keys & set(_id_keys(aba)):
            dropped = aba
            spec = row
            break
    if not spec:
        return None
    succ = dict(spec)
    succ["dropped_aba"] = dropped
    on_list = bool(_membership(CURRENT_AS_OF, succ["successor_aba"]).get("on_list"))
    succ["on_current_list"] = on_list
    succ["claim"] = (
        f"This ABA died as a surplus-credit issuer. Successor {succ['successor_name']} "
        f"ABA {succ['successor_aba']} is "
        f"{'still qualified on the current book' if on_list else 'not on the current book'}. "
        "The next evergreen cannot keep the old bank."
    )
    succ["not_a_score"] = True
    return succ


def head(public_url: str = "") -> dict[str, Any]:
    base = (public_url or "").rstrip("/")
    current = _list_meta(CURRENT_AS_OF)
    prior = _list_meta(PRIOR_AS_OF)
    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": "Credit for reinsurance letters of credit. Not a bank score.",
        "current": current,
        "prior": prior,
        "grandfather": GRANDFATHER,
        "claim_when_off_current_list": CLAIM_OFF_LIST,
        "not_a_claim": NOT_A_CLAIM,
        "clocks": clocks(),
        "sources": {
            "model_785": MODEL_785,
            "model_786": MODEL_786,
            "artemis_corinthian_voice_email": ARTEMIS_CORINTHIAN,
            "airroc_spoofed_phone": AIRROC_VESTTOO,
            "lloyds_y5410": Y5410,
        },
        "confirmation": {
            "phone_or_email_on_instrument": "HALT",
            "advised_mt760_via_own_bank": "required_channel_for_any_clear",
            "call_to_confirm_path": False,
            "confirmer": {
                "field": "confirmer_aba",
                "statute": SECTION_13,
                "blank_is_not_block": True,
                "note": BLANK_CONFIRMER,
            },
            "name_resolve": {
                "field": "issuer_name",
                "confirmer_field": "confirmer_name",
                "not_a_score": True,
                "rule": NAME_RESOLVE,
            },
        },
        "urls": {
            "head": f"{base}/.well-known/qusfi.json" if base else "/.well-known/qusfi.json",
            "lookup": f"{base}/v1/qusfi" if base else "/v1/qusfi",
            "page": f"{base}/qusfi" if base else "/qusfi",
            "check": f"{base}/v1/qusfi/check" if base else "/v1/qusfi/check",
            "part4": f"{base}/v1/qusfi/part4" if base else "/v1/qusfi/part4",
            "receipt_json": f"{base}/v1/qusfi/receipt.json" if base else "/v1/qusfi/receipt.json",
            "diff": f"{base}/v1/qusfi/diff" if base else "/v1/qusfi/diff",
            "watch": f"{base}/watch/qusfi.py" if base else "/watch/qusfi.py",
            "keep": f"{base}/.well-known/keep.json" if base else "/.well-known/keep.json",
        },
        "their_production": False,
    }


def available_as_of() -> list[str]:
    return [row["as_of"] for row in load_lists()["lists"]]


def diff(from_as_of: str | None = None, to_as_of: str | None = None) -> dict[str, Any]:
    """Set difference of two dated QUSFI lists. Search as a drop list, not a database."""
    start = (from_as_of or PRIOR_AS_OF).strip()
    end = (to_as_of or CURRENT_AS_OF).strip()
    known = available_as_of()
    if start not in known or end not in known:
        return {
            "spec": SPEC,
            "error": "unknown_list_date",
            "known_as_of": known,
            "scope": SCOPE,
        }
    old = _raw_index(start)
    new = _raw_index(end)
    dropped_ids = sorted(set(old) - set(new), key=lambda i: (len(i), i))
    added_ids = sorted(set(new) - set(old), key=lambda i: (len(i), i))
    dropped = [old[i] for i in dropped_ids]
    added = [new[i] for i in added_ids]
    body: dict[str, Any] = {
        "spec": SPEC,
        "from": _list_meta(start),
        "to": _list_meta(end),
        "dropped": dropped,
        "added": added,
        "dropped_count": len(dropped),
        "added_count": len(added),
        "scope": SCOPE,
        "not_a_score": (
            "A dropped ABA is off the later list. That is not a credit rating. "
            "Model 786 §11A(3) still grandfathers paper that was acceptable at issuance."
        ),
        "claim_when_dropped": CLAIM_OFF_LIST,
        "not_a_claim": NOT_A_CLAIM,
        "their_production": False,
    }
    if CCB_NY_ABA in dropped_ids:
        body["example"] = {
            "id": CCB_NY_ABA,
            "label": old[CCB_NY_ABA]["label"],
            "claim": CLAIM_OFF_LIST,
        }
    return body


def confirmer_exhibit(raw: str | None) -> dict[str, Any]:
    """Hash a confirming-bank ABA against the same dated lists. Blank is not BLOCK."""
    aba = normalize_id(raw or "")
    if not aba:
        return {
            "named": False,
            "id": None,
            "blank_is_not_block": True,
            "statute": SECTION_13,
            "note": BLANK_CONFIRMER,
        }
    found = lookup(aba)
    return {
        "named": True,
        "id": aba,
        "blank_is_not_block": True,
        "statute": SECTION_13,
        "current": found.get("current"),
        "prior": found.get("prior"),
        "on_current_list": bool(found.get("current", {}).get("on_list")),
        "on_prior_list": bool(found.get("prior", {}).get("on_list")),
    }


def surplus_via(issuer_on_current: bool, confirmer: dict[str, Any]) -> str | None:
    if issuer_on_current:
        return "issuer"
    if confirmer.get("named") and confirmer.get("on_current_list"):
        return "confirmer"
    return None


def _field_to_aba(raw: str) -> tuple[str, dict[str, Any] | None]:
    """ABA digits or a unique hashed name. Ambiguous/unmatched name is not an ABA."""
    text = (raw or "").strip()
    compact = text.replace("-", "").replace(" ", "")
    if compact.isdigit() and len(compact) >= 6:
        failed = _checksum_fail(compact)
        if failed:
            return "", failed
        return compact, None
    lei = compact.upper()
    if re.fullmatch(r"[A-Z0-9]{20}", lei):
        failed = _checksum_fail(lei)
        if failed:
            return "", failed
        return lei, None
    if not text:
        return "", None
    resolved = resolve_name(text)
    if resolved.get("match") == "unique" and resolved.get("id"):
        return str(resolved["id"]), resolved
    return "", resolved


def _html_channel_claim(channel: str) -> str | None:
    """Blank channel leaves the list word (Monday ABA paste). Dead channel is HALT."""
    ch = (channel or "").strip().lower()
    if not ch:
        return None
    if ch in OWN_BANK_CHANNELS:
        return None
    if ch in MT799_CHANNELS:
        return CLAIM_CHANNEL_MT799
    if ch in PDF_CHANNELS:
        return CLAIM_CHANNEL_PDF
    return CLAIM_CHANNEL_PHONE


def _apply_html_channel(out: dict[str, Any]) -> dict[str, Any]:
    claim = _html_channel_claim(str(out.get("channel") or ""))
    if not claim or not out.get("ran"):
        return out
    result = out.get("result") if isinstance(out.get("result"), dict) else {}
    result["list_word"] = out.get("word")
    result["reason"] = claim
    result["channel"] = out.get("channel")
    out["result"] = result
    out["word"] = "HALT"
    return out


def evergreen_short(raw: str) -> bool:
    text = (raw or "").strip().lower()
    if not text:
        return False
    if text in {"ok", "30", "60", "90", "ge30", "evergreen_ok"}:
        return False
    if text in {"short", "lt30", "7", "15", "0", "none", "missing"}:
        return True
    try:
        return int(text) < 30
    except ValueError:
        return False


def _apply_evergreen(out: dict[str, Any]) -> dict[str, Any]:
    if not out.get("ran") or not evergreen_short(str(out.get("evergreen") or "")):
        return out
    result = out.get("result") if isinstance(out.get("result"), dict) else {}
    result["list_word"] = result.get("list_word") or out.get("word")
    result["reason"] = CLAIM_EVERGREEN
    result["evergreen"] = out.get("evergreen")
    out["result"] = result
    out["word"] = "HALT"
    return out


def public_box(
    q: str = "",
    confirmer: str = "",
    channel: str = "",
    evergreen: str = "",
) -> dict[str, Any]:
    """HTML mouth: paste a Schedule F / LOC bank. No login. Not a score."""
    q = (q or "").strip()
    confirmer = (confirmer or "").strip()
    channel = (channel or "").strip().lower()
    evergreen = (evergreen or "").strip().lower()
    out: dict[str, Any] = {
        "spec": SPEC,
        "q": q,
        "confirmer_q": confirmer,
        "channel": channel,
        "evergreen": evergreen,
        "ran": bool(q),
        "word": None,
        "result": None,
        "scope": SCOPE,
        "grandfather": GRANDFATHER,
        "name_rule": NAME_RESOLVE,
        "blank_confirmer": BLANK_CONFIRMER,
        "current_as_of": CURRENT_AS_OF,
        "prior_as_of": PRIOR_AS_OF,
        "their_production": False,
    }
    if not q:
        return out
    ident, issuer_resolved = _field_to_aba(q)
    conf_ident, confirmer_resolved = _field_to_aba(confirmer) if confirmer else ("", None)
    if confirmer and not conf_ident:
        out["word"] = "HALT"
        out["result"] = {
            "error": (confirmer_resolved or {}).get("match") or "unmatched",
            "reason": CLAIM_NAME,
            "name_resolve": confirmer_resolved,
            "not_a_score": True,
        }
        return _apply_evergreen(_apply_html_channel(out))
    if not ident:
        out["word"] = "HALT"
        out["result"] = {
            "error": (issuer_resolved or {}).get("match") or "unmatched",
            "reason": (issuer_resolved or {}).get("reason") or CLAIM_NAME,
            "name_resolve": issuer_resolved,
            "not_a_score": True,
        }
        return _apply_evergreen(_apply_html_channel(out))
    found = lookup(ident, confirmer=conf_ident or None)
    if issuer_resolved:
        found["name_resolve"] = issuer_resolved
    if confirmer_resolved:
        found["confirmer_name_resolve"] = confirmer_resolved
    out["result"] = found
    via = found.get("qualified_via")
    if via == "issuer":
        out["word"] = "ON LIST"
    elif via == "confirmer":
        out["word"] = "ON LIST"
    elif found.get("claim"):
        out["word"] = "OFF LIST"
    else:
        out["word"] = "HALT"
    return _apply_evergreen(_apply_html_channel(out))


def lookup(ident: str, confirmer: str | None = None, name: str | None = None) -> dict[str, Any]:
    resolved = resolve_name(name) if name else None
    aba = (ident or "").strip()
    if not aba and resolved and resolved.get("match") == "unique":
        aba = str(resolved["id"])
    if not aba:
        err = {
            "spec": SPEC,
            "error": "missing_id" if not name else (resolved or {}).get("match") or "unmatched",
            "hint": "GET /v1/qusfi?aba=26014685 or GET /v1/qusfi?name=China%20Construction%20Bank",
            "scope": SCOPE,
            "not_a_score": True,
        }
        if resolved:
            err["name_resolve"] = resolved
            err["reason"] = resolved.get("reason") or CLAIM_NAME
        return err
    current = _membership(CURRENT_AS_OF, aba)
    prior = _membership(PRIOR_AS_OF, aba)
    conf = confirmer_exhibit(confirmer)
    via = surplus_via(bool(current["on_list"]), conf)
    listed = (current.get("institution") or prior.get("institution") or {}).get("id")
    body: dict[str, Any] = {
        "spec": SPEC,
        "id": listed or aba,
        "current": current,
        "prior": prior,
        "confirmer": conf,
        "qualified_via": via,
        "scope": SCOPE,
        "grandfather": GRANDFATHER,
        "their_production": False,
    }
    succ = successor_exhibit(aba)
    if succ:
        body["successor"] = succ
    if resolved:
        body["name_resolve"] = resolved
    if via is None and not current["on_list"]:
        body["claim"] = CLAIM_NEITHER if conf.get("named") else CLAIM_OFF_LIST
        body["not_a_claim"] = NOT_A_CLAIM
    return body


def _halt(reason: str, extra: dict[str, Any]) -> dict[str, Any]:
    out = {
        "spec": SPEC,
        "word": "HALT",
        "halt": True,
        "reason": reason,
        "scope": SCOPE,
        "their_production": False,
    }
    out.update(extra)
    return _apply_y5410(out)


def _apply_y5410(out: dict[str, Any]) -> dict[str, Any]:
    """Empty/overdue six-month confirm HALTs FAL treatment. Does not override an earlier HALT reason."""
    y = out.get("lloyds_y5410") or {}
    if y.get("applied") and y.get("ok") is False and not out.get("halt"):
        out["word"] = "HALT"
        out["halt"] = True
        out["reason"] = CLAIM_Y5410
        out["not_a_claim_y5410"] = NOT_A_CLAIM_Y5410
    return out


def check(body: dict[str, Any]) -> dict[str, Any]:
    ident, issuer_resolved = _ident_from_body(body)
    channel = str(body.get("confirmation_channel") or "").strip().lower()
    event = str(body.get("event") or "").strip().lower()
    confirmer_raw, confirmer_resolved = _confirmer_from_body(body)
    found = lookup(ident, confirmer=confirmer_raw) if ident else lookup("")
    confirmer = found.get("confirmer") if ident else confirmer_exhibit(confirmer_raw)
    via = found.get("qualified_via") if ident else None
    extra = {
        "id": ident or None,
        "confirmation_channel": channel or None,
        "event": event or None,
        "current": found.get("current"),
        "prior": found.get("prior"),
        "confirmer": confirmer,
        "qualified_via": via,
        "name_resolve": issuer_resolved,
        "confirmer_name_resolve": confirmer_resolved,
        "grandfather": GRANDFATHER,
        "sources": {
            "artemis_corinthian_voice_email": ARTEMIS_CORINTHIAN,
            "airroc_spoofed_phone": AIRROC_VESTTOO,
        },
        "call_to_confirm_path": False,
        "clocks": clocks(),
        "lloyds_y5410": lloyds_confirm(body),
        "successor": found.get("successor"),
    }
    if issuer_resolved and issuer_resolved.get("checksum") is False:
        claim = issuer_resolved.get("reason") or CLAIM_ABA_CHECKSUM
        extra["claim"] = claim
        extra["not_a_score"] = True
        return _halt(claim, extra)
    if confirmer_resolved and confirmer_resolved.get("checksum") is False:
        claim = confirmer_resolved.get("reason") or CLAIM_ABA_CHECKSUM
        extra["not_a_score"] = True
        extra["claim"] = claim
        return _halt(claim, extra)
    if issuer_resolved and (
        issuer_resolved.get("conflict")
        or issuer_resolved.get("match") in {"ambiguous", "unmatched"}
    ):
        extra["claim"] = CLAIM_NAME
        extra["not_a_score"] = True
        return _halt(CLAIM_NAME, extra)
    if confirmer_resolved and (
        confirmer_resolved.get("conflict")
        or confirmer_resolved.get("match") in {"ambiguous", "unmatched"}
    ):
        extra["claim"] = CLAIM_NAME
        extra["not_a_score"] = True
        return _halt(CLAIM_NAME, extra)
    if not ident:
        return _halt("Name the issuer ABA/LEI. Empty is not qualified.", extra)
    if not channel or channel in DEAD_CHANNELS or channel not in OWN_BANK_CHANNELS:
        return _halt(
            "Phone, voice, or email-on-the-instrument confirmation is HALT. "
            "Corinthian voice- and email-confirmed CCB letters; AIRROC describes a "
            "fictitious employee and a spoofed bank phone. Only an MT760 advised "
            "through the beneficiary's own bank is an allowed channel — and that "
            "still does not make an off-list issuer qualified for the next renewal.",
            extra,
        )
    if evergreen_short(str(body.get("evergreen") or body.get("evergreen_notice") or "")):
        extra["evergreen"] = body.get("evergreen") or body.get("evergreen_notice")
        extra["claim"] = CLAIM_EVERGREEN
        return _halt(CLAIM_EVERGREEN, extra)
    if via is None and (not event or event in RENEWAL_EVENTS):
        claim = CLAIM_NEITHER if confirmer.get("named") else CLAIM_OFF_LIST
        extra["claim"] = claim
        extra["not_a_claim"] = NOT_A_CLAIM
        return _halt(claim, extra)
    if via is None and event in {"existing", "grandfathered"}:
        extra["claim"] = CLAIM_NEITHER if confirmer.get("named") else CLAIM_OFF_LIST
        extra["not_a_claim"] = NOT_A_CLAIM
        extra["word"] = "HOLD"
        extra["halt"] = False
        extra["reason"] = (
            "Issuer is off the current list. Model 786 §11A(3) may still cover this "
            "letter until expiry, extension, renewal, modification, or amendment. "
            "The next evergreen/renewal cannot support surplus credit."
        )
        extra["spec"] = SPEC
        extra["scope"] = SCOPE
        extra["their_production"] = False
        return _apply_y5410(extra)
    extra["word"] = "CLEAR"
    extra["halt"] = False
    if via == "confirmer":
        extra["reason"] = (
            "Confirmer is on the current QUSFI list. Model 786 §13 treats a letter "
            "confirmed by a qualified USFI as acceptable even when the issuer is not. "
            "Confirmation is advised MT760 via the beneficiary's own bank. This is not "
            "a production weld and is not a bank-quality score."
        )
    else:
        extra["reason"] = (
            "Issuer is on the current QUSFI list and confirmation is advised MT760 via "
            "the beneficiary's own bank. This is not a production weld and is not a "
            "bank-quality score."
        )
    extra["spec"] = SPEC
    extra["scope"] = SCOPE
    extra["their_production"] = False
    return _apply_y5410(extra)


def parse_part4_rows(raw: str) -> list[dict[str, Any]]:
    """Schedule F Part 4 paste. ABA / name / amount. Not a PDF. Cap PART4_CAP."""
    rows: list[dict[str, Any]] = []
    for line_no, line in enumerate((raw or "").splitlines(), 1):
        text = line.strip()
        if not text:
            continue
        low = text.lower()
        if low.startswith("aba") or low.startswith("issuing") or "routing number" in low:
            continue
        parts = [p.strip().strip('"') for p in re.split(r"[\t,;|]+", text) if p.strip()]
        aba = ""
        name = ""
        amount = ""
        code = ""
        if len(parts) >= 5 and parts[2].replace("-", "").replace(" ", "").isdigit():
            code, aba, name, amount = parts[1], parts[2], parts[3], parts[4]
        elif len(parts) >= 3 and parts[0].replace("-", "").replace(" ", "").isdigit():
            aba, name, amount = parts[0], parts[1], parts[2]
        elif len(parts) == 2:
            aba, name = parts[0], parts[1]
        else:
            aba = parts[0] if parts else text
        rows.append(
            {
                "line": line_no,
                "aba": aba,
                "name": name,
                "amount": amount,
                "loc_code": code,
            }
        )
        if len(rows) >= PART4_CAP:
            break
    return rows


def part4_book(raw: str, *, channel: str = "", evergreen: str = "") -> dict[str, Any]:
    """Row HALTs on a Part 4 extract. One book word. No letter file."""
    parsed = parse_part4_rows(raw)
    rows_out: list[dict[str, Any]] = []
    halt_n = 0
    for row in parsed:
        q = row["aba"] or row["name"]
        box = public_box(q, "", channel, evergreen)
        word = box.get("word") or "HALT"
        result = box.get("result") if isinstance(box.get("result"), dict) else {}
        reason = None
        if isinstance(result, dict):
            reason = result.get("reason") or result.get("claim")
        if word in {"HALT", "OFF LIST"}:
            halt_n += 1
            word = "HALT"
        rows_out.append(
            {
                "line": row["line"],
                "q": q,
                "id": result.get("id") if isinstance(result, dict) else None,
                "word": word,
                "reason": reason,
                "amount": row.get("amount") or None,
                "successor": result.get("successor") if isinstance(result, dict) else None,
            }
        )
    word = "HALT" if halt_n else ("ON LIST" if rows_out else None)
    return {
        "spec": PART4_SPEC,
        "q": "",
        "confirmer_q": "",
        "part4": raw,
        "ran": bool(rows_out),
        "word": word,
        "halt": word == "HALT",
        "row_count": len(rows_out),
        "halt_count": halt_n,
        "capped_at": PART4_CAP,
        "rows": rows_out,
        "channel": channel or None,
        "evergreen": evergreen or None,
        "not_a_pdf": True,
        "current_as_of": CURRENT_AS_OF,
        "prior_as_of": PRIOR_AS_OF,
        "result": {
            "reason": (
                f"{halt_n} HALT of {len(rows_out)} Part 4 rows. "
                "Off the current list cannot support surplus credit on the next renewal. "
                "This is a paste, not a PDF."
            )
            if halt_n
            else None,
            "claim": None,
        },
        "scope": SCOPE,
        "grandfather": GRANDFATHER,
        "name_rule": NAME_RESOLVE,
        "blank_confirmer": BLANK_CONFIRMER,
        "their_production": False,
    }


def stamp_receipt(body: dict[str, Any], *, public_url: str) -> dict[str, Any]:
    """Signed HALT/ON LIST/CLEAR on the click. No letter upload. ABA is the public book id."""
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
        fuse_id="fuse_qusfi",
        decision=str(word),
        job_id=str(body.get("id") or (body.get("result") or {}).get("id") or "qusfi"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word == "HALT" or bool(body.get("halt")),
            "verdict": word,
            "list_as_of": CURRENT_AS_OF,
            "channel": body.get("channel") or body.get("confirmation_channel"),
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
