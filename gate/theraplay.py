"""Thera-Play Arkansas Medicaid payable check — disbursements, not a verdict.

Finding, not a catalog. Unique paid NPI 1851558738 is OPEN: the public file
shows dollars after the authorized official's LEIE date, and OMIG still
decides whether the clinic stays payable. Unique unpaid NPI 1104165307 is
UNPAID. Ambiguous is HALT. Off this join is NOT ON BOOK.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
import uuid
from typing import Any

SPEC = "gate-theraplay-v1"
SCORE = 8
CLAIM_OPEN = (
    "This paste uniquely matches THERA-PLAY PEDIATRICS, billing NPI 1851558738. "
    "HHS Medicaid Provider Spending shows $7,936,421.78 paid to that NPI from "
    "March 2019 through December 2024, after Erin Byrd Oliver's LEIE exclusion "
    "date of 20 February 2019. She is the NPPES authorized official (CFO) on "
    "that NPI. Those figures are disbursements in a public file, not a verdict "
    "that any claim was false. The next decision is whether the clinic stays "
    "payable. Score 8. Not a fraud finding. Not a credit score."
)
CLAIM_UNPAID = (
    "This paste uniquely matches THERA-PLAY PEDIATRIC SERVICES, NPI 1104165307. "
    "That registration has zero rows in the HHS spending file as billing NPI and "
    "as servicing NPI. It is a separate unpaid registration. The paid-entity "
    "count on this receipt stays at one: NPI 1851558738. Not a fraud finding."
)
CLAIM_OFF = (
    "This paste is not uniquely on this Thera-Play payable join, so the "
    "disbursement file and the LEIE row cannot be compared. That is NOT ON BOOK, "
    "not a pass. Not a fraud finding. Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match one registration on this join. That is HALT, "
    "not a pick-list."
)
SCOPE = (
    "Finding, not a list: one Arkansas Medicaid billing NPI, HHS paid dollars "
    "after an authorized official's LEIE exclusion date, and whether that NPI "
    "stays payable. 42 CFR 455.436 requires the state to check exclusion status "
    "of owners, agents, and managing employees and to check the LEIE at least "
    "monthly. Disbursements in the public file are not a verdict. Unique paid "
    "NPI is OPEN. Unique unpaid second NPI is UNPAID. Ambiguous is HALT. Off "
    "this join is NOT ON BOOK. Not a catalog. Not a fraud finding. Not a credit score."
)
NAME_RESOLVE = (
    "A name or NPI has to uniquely match one registration on this join. "
    "Thera-Play and Oliver alone are HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "theraplay_lists.json")
_CACHE: dict[str, Any] | None = None

NPPES_PAID = "https://npiregistry.cms.hhs.gov/provider-view/1851558738"
NPPES_EXCL = "https://npiregistry.cms.hhs.gov/provider-view/1821125196"
NPPES_LLC = "https://npiregistry.cms.hhs.gov/provider-view/1104165307"
LEIE_CSV = "https://oig.hhs.gov/exclusions/downloadables/UPDATED.csv"
AR_EXCL = "https://dhs.arkansas.gov/dhs/portal/exclusions/PublicSearch/Download"
PARQUET = (
    "https://stopendataprod.blob.core.windows.net/datasets/"
    "medicaid-provider-spending/2026-02-09/dataset/medicaid-provider-spending.parquet"
)
SOS_INC = "https://sos-corp-search.ark.org/corps/results?filing_number=800123516"
SOS_INC_DETAIL = "https://sos-corp-search.ark.org/corps/details?id=800123516"
SOS_LLC = "https://sos-corp-search.ark.org/corps/results?filing_number=811027629"
SOS_LLC_DETAIL = "https://sos-corp-search.ark.org/corps/details?id=811027629"
CLINIC = "https://thera-play.com/"
DIRECTORY = (
    "https://portal.mmis.arkansas.gov/armedicaid/provider/Resources/"
    "SearchProviders/tabid/220/Default.aspx"
)
CFR = "https://www.ecfr.gov/current/title-42/chapter-IV/subchapter-C/part-455/subpart-E/section-455.436"
OMIG_PDF = (
    "https://arkleg.state.ar.us/Home/FTPDocument?path=%2FAssembly%2FMeeting+Attachments"
    "%2F000%2F27977%2FExhibit+H.13+-+DIG+-+OMIG+Quarterly+Report+-+July+1%2C+2026.pdf"
)
OMIG_LISTING = (
    "https://www.arkleg.state.ar.us/Committees/MeetingsPast?code=000&ddBienniumSession=2025%2F2026F"
)
OLDER_PARQUET = (
    "https://huggingface.co/datasets/cfahlgren1/medicaid-provider-spending/"
    "resolve/main/medicaid-provider-spending.parquet"
)


def load() -> dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        with open(_DATA, encoding="utf-8") as fh:
            _CACHE = json.load(fh)
    return _CACHE


def _fold(raw: str) -> str:
    s = unicodedata.normalize("NFKD", raw or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).upper()
    s = s.replace("&", " AND ")
    s = s.replace(".", "")
    return re.sub(r"[^A-Z0-9]+", "", s)


def resolve(raw: str) -> dict[str, Any]:
    q = (raw or "").strip()
    out: dict[str, Any] = {"q": q, "match": "empty", "not_a_score": True}
    if not q:
        return out
    data = load()
    nq = _fold(q)
    if not nq:
        out["match"] = "unmatched"
        return out
    shared = {_fold(a) for a in (data.get("shared_halt_aliases") or []) if a}
    if nq in shared:
        out["match"] = "ambiguous"
        out["reason"] = CLAIM_NAME
        return out
    hits: list[dict[str, Any]] = []
    seen: set[str] = set()
    for node in data.get("nodes") or []:
        aliases = [
            _fold(a)
            for a in ([node.get("id"), node.get("label"), node.get("npi")] + list(node.get("aliases") or []))
            if a
        ]
        if nq in aliases:
            nid = str(node.get("id"))
            if nid not in seen:
                seen.add(nid)
                hits.append(node)
    if len(hits) == 1:
        row = hits[0]
        out["match"] = "unique"
        out["id"] = row.get("id")
        out["institution"] = row
        return out
    if not hits:
        out["match"] = "unmatched"
        return out
    out["match"] = "ambiguous"
    out["reason"] = CLAIM_NAME
    out["candidate_count"] = len(hits)
    return out


def receipt() -> dict[str, Any]:
    data = load()
    src = data.get("sources") or {}
    return {
        "score": SCORE,
        "headline_paid": "7936421.78",
        "headline_paid_display": "$7,936,421.78",
        "headline_lines": 104532,
        "window": "March 2019 through December 2024",
        "exclusion_date": "2019-02-20",
        "february_2019_paid": "114817.31",
        "before_march_2019_paid": "1480488.42",
        "full_file_paid": "9416910.20",
        "full_file_lines": 126171,
        "full_file_window": "January 2018 through December 2024",
        "older_extract_paid": "8059996.86",
        "older_extract_lines": 108421,
        "older_extract_post": "6833512.36",
        "older_extract_post_lines": 90500,
        "parquet_url": PARQUET,
        "parquet_sha256": src.get("parquet_sha256"),
        "parquet_rows": src.get("parquet_rows"),
        "older_parquet_url": OLDER_PARQUET,
        "query": (
            "SELECT ROUND(SUM(TOTAL_PAID), 2), SUM(TOTAL_CLAIM_LINES) "
            "FROM medicaid_provider_spending WHERE BILLING_PROVIDER_NPI_NUM = '1851558738' "
            "AND CLAIM_FROM_MONTH >= '2019-03'"
        ),
        "paid": {
            "name": "THERA-PLAY PEDIATRICS",
            "npi": "1851558738",
            "nppes": NPPES_PAID,
            "ao_name": "Erin B. Oliver",
            "ao_title": "CFO",
            "mailing": "4401 Summerfield Cir, Springdale, AR 72762",
            "fax": "479-927-1108",
            "last_updated": "2008-05-19",
            "status": "active",
            "sos_name": "THERA-PLAY PEDIATRICS, INC.",
            "sos_filing": "800123516",
            "sos_status": "Good Standing",
            "sos_filed": "2007-12-04",
            "sos_president": "Emily B. Roberts",
            "sos_agent": "Emily B. Roberts",
            "sos_tax": "Chandler Cox Tax Services",
            "sos_url": SOS_INC,
            "sos_detail": SOS_INC_DETAIL,
        },
        "excluded": {
            "name": "Erin Byrd Oliver",
            "npi": "1821125196",
            "nppes": NPPES_EXCL,
            "leie": LEIE_CSV,
            "excl_type": "1128a1",
            "excl_date": "20190220",
            "rein_date": "00000000",
            "leie_city": "Springdale, AR 72762",
            "leie_street": "774 Via Firenze Avenue",
            "mailing": "4401 Summerfield Cir, Springdale, AR 72762",
            "fax": "479-927-1108",
            "ar_excl": AR_EXCL,
            "ar_row": "Oliver, Erin Byrd, Springdale, AR 72762",
            "clinic_on_ar_list": False,
        },
        "unpaid": {
            "name": "THERA-PLAY PEDIATRIC SERVICES",
            "npi": "1104165307",
            "nppes": NPPES_LLC,
            "ao_name": "Erin Oliver",
            "ao_title": "Owner",
            "phone": "479-856-6400",
            "fax": "479-856-6623",
            "address": "3801 Main Dr Ste B, Fayetteville, AR 72704",
            "enumerated": "2013-02-07",
            "last_updated": "2013-02-07",
            "status": "active",
            "sos_name": "THERA-PLAY PEDIATRIC SERVICES, LLC",
            "sos_filing": "811027629",
            "sos_status": "Forfeited Charter",
            "sos_filed": "2013-01-22",
            "sos_agent": "Erin Oliver",
            "sos_incorporator": "Erin Oliver",
            "sos_manager": "Emily Roberts",
            "sos_principal": "3801 Main Drive Suite B, Fayetteville, AR 72704",
            "sos_url": SOS_LLC,
            "sos_detail": SOS_LLC_DETAIL,
            "spending_rows": 0,
        },
        "clinic": {
            "url": CLINIC,
            "springdale": "2112 W Huntsville Ave Suite C, Springdale, AR 72762",
            "phone": "479-856-6400",
            "fax": "479-856-6623",
            "fort_smith_phone": "479-434-2371",
        },
        "directory": {
            "url": DIRECTORY,
            "retrieved": "2026-12-26",
            "search": "city Springdale, state Arkansas, ZIP 72762, provider type THERAPY, organization name THERAPLAY",
            "search_thera_play": "THERA-PLAY returns no providers",
            "row": (
                "THERAPLAY PEDIATRICS, 2112 W Huntsville Ave Ste C, Springdale, "
                "Arkansas 72762-2600, phone 1-479-434-2371, fax 1-479-856-6623, "
                "specialty therapy occupational"
            ),
            "prints_npi": False,
        },
        "buyer": {
            "name": "Arkansas Office of the Medicaid Inspector General",
            "address": "900 West Capitol Avenue, Suite 310, Little Rock, AR 72201",
            "phone": "501-682-8349",
            "duty": "42 CFR 455.436",
            "duty_url": CFR,
            "decision": (
                "Whether THERAPLAY PEDIATRICS stays payable while Erin Byrd Oliver "
                "remains excluded."
            ),
            "quarterly": OMIG_PDF,
            "quarterly_listing": OMIG_LISTING,
            "quarterly_as_of": "2026-07-01",
            "audits_completed": 75,
            "investigations_opened": 29,
            "investigations_closed": 7,
            "fraud_referrals": 3,
            "identified": "580930.93",
            "names_theraplay": False,
        },
        "limits": [
            "The HHS spending file ends in December 2024. This page does not claim 2025 or 2026 payment dollars.",
            "The December 26, 2026 ARMedicaid directory row prints no NPI and no Medicaid ID. A GET of the search form does not print the row until the form is submitted.",
            "NPI 1851558738 was last updated May 19, 2008. NPI 1104165307 was last updated February 7, 2013.",
            "The Inc. SOS record lists Emily B. Roberts as president. Erin Oliver's SOS role is on the forfeited LLC.",
            "No current audit names Thera-Play. The July 1, 2026 OMIG quarterly report is proof the buyer still audits, not an audit of this clinic.",
            "LEIE street on the 1821125196 row is 774 Via Firenze Avenue. The mailing-address tie to the paid NPI is the NPPES records (4401 Summerfield Cir and fax 479-927-1108), not the LEIE street.",
            "$9,416,910.20 is the same current file for January 2018 through December 2024, not the headline. $8,059,996.86 is the older February 2026 extract.",
            "Score 8. A 9 needs a current audit naming this hole, an open solicitation for this ownership join, or a public statement that the current check missed this receipt. None of those three is in the record.",
        ],
        "not_a_fraud_finding": True,
        "disbursements_not_a_verdict": True,
    }


def lookup(ident: str) -> dict[str, Any]:
    q = (ident or "").strip()
    nr = resolve(q)
    data = load()
    rec = receipt()
    body: dict[str, Any] = {
        "spec": SPEC,
        "q": q,
        "as_of": str(data.get("as_of") or ""),
        "scope": SCOPE,
        "score": SCORE,
        "not_a_score": True,
        "not_a_fraud_finding": True,
        "their_production": False,
        "name_resolve": nr,
        "receipt": rec,
    }
    match = nr.get("match")
    if match == "ambiguous":
        body["error"] = "ambiguous"
        body["word"] = "HALT"
        body["halt"] = True
        body["claim"] = CLAIM_NAME
        body["reason"] = CLAIM_NAME
        return body
    if match != "unique":
        body["word"] = "NOT ON BOOK"
        body["halt"] = False
        body["claim"] = CLAIM_OFF
        body["reason"] = CLAIM_OFF
        return body
    node = nr.get("institution") or {}
    word = str(node.get("word") or "OPEN")
    body["id"] = node.get("id")
    body["word"] = word
    body["halt"] = False
    body["claim"] = CLAIM_OPEN if word == "OPEN" else CLAIM_UNPAID
    body["reason"] = body["claim"]
    body["institution"] = {
        "name": node.get("label"),
        "npi": node.get("npi"),
        "word": word,
    }
    return body


def public_box(q: str) -> dict[str, Any]:
    text = (q or "").strip()
    rec = receipt()
    out: dict[str, Any] = {
        "spec": SPEC,
        "q": text,
        "ran": True,
        "word": "OPEN" if not text else None,
        "current_as_of": load().get("as_of"),
        "name_rule": NAME_RESOLVE,
        "scope": SCOPE,
        "score": SCORE,
        "receipt": rec,
        "result": {},
        "claim": CLAIM_OPEN if not text else None,
    }
    if not text:
        out["result"] = {"word": "OPEN", "claim": CLAIM_OPEN, "institution": rec["paid"]}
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
            "Whether THERA-PLAY PEDIATRICS, NPI 1851558738, stays payable while "
            "authorized official Erin Byrd Oliver remains excluded. Disbursements "
            "are not a verdict. Not a fraud finding. Not a credit score."
        ),
        "as_of": data.get("as_of"),
        "score": SCORE,
        "count": 1,
        "paid_npi": "1851558738",
        "headline_paid": "7936421.78",
        "sources": data.get("sources") or {},
        "urls": {
            "head": f"{base}/.well-known/theraplay.json" if base else "/.well-known/theraplay.json",
            "lookup": f"{base}/v1/theraplay" if base else "/v1/theraplay",
            "page": f"{base}/theraplay" if base else "/theraplay",
        },
        "their_production": False,
        "not_a_fraud_finding": True,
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
    rec = body.get("receipt") or receipt()
    event_id = db_mod.record_bind_event(
        fuse_id="fuse_theraplay",
        decision=str(word),
        job_id=str(body.get("id") or inst.get("npi") or rec["paid"]["npi"]),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": bool(body.get("halt")),
            "verdict": word,
            "score": SCORE,
            "npi": rec["paid"]["npi"],
            "headline_paid": rec["headline_paid"],
            "list_as_of": str(body.get("as_of") or body.get("current_as_of") or ""),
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
