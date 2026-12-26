"""PECOS All Owners × LEIE sieve — PAC clustering, not same-person.

Reusable filter for CMS 855A named-owner files (SNF, HHA, hospice, hospital)
joined to OIG LEIE. It is allowed to say no. It is not allowed to say UNPAID.

A residue row is a last-mile candidate: unique last+first, keeper role,
owner/operator/exec LEIE class, middle initial agreement, Medicare ≥ $1M,
and one PAC ID on at most three CCNs. Same-person confirmation is manual and
needs a second public identifier. This module never emits UNPAID.

Not a search engine. No public lookup. Medicaid ownership-tie names on the
hold list are dropped before residue. Individual owner ZIP is org-only in
PECOS and is not used as a join key.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Iterable, Mapping, TextIO

SPEC = "gate-pecos-leie-v1"
WORD_RESIDUE = "RESIDUE"
WORD_DROP = "DROP"
MIN_PAY_DEFAULT = 1_000_000.0
PAC_CAP_DEFAULT = 3

# Legal hold: never residue, never last-mile. Do not research these people.
HOLD_LF: frozenset[tuple[str, str]] = frozenset(
    {("JORDAN", "DELORES"), ("OLIVER", "ERIN"), ("HILL", "TERRY")}
)

KEEPER_ROLES: frozenset[str] = frozenset(
    {
        "5% OR GREATER DIRECT OWNERSHIP INTEREST",
        "5% OR GREATER INDIRECT OWNERSHIP INTEREST",
        "5% OR GREATER MORTGAGE INTEREST",
        "5% OR GREATER SECURITY INTEREST",
        "CORPORATE OFFICER",
        "CORPORATE DIRECTOR",
        "DIRECTOR",
        "OFFICER/DIRECTOR",
        "PARTNER",
        "GENERAL PARTNER",
        "LIMITED PARTNER",
        "GENERAL PARTNERSHIP INTEREST",
    }
)

# Substrings of LEIE GENERAL/SPECIALTY. Do not add BOARD (hits BOARDING HOME).
OWNERCLASS_NEEDLES: tuple[str, ...] = ("OWNER", "OPERATOR", "BUS OWNER", "EXEC")

PAY_PRESETS: dict[str, tuple[str, str]] = {
    "snf": ("PRVDR_ID", "TOT_MDCR_PYMT_AMT"),
    "hha": ("PRVDR_ID", "TOT_MDCR_PYMT_AMT"),
    "hospice": ("PRVDR_ID", "TOT_MDCR_PYMT_AMT"),
    "hospital": ("Rndrng_Prvdr_CCN", "Tot_Mdcr_Pymt_Amt"),
}


def norm(s: str | None) -> str:
    return (s or "").strip().upper()


def is_ownerclass(general: str | None, specialty: str | None) -> bool:
    blob = f"{norm(general)} {norm(specialty)}"
    return any(n in blob for n in OWNERCLASS_NEEDLES)


def mid_ok(own_mid: str | None, leie_mid: str | None) -> bool:
    a = (own_mid or "").strip()
    b = (leie_mid or "").strip()
    if not a or not b:
        return True
    return a[0].upper() == b[0].upper()


def parse_excl_date(s: str | None):
    s = (s or "").strip()
    if not s:
        return None
    try:
        return datetime.strptime(s[:8], "%Y%m%d").date()
    except ValueError:
        return None


def parse_assoc_date(s: str | None):
    s = (s or "").strip()
    if not s:
        return None
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%Y%m%d"):
        try:
            return datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    return None


def ccn_key(raw: str | None) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    if s.isdigit():
        return s.zfill(6)
    return s.upper()


@dataclass
class Funnel:
    raw_names: int = 0
    unique_keeper: int = 0
    unique_keeper_1m: int = 0
    ownerclass: int = 0
    ownerclass_1m: int = 0
    residue: int = 0
    hold_dropped: int = 0
    with_zip: int = 0
    owner_ind_rows: int = 0
    chain_pac_dropped: int = 0


@dataclass
class FacilityRow:
    ccn: str
    state: str
    name: str
    role: str
    pct: str
    assoc: str
    pymt: float
    timing: str
    pac: str


@dataclass
class PersonHit:
    last: str
    first: str
    mid_own: str
    mid_leie: str
    pac: str
    n_ccn_name: int
    n_pac_name: int
    n_ccn_pac: int
    leie_city: str
    leie_state: str
    leie_zip: str
    leie_class: str
    excltype: str
    excldate: str
    npi: str
    dob: str
    word: str
    drop_reason: str
    facilities: list[FacilityRow] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d


@dataclass
class SieveResult:
    spec: str
    funnel: Funnel
    residue: list[PersonHit]
    chain: list[PersonHit]

    def as_dict(self) -> dict[str, Any]:
        return {
            "spec": self.spec,
            "word_never": "UNPAID",
            "same_person": False,
            "funnel": asdict(self.funnel),
            "residue": [p.as_dict() for p in self.residue],
            "chain": [p.as_dict() for p in self.chain],
        }


def _active_leie(rows: Iterable[Mapping[str, str]]) -> list[dict[str, Any]]:
    out = []
    for r in rows:
        last, first = norm(r.get("LASTNAME")), norm(r.get("FIRSTNAME"))
        if not last or not first:
            continue
        reind = (r.get("REINDATE") or "").strip().strip("0")
        if reind:
            continue
        gen, spec = r.get("GENERAL") or "", r.get("SPECIALTY") or ""
        out.append(
            {
                "last": last,
                "first": first,
                "mid": norm(r.get("MIDNAME")),
                "city": r.get("CITY") or "",
                "state": r.get("STATE") or "",
                "zip": (r.get("ZIP") or "")[:5],
                "npi": r.get("NPI") or "",
                "excltype": r.get("EXCLTYPE") or "",
                "excldate": parse_excl_date(r.get("EXCLDATE")),
                "dob": r.get("DOB") or "",
                "addr": r.get("ADDRESS") or "",
                "gen": gen,
                "spec": spec,
                "oc": is_ownerclass(gen, spec),
            }
        )
    return out


def _index_leie(people: list[dict[str, Any]]):
    by_lf: dict[tuple[str, str], list] = defaultdict(list)
    counts: dict[tuple[str, str], int] = defaultdict(int)
    for p in people:
        k = (p["last"], p["first"])
        by_lf[k].append(p)
        counts[k] += 1
    unique = {k for k, n in counts.items() if n == 1}
    return by_lf, unique


def _pay_map(rows: Iterable[Mapping[str, str]], ccn_col: str, amt_col: str) -> dict[str, float]:
    pay: dict[str, float] = {}
    for r in rows:
        ccn = ccn_key(r.get(ccn_col))
        if not ccn:
            continue
        try:
            amt = float(r.get(amt_col) or 0)
        except ValueError:
            amt = 0.0
        pay[ccn] = max(pay.get(ccn, 0.0), amt)
    return pay


def sieve(
    leie_rows: Iterable[Mapping[str, str]],
    owner_rows: Iterable[Mapping[str, str]],
    enroll_rows: Iterable[Mapping[str, str]],
    pay_rows: Iterable[Mapping[str, str]],
    *,
    pay_ccn_col: str,
    pay_amt_col: str,
    min_pay: float = MIN_PAY_DEFAULT,
    pac_cap: int = PAC_CAP_DEFAULT,
    require_unique: bool = True,
) -> SieveResult:
    leie = _active_leie(leie_rows)
    by_lf, unique_lf = _index_leie(leie)
    enroll = {r.get("ENROLLMENT ID") or "": r for r in enroll_rows}
    pay = _pay_map(pay_rows, pay_ccn_col, pay_amt_col)

    pac_ccns: dict[str, set[str]] = defaultdict(set)
    lf_pacs: dict[tuple[str, str], set[str]] = defaultdict(set)
    lf_ccns: dict[tuple[str, str], set[str]] = defaultdict(set)

    funnel = Funnel()
    keeper_hits: list[tuple] = []
    owners = list(owner_rows)
    for r in owners:
        if (r.get("TYPE - OWNER") or "").strip().upper() != "I":
            continue
        last = norm(r.get("LAST NAME - OWNER"))
        first = norm(r.get("FIRST NAME - OWNER"))
        if not last or not first:
            continue
        funnel.owner_ind_rows += 1
        if (r.get("ZIP CODE - OWNER") or "").strip():
            funnel.with_zip += 1
        role = (r.get("ROLE TEXT - OWNER") or "").strip().upper()
        pac = (r.get("ASSOCIATE ID - OWNER") or "").strip()
        eid = r.get("ENROLLMENT ID") or ""
        enr = enroll.get(eid, {})
        ccn = ccn_key(enr.get("CCN"))
        if pac and ccn:
            pac_ccns[pac].add(ccn)
        lf_pacs[(last, first)].add(pac)
        if ccn:
            lf_ccns[(last, first)].add(ccn)
        if role not in KEEPER_ROLES:
            continue
        if (last, first) not in by_lf:
            continue
        keeper_hits.append((r, enr, ccn, role, last, first, pac))

    funnel.raw_names = len({(h[4], h[5]) for h in keeper_hits})

    def collect(*, unique_only: bool, oc_only: bool, floor: float) -> dict[tuple[str, str], list]:
        people: dict[tuple[str, str], list] = defaultdict(list)
        for r, enr, ccn, role, last, first, pac in keeper_hits:
            if (last, first) in HOLD_LF:
                continue
            if unique_only and (last, first) not in unique_lf:
                continue
            leies = list(by_lf[(last, first)])
            if oc_only:
                leies = [x for x in leies if x["oc"]]
                if not leies:
                    continue
            own_mid = norm(r.get("MIDDLE NAME - OWNER"))
            leies = [x for x in leies if mid_ok(own_mid, x["mid"])]
            if not leies:
                continue
            amt = pay.get(ccn, 0.0)
            if amt < floor:
                continue
            people[(last, first)].append((r, enr, ccn, role, pac, amt, own_mid, leies))
        return people

    unique_keeper = collect(unique_only=True, oc_only=False, floor=0)
    unique_keeper_1m = collect(unique_only=True, oc_only=False, floor=min_pay)
    oc_people = collect(unique_only=require_unique, oc_only=True, floor=0)
    oc_1m = collect(unique_only=require_unique, oc_only=True, floor=min_pay)
    funnel.unique_keeper = len(unique_keeper)
    funnel.unique_keeper_1m = len(unique_keeper_1m)
    funnel.ownerclass = len(oc_people)
    funnel.ownerclass_1m = len(oc_1m)
    funnel.hold_dropped = len({(h[4], h[5]) for h in keeper_hits if (h[4], h[5]) in HOLD_LF})

    def n_ccn_pac(rows: list) -> int:
        pacs = {x[4] for x in rows if x[4]}
        ccns: set[str] = set()
        for p in pacs:
            ccns |= pac_ccns[p]
        return len(ccns) if ccns else len({x[2] for x in rows if x[2]})

    def to_hit(last: str, first: str, rows: list, word: str, drop_reason: str) -> PersonHit:
        own_mid = rows[0][6]
        pacs = sorted({x[4] for x in rows if x[4]})
        pac = pacs[0] if pacs else ""
        leie = rows[0][7][0]
        excl = leie["excldate"].isoformat() if leie["excldate"] else ""
        fac: list[FacilityRow] = []
        seen = set()
        for r, enr, ccn, role, pac_i, amt, _mid, _leies in rows:
            key = (ccn, role)
            if key in seen:
                continue
            seen.add(key)
            assoc = parse_assoc_date(r.get("ASSOCIATION DATE - OWNER"))
            timing = ""
            if assoc and leie["excldate"]:
                timing = "SINCE_BEFORE" if assoc < leie["excldate"] else "AFTER_EXCL"
            dba = enr.get("DOING BUSINESS AS NAME") or enr.get("ORGANIZATION NAME") or ""
            fac.append(
                FacilityRow(
                    ccn=ccn,
                    state=enr.get("STATE") or "",
                    name=dba,
                    role=role,
                    pct=str(r.get("PERCENTAGE OWNERSHIP") or ""),
                    assoc=assoc.isoformat() if assoc else "",
                    pymt=amt,
                    timing=timing,
                    pac=pac_i,
                )
            )
        return PersonHit(
            last=last,
            first=first,
            mid_own=own_mid,
            mid_leie=leie["mid"],
            pac=pac,
            n_ccn_name=len(lf_ccns[(last, first)]),
            n_pac_name=len({p for p in lf_pacs[(last, first)] if p}),
            n_ccn_pac=n_ccn_pac(rows),
            leie_city=leie["city"],
            leie_state=leie["state"],
            leie_zip=leie["zip"],
            leie_class=f"{leie['gen']}/{leie['spec']}",
            excltype=leie["excltype"],
            excldate=excl,
            npi=leie["npi"],
            dob=leie["dob"],
            word=word,
            drop_reason=drop_reason,
            facilities=fac,
        )

    residue: list[PersonHit] = []
    chain: list[PersonHit] = []
    for k, rows in oc_1m.items():
        n = n_ccn_pac(rows)
        if n <= pac_cap:
            residue.append(to_hit(k[0], k[1], rows, WORD_RESIDUE, ""))
        else:
            chain.append(to_hit(k[0], k[1], rows, WORD_DROP, "pac_ccn_cap"))
    funnel.residue = len(residue)
    funnel.chain_pac_dropped = len(chain)
    residue.sort(key=lambda p: (p.last, p.first))
    chain.sort(key=lambda p: -p.n_ccn_pac)
    return SieveResult(spec=SPEC, funnel=funnel, residue=residue, chain=chain)


def _open_csv(path: str) -> TextIO:
    return open(path, newline="", encoding="utf-8-sig")


def load_leie(path: str) -> list[dict[str, str]]:
    with open(path, newline="", encoding="latin-1") as fh:
        return list(csv.DictReader(fh))


def load_csv(path: str) -> list[dict[str, str]]:
    with _open_csv(path) as fh:
        return list(csv.DictReader(fh))


def format_report(result: SieveResult) -> str:
    f = result.funnel
    lines = [
        f"spec={result.spec} same_person=false never=UNPAID",
        f"owner_ind_rows={f.owner_ind_rows} with_zip={f.with_zip} hold_dropped={f.hold_dropped}",
        (
            f"FUNNEL raw_names={f.raw_names} unique+keeper={f.unique_keeper} "
            f"unique+keeper+$1M={f.unique_keeper_1m} ownerclass={f.ownerclass} "
            f"ownerclass+$1M={f.ownerclass_1m} residue_pac_cap={f.residue} "
            f"chain_pac_dropped={f.chain_pac_dropped}"
        ),
        "",
        f"=== residue n={len(result.residue)} (last-mile only, not UNPAID) ===",
    ]
    for p in result.residue:
        lines.append(_fmt_person(p))
    lines.append(f"=== chain PAC drops n={len(result.chain)} ===")
    for p in result.chain[:20]:
        lines.append(_fmt_person(p))
    return "\n".join(lines) + "\n"


def _fmt_person(p: PersonHit) -> str:
    head = (
        f"\n{p.last}, {p.first} mid_own={p.mid_own} mid_leie={p.mid_leie} pac={p.pac} "
        f"n_ccn_name={p.n_ccn_name} n_pac_name={p.n_pac_name} n_ccn_pac={p.n_ccn_pac} "
        f"word={p.word} {p.drop_reason}"
    )
    leie = (
        f"  LEIE {p.leie_city} {p.leie_state} {p.leie_zip} | {p.leie_class} | "
        f"{p.excltype} {p.excldate} npi={p.npi} dob={p.dob}"
    )
    facs = []
    for fac in p.facilities:
        facs.append(
            f"    CCN {fac.ccn} {fac.state} {fac.name} | {fac.role} pct={fac.pct} "
            f"assoc={fac.assoc} pymt={fac.pymt:.0f} {fac.timing}"
        )
    return "\n".join([head, leie, *facs])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="PECOS × LEIE sieve. Residue is last-mile, never UNPAID."
    )
    p.add_argument("--leie", required=True)
    p.add_argument("--owners", required=True)
    p.add_argument("--enroll", required=True)
    p.add_argument("--pay", required=True)
    p.add_argument("--program", choices=sorted(PAY_PRESETS), default="snf")
    p.add_argument("--pay-ccn")
    p.add_argument("--pay-amt")
    p.add_argument("--min-pay", type=float, default=MIN_PAY_DEFAULT)
    p.add_argument("--pac-cap", type=int, default=PAC_CAP_DEFAULT)
    p.add_argument("--allow-nonunique", action="store_true")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    ccn_col, amt_col = PAY_PRESETS[args.program]
    if args.pay_ccn:
        ccn_col = args.pay_ccn
    if args.pay_amt:
        amt_col = args.pay_amt
    result = sieve(
        load_leie(args.leie),
        load_csv(args.owners),
        load_csv(args.enroll),
        load_csv(args.pay),
        pay_ccn_col=ccn_col,
        pay_amt_col=amt_col,
        min_pay=args.min_pay,
        pac_cap=args.pac_cap,
        require_unique=not args.allow_nonunique,
    )
    if args.json:
        json.dump(result.as_dict(), sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        sys.stdout.write(format_report(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
