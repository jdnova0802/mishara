"""Live SAM SGS + USAspending join for FAR 9.405 ownership-tie.

Same-UEI matches are the GAO-26-107466 method and are not a finding on this
desk. Virtual-office / mail-drop address overlap is HALT. A unique street plus
a named principal on a different UEI with a new contract of at least $1,000,000
would be UNPAID. 2 CFR 180.405/180.625 is the principal-affiliate duty;
180.615 is notice only. Entity Management / FAPIIS immediate-owner fields are
FOUO and need SAM_API_KEY; this module does not pretend they are public.
"""
from __future__ import annotations

import json
import os
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

SAM_SGS = "https://sam.gov/api/prod/sgs/v1/search/?index=ex"
USA_AWARD = "https://api.usaspending.gov/api/v2/search/spending_by_award/"
USA_CHILDREN = "https://api.usaspending.gov/api/v2/recipient/children/{uei}/"
USA_RECIP = "https://api.usaspending.gov/api/v2/recipient/{rid}/"
ENTITY_API = "https://api.sam.gov/entity-information/v4/entities"
UA = "Mozilla/5.0 GateFar405/1.0"
CTX = ssl.create_default_context()

VIRTUAL_OFFICES = (
    {
        "street": "1200 N FEDERAL HWY",
        "suite": "200",
        "zip": "33432",
        "label": "Quest Workspaces / Boca Office Center virtual office",
        "url": "https://www.davincivirtual.com/loc/us/florida/boca-raton-virtual-offices/facility-422",
    },
    {
        "street": "1309 COFFEEN",
        "suite": None,
        "zip": "82801",
        "label": "Wyoming registered-agent mill (Coffeen Ave)",
        "url": None,
    },
)

REPL = {
    "STREET": "ST",
    "AVENUE": "AVE",
    "ROAD": "RD",
    "DRIVE": "DR",
    "BOULEVARD": "BLVD",
    "HIGHWAY": "HWY",
    "NORTH": "N",
    "SOUTH": "S",
    "EAST": "E",
    "WEST": "W",
    "SUITE": "STE",
    "FLOOR": "FL",
}


def norm_street(raw: str) -> str:
    s = re.sub(r"[^A-Z0-9 ]+", " ", (raw or "").upper())
    toks = [REPL.get(t, t) for t in s.split() if t]
    return " ".join(toks)


def virtual_office(street: str, zip5: str, suite: str | None = None) -> dict[str, Any] | None:
    ns = norm_street(street)
    z = (zip5 or "")[:5]
    su = norm_street(suite or "")
    for row in VIRTUAL_OFFICES:
        if z != row["zip"]:
            continue
        if row["street"] not in ns and ns not in row["street"]:
            continue
        want = row.get("suite")
        if want and su and want not in su and su not in want:
            continue
        return row
    return None


def _get_json(url: str, headers: dict[str, str] | None = None) -> Any:
    h = {"User-Agent": UA, "Accept": "application/hal+json, application/json"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=60, context=CTX) as resp:
        return json.loads(resp.read().decode())


def _post_json(url: str, payload: dict[str, Any]) -> Any:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"User-Agent": UA, "Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90, context=CTX) as resp:
        return json.loads(resp.read().decode())


def sam_api_key() -> str:
    return (os.environ.get("SAM_API_KEY") or "").strip()


def fetch_exclusion(q: str) -> dict[str, Any]:
    params = urllib.parse.urlencode({"size": 15, "page": 0, "q": q})
    return _get_json(f"{SAM_SGS}&{params}")


def fetch_entity(uei: str) -> dict[str, Any]:
    """Public entity registration. Needs SAM_API_KEY. Hierarchy/FAPIIS owner is FOUO."""
    key = sam_api_key()
    if not key:
        return {"error": "SAM_API_KEY unset", "fouo": True}
    qs = urllib.parse.urlencode(
        {
            "api_key": key,
            "ueiSAM": uei,
            "includeSections": "entityRegistration,coreData,pointsOfContact",
            "sensitivity": "public",
        }
    )
    try:
        return _get_json(f"{ENTITY_API}?{qs}")
    except urllib.error.HTTPError as exc:
        return {"error": exc.code, "fouo": True}


def fetch_awards(uei: str, since: str) -> list[dict[str, Any]]:
    body = _post_json(
        USA_AWARD,
        {
            "filters": {
                "recipient_search_text": [uei],
                "time_period": [{"start_date": since, "end_date": "2026-12-26"}],
                "award_type_codes": ["A", "B", "C", "D"],
            },
            "fields": [
                "Award ID",
                "Recipient Name",
                "Recipient UEI",
                "Award Amount",
                "Start Date",
                "Awarding Agency",
                "generated_internal_id",
            ],
            "limit": 25,
            "page": 1,
            "sort": "Award Amount",
            "order": "desc",
        },
    )
    return list(body.get("results") or [])


def classify_tie(
    *,
    excluded_uei: str | None,
    excluded_street: str,
    excluded_zip: str,
    excluded_suite: str | None,
    other_uei: str | None,
    other_street: str,
    other_zip: str,
    other_suite: str | None,
    award_amount: float,
    award_start: str,
    exclusion_date: str,
    named_principal: bool,
) -> dict[str, Any]:
    if excluded_uei and other_uei and excluded_uei == other_uei:
        return {
            "word": "HALT",
            "kind": "same_uei",
            "claim": (
                "This is an exact UEI match. GAO-26-107466 already published that "
                "join (2,074 FY2023-24 awards). This desk does not treat same-UEI "
                "as the ownership-tie finding."
            ),
        }
    virt = virtual_office(excluded_street, excluded_zip, excluded_suite) or virtual_office(
        other_street, other_zip, other_suite
    )
    ns = norm_street(f"{excluded_street} {excluded_suite or ''}")
    no = norm_street(f"{other_street} {other_suite or ''}")
    same_place = (
        (excluded_zip or "")[:5] == (other_zip or "")[:5]
        and ns
        and no
        and (ns == no or ns in no or no in ns)
    )
    if same_place and virt:
        return {
            "word": "HALT",
            "kind": "virtual_office",
            "virtual": virt,
            "claim": (
                f"Both records print {virt['label']}. A mail-drop is not a named "
                "principal on the paid UEI. Human disambiguation required. Not UNPAID."
            ),
        }
    if (
        same_place
        and named_principal
        and other_uei
        and other_uei != excluded_uei
        and award_amount >= 1_000_000
        and award_start
        and exclusion_date
        and award_start >= exclusion_date
        and not virt
    ):
        return {
            "word": "UNPAID",
            "kind": "ownership_tie",
            "claim": (
                "Excluded party is tied by a unique public identifier to a different "
                "UEI that received a new contract of at least $1,000,000 after the "
                "exclusion date."
            ),
        }
    if same_place and not named_principal:
        return {
            "word": "HALT",
            "kind": "address_only",
            "claim": (
                "Address overlap without a named authorized official or owner on the "
                "paid UEI is HALT, not UNPAID."
            ),
        }
    return {
        "word": "OPEN",
        "kind": "no_tie",
        "claim": (
            "No ownership-tie receipt on this join. OPEN here is not a finding that "
            "an excluded party may receive awards. FAR 9.405 still bars the named party."
        ),
    }
