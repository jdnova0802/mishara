"""FAR 9.405 ownership-tie check — finding, not GAO same-UEI, not Medicaid.

Hashed join: DLA-excluded Aero Technical LLC (UEI WADZBN1EZ4S6, 26 Oct 2026)
shares Quest Workspaces suite 200, 1200 N Federal Hwy, Boca Raton FL 33432 with
Medical Records Corp. of Maryland (UEI CNZYHF5Y3M53), which received NIH contract
75N98027C00002 for $3,167,132.39 starting 1 Nov 2026. Officers do not match.
That is HALT (virtual office), not UNPAID. GAO-26-107466 already did exact-UEI.
Medicaid stays frozen. Not a fraud finding. Not a credit score.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
import uuid
from typing import Any

SPEC = "gate-far405-v1"
CLAIM_HALT_AERO = (
    "This paste uniquely matches Aero Technical LLC, UEI WADZBN1EZ4S6. DLA listed "
    "it Ineligible (Proceedings Pending) on 26 October 2026 at 1200 N. Federal Hwy., "
    "Ste. 200, Boca Raton, FL 33432, with aka Demak Savunma Makina Yedek Parca "
    "Ticaret Limited Sirketi, and the SAM comment says the DLA SDO proposed "
    "debarment for this entity and all affiliated parties. Medical Records Corp. of "
    "Maryland, UEI CNZYHF5Y3M53, prints the same suite on USAspending and received "
    "NIH contract 75N98027C00002 for $3,167,132.39 starting 1 November 2026. That "
    "suite is Quest Workspaces / Boca Office Center, a virtual office. Florida "
    "Sunbiz names Erdem Serif and Tugana T. Boynuince on Aero Technical and Randolph "
    "Conklin on MRC. Address overlap at a mail-drop is HALT, not an ownership-tie "
    "UNPAID. Not a fraud finding. Not a credit score. GAO-26-107466 already published "
    "the same-UEI match; this desk does not reprint that as the product."
)
CLAIM_HALT_MRC = (
    "This paste uniquely matches Medical Records Corp. of Maryland, UEI CNZYHF5Y3M53. "
    "NIH contract 75N98027C00002 obligated $3,167,132.39 starting 1 November 2026. "
    "The USAspending recipient address is 1200 N Federal Hwy Ste 200, Boca Raton, FL "
    "33432-2813. Aero Technical LLC, UEI WADZBN1EZ4S6, is on SAM Exclusions at that "
    "same suite as of 26 October 2026. The suite is a published virtual office. MRC "
    "is not itself on SAM Exclusions. Officers do not match. HALT for treating the "
    "shared suite as a principal-affiliate receipt. Not UNPAID. Not a fraud finding. "
    "Not a credit score."
)
CLAIM_HALT_SERIF = (
    "This paste uniquely matches Erdem Serif, a DLA individual exclusion dated "
    "26 October 2026, same day as Aero Technical LLC. Florida Sunbiz lists him as "
    "manager of that excluded firm. He is not the Sunbiz officer of Medical Records "
    "Corp. of Maryland. HALT, not a named-principal tie to the NIH award. Not UNPAID. "
    "Not a fraud finding."
)
CLAIM_OFF = (
    "This paste is not uniquely on this FAR 9.405 ownership-tie join, so the SAM "
    "exclusion and the USAspending award cannot be compared here. That is NOT ON BOOK, "
    "not a pass. Same-UEI awards are GAO-26-107466, not this finding. Not a fraud "
    "finding. Not a credit score."
)
CLAIM_NAME = (
    "The paste did not uniquely match one party on this join. That is HALT, not a pick-list."
)
SCOPE = (
    "Finding, not a list: whether an excluded SAM party is tied by a unique public "
    "identifier to a different still-paid UEI with a new federal contract of at least "
    "$1,000,000 after the exclusion date. FAR 9.404/9.405 and 2 CFR 180.405/180.625 "
    "(principal and named affiliate). 2 CFR 180.615 is notice, not the duty. FAPIIS "
    "immediate owner/predecessor (FAR 9.104-6) is FOUO and is not in this public "
    "extract. GAO-26-107466 already matched 2,074 FY2023-24 awards on exact UEI and "
    "said most exclusion records lack a UEI. This desk is the ownership-tie layer "
    "that method could not do. Unique virtual-office collision is HALT. Unique "
    "named-principal plus $1M new contract on another UEI would be UNPAID. Off this "
    "join is NOT ON BOOK. Medicaid is not in scope. Not a catalog. Not a fraud finding. "
    "Not a credit score."
)
NAME_RESOLVE = (
    "A name, UEI, or award ID has to uniquely match one party on this join. "
    "Boca Raton, 1200 N Federal, or suite 200 alone is HALT, not a pick-list."
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data", "far405_lists.json")
_CACHE: dict[str, Any] | None = None

SAM_EXCL = (
    "https://sam.gov/api/prod/sgs/v1/search/?index=ex&size=1&page=0&q=WADZBN1EZ4S6"
)
USA_AWARD = "https://www.usaspending.gov/award/CONT_AWD_75N98027C00002_7529_-NONE-_-NONE-"
USA_RECIP = "https://www.usaspending.gov/recipient/73dbb684-094c-e085-9f52-6b72ffecf245-C/latest"
VIRTUAL = "https://www.davincivirtual.com/loc/us/florida/boca-raton-virtual-offices/facility-422"
GAO = "https://www.gao.gov/products/gao-26-107466"
FAR405 = "https://www.acquisition.gov/far/9.405"
CFR405 = "https://www.ecfr.gov/current/title-2/subtitle-A/chapter-I/part-180/subpart-D/section-180.405"
CFR625 = "https://www.ecfr.gov/current/title-2/subtitle-A/chapter-I/part-180/subpart-F/section-180.625"
SUNBIZ_MRC = (
    "https://search.sunbiz.org/Inquiry/CorporationSearch/SearchResultDetail"
    "?aggregateId=forp-f99000001633-a3ddc77b-b545-45dd-9e4a-8443da77af46"
    "&directionType=Initial&inquirytype=EntityName"
    "&searchNameOrder=MEDICALRECORDSMARYLAND+F990000016330"
    "&searchTerm=Medical+Records"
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
            for a in ([node.get("id"), node.get("label"), node.get("uei")] + list(node.get("aliases") or []))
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
    src = (load().get("sources") or {})
    return {
        "headline": (
            "Shared virtual-office suite, not a named-principal UNPAID. "
            "NIH $3,167,132.39 on a different UEI after a DLA exclusion at the same mail-drop."
        ),
        "gao": {
            "id": "GAO-26-107466",
            "url": src.get("gao") or GAO,
            "pdf": src.get("gao_pdf"),
            "same_uei_awards": 2074,
            "exclusions_without_uei": 128818,
            "obligations": "$626.2 million",
            "window": "FY2023-24 transactions, obligations as of February 2025",
            "limit": (
                "GAO matched only records that already had a UEI and said those matches "
                "do not by themselves prove improper awards."
            ),
        },
        "excluded_firm": {
            "name": "Aero Technical LLC",
            "uei": "WADZBN1EZ4S6",
            "aka": "Demak Savunma Makina Yedek Parca Ticaret Limited Sirketi",
            "type": "Ineligible (Proceedings Pending)",
            "agency": "DEFENSE LOGISTICS AGENCY",
            "activation": "2026-10-26",
            "address": "1200 N. Federal Hwy., Ste. 200, Boca Raton, FL 33432",
            "sam_id": "f5b3e01b-9925-41db-a30c-e2f3dc91e684",
            "sdo_comment": (
                "DLA SDO HAS PROPOSED DEBARMENT FOR THIS ENTITY AND ALL AFFILIATED PARTIES."
            ),
            "sunbiz_managers": "Erdem Serif (Ankara); Tugana T. Boynuince (Miami)",
            "sunbiz_status": "Inactive / administrative dissolution 22 September 2023",
            "sam_url": SAM_EXCL,
        },
        "excluded_person": {
            "name": "Erdem Serif",
            "agency": "DEFENSE LOGISTICS AGENCY",
            "type": "Ineligible (Proceedings Pending)",
            "activation": "2026-10-26",
            "city": "Mahallesi, Ankara, TUR",
        },
        "paid_entity": {
            "name": "MEDICAL RECORDS CORP. OF MARYLAND",
            "uei": "CNZYHF5Y3M53",
            "duns": "783954613",
            "on_sam_exclusions": False,
            "address": "1200 N FEDERAL HWY STE 200, BOCA RATON, FL 33432-2813",
            "award_id": "75N98027C00002",
            "generated_id": "CONT_AWD_75N98027C00002_7529_-NONE-_-NONE-",
            "amount": 3167132.39,
            "amount_display": "$3,167,132.39",
            "start": "2026-11-01",
            "end": "2031-10-31",
            "agency": "Department of Health and Human Services / National Institutes of Health",
            "award_url": src.get("usaspending_award") or USA_AWARD,
            "recipient_url": src.get("usaspending_recipient") or USA_RECIP,
            "sunbiz_officers": "Randolph Conklin, President/CEO/Treasurer; Shelley Conklin, VP; Jillann Gonzalez, Secretary",
            "sunbiz_url": SUNBIZ_MRC,
        },
        "virtual_office": {
            "url": src.get("virtual_office") or VIRTUAL,
            "label": "Quest Workspaces (Boca Office Suites) / Davinci Virtual, Suite 200",
        },
        "duty": {
            "far_9404": src.get("far_9404"),
            "far_9405": src.get("far_9405") or FAR405,
            "far_91046": src.get("far_91046"),
            "cfr_180405": src.get("cfr_180405") or CFR405,
            "cfr_180625": src.get("cfr_180625") or CFR625,
            "note_180615": "2 CFR 180.615 is notice to the excluded person, not the awarding-agency check.",
        },
        "buyer": {
            "agency_sdo": "Defense Logistics Agency Suspension and Debarment Official",
            "agency_spe": "DoD / DLA Senior Procurement Executive and contracting officers on the DLA action",
            "awarding_co": "NIH contracting officer on 75N98027C00002",
            "awarding_ap": "NIH accounts payable / OFM disbursements on that PIID",
            "reporting": "Agency OIG (DLA OIG; HHS OIG) and GAO (continuous version of GAO-26-107466)",
            "contractor": (
                "MRC compliance / SAM representations; DLA excluded-party affiliates named by the SDO comment"
            ),
            "decision": (
                "Whether the shared virtual-office suite plus the SDO 'affiliated parties' sentence "
                "is enough to treat MRC as in the DLA proceeding, or whether NIH leaves 75N98027C00002 in place."
            ),
        },
        "pricing_shape": (
            "Monthly monitoring floor plus basis points on flagged or checked award volume. "
            "Not a flat license. Not a relator bounty. Below Medicare RAC 9-12.5% recovery "
            "contingency because this desk flags, it does not execute recovery. No public number yet."
        ),
        "limits": [
            "Not a fraud finding and not a False Claims Act count.",
            "Same-UEI post-exclusion awards are GAO-26-107466, not this product.",
            "FAPIIS immediate owner, predecessor, and subsidiary (FAR 9.104-6 / FAR 52.204-17) are FOUO; this extract does not use them.",
            "Phone numbers on SAM entity records are FOUO.",
            "Medicaid ownership-tie is frozen and is not on this desk.",
            "No UNPAID row yet: no unique named principal on a different UEI with a new ≥$1,000,000 contract.",
            "OPEN on a later join would mean no ownership-tie receipt, not that an excluded party may be awarded.",
        ],
    }


_CLAIMS = {"aero": CLAIM_HALT_AERO, "mrc": CLAIM_HALT_MRC, "serif": CLAIM_HALT_SERIF}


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
        "gao_same_uei_is_not_this_product": True,
        "medicaid_frozen": True,
    }
    if found.get("match") == "unique":
        inst = found["institution"]
        nid = str(inst.get("id"))
        body["id"] = nid
        body["word"] = inst.get("word") or "HALT"
        body["halt"] = body["word"] == "HALT"
        body["claim"] = _CLAIMS.get(nid) or CLAIM_NAME
        body["reason"] = body["claim"]
        body["institution"] = {
            "id": nid,
            "label": inst.get("label"),
            "uei": inst.get("uei"),
        }
        body["receipt"] = receipt()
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
    rec = receipt()
    out: dict[str, Any] = {
        "spec": SPEC,
        "q": text,
        "ran": bool(text),
        "word": None,
        "current_as_of": load().get("as_of"),
        "name_rule": NAME_RESOLVE,
        "scope": SCOPE,
        "receipt": rec,
        "result": {},
        "claim": rec["headline"],
    }
    if not text:
        return out
    found = lookup(text)
    out["result"] = found
    out["word"] = found.get("word")
    out["halt"] = found.get("word") == "HALT"
    out["claim"] = found.get("claim")
    return out


def head(public_url: str = "") -> dict[str, Any]:
    data = load()
    base = (public_url or "").rstrip("/")
    names = []
    for node in data.get("nodes") or []:
        names.extend([node.get("id") or "", node.get("label") or "", node.get("uei") or ""])
        names.extend(node.get("aliases") or [])
    names.extend(data.get("shared_halt_aliases") or [])
    blob = "\n".join(_fold(n) for n in names if n).encode()
    import hashlib

    return {
        "spec": SPEC,
        "scope": SCOPE,
        "purpose": (
            "Whether an excluded SAM party is tied to a different still-paid UEI by a "
            "unique public identifier. Virtual-office overlap is HALT. Same-UEI is GAO. "
            "Not a credit score."
        ),
        "as_of": data.get("as_of"),
        "count": len(data.get("nodes") or []),
        "sources": {
            **(data.get("sources") or {}),
            "names_sha256": hashlib.sha256(blob).hexdigest(),
        },
        "urls": {
            "head": f"{base}/.well-known/far405.json" if base else "/.well-known/far405.json",
            "lookup": f"{base}/v1/far405" if base else "/v1/far405",
            "page": f"{base}/far405" if base else "/far405",
        },
        "their_production": False,
        "gao_same_uei_is_not_this_product": True,
        "medicaid_frozen": True,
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
        fuse_id="fuse_far405",
        decision=str(word),
        job_id=str(body.get("id") or inst.get("id") or "far405"),
        acted=False,
        event_id=event_id,
        verify_url=verify,
        hop={
            "state": str(word),
            "halt": word == "HALT" or bool(body.get("halt")),
            "verdict": word,
            "list_as_of": str(load().get("as_of") or ""),
            "uei": inst.get("uei"),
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
