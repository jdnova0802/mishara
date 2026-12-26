#!/usr/bin/env python3
"""Recompute the published Medicaid receipt totals from the extract CSVs.

Optional argument: path to the public HHS parquet. When given, its SHA-256
must match the checksum published on the HHS dataset page.
"""
from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PUBLIC_SHA256 = "f646d426126638dd0177cb14a86bfe7d7e9ed6b081a3e1c270bfe5070fb3fb94"

RECEIPTS = [
    {
        "name": "Thera-Play Pediatrics",
        "file": "extracts/thera-play-1851558738.csv",
        "sha256": "0513a8053ecb73c52df6f6a40cf3fbf3bc984fe5a3e6153c85f264e1867fcc7a",
        "npi": "1851558738",
        "after_month": "2019-02",
        "rows": 1360,
        "claim_lines": 104532,
        "paid": 7936421.78,
    },
    {
        "name": "Can-Teens Foundation",
        "file": "extracts/can-teens-1801568092.csv",
        "sha256": "facea8814f64df08a529b7227e6c3448dfa5eebd3d7bb9996b6a20279c38eea9",
        "npi": "1801568092",
        "after_month": "2024-04",
        "rows": 34,
        "claim_lines": 16965,
        "paid": 1322274.56,
    },
    {
        "name": "Recovery Street Central LLC",
        "file": "extracts/recovery-street-1174132542.csv",
        "sha256": "254a8a1b44352360b4ddb02d3c17cdaff5d45b797b3e02b08101cba177ca15fe",
        "npi": "1174132542",
        "after_month": "2022-04",
        "rows": 256,
        "claim_lines": 103075,
        "paid": 15282835.53,
    },
    {
        "name": "Cornerstone Herkimer",
        "file": "extracts/cornerstone-herkimer-1588100986.csv",
        "sha256": "789a42000e91ef68420ce54446ac17743206d1adf344a4a3aebf5e74f13a24e2",
        "npi": "1588100986",
        "after_month": "2017-05",
        "rows": 668,
        "claim_lines": 48270,
        "paid": 5442684.46,
    },
    {
        "name": "Alpha Care Medical",
        "file": "extracts/alpha-care-1417409905.csv",
        "sha256": "7a9ec2443b394a9252350f0d47f00df4ada01ba29e29bd42da60fbfbe765ea4a",
        "npi": "1417409905",
        "after_month": "2021-02",
        "rows": 480,
        "claim_lines": 43255,
        "paid": 1610121.93,
    },
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sum_extract(path: Path, npi: str, after_month: str) -> tuple[int, int, float]:
    rows = 0
    claim_lines = 0
    paid = 0.0
    with path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            if row["BILLING_PROVIDER_NPI_NUM"] != npi:
                raise SystemExit(f"{path.name}: unexpected billing NPI {row['BILLING_PROVIDER_NPI_NUM']}")
            if row["CLAIM_FROM_MONTH"] <= after_month:
                continue
            rows += 1
            claim_lines += int(row["TOTAL_CLAIM_LINES"])
            paid += float(row["TOTAL_PAID"])
    return rows, claim_lines, round(paid, 2)


def main() -> int:
    failed = False
    if len(sys.argv) == 2:
        parquet = Path(sys.argv[1])
        got = sha256_file(parquet)
        print(f"public parquet sha256: {got}")
        if got != PUBLIC_SHA256:
            print("public parquet hash mismatch")
            failed = True
        else:
            print("public parquet hash matches the HHS dataset page")
    elif len(sys.argv) > 2:
        print("usage: python3 verify.py [medicaid-provider-spending.parquet]")
        return 2

    for receipt in RECEIPTS:
        path = ROOT / receipt["file"]
        got_hash = sha256_file(path)
        rows, claim_lines, paid = sum_extract(path, receipt["npi"], receipt["after_month"])
        ok = (
            got_hash == receipt["sha256"]
            and rows == receipt["rows"]
            and claim_lines == receipt["claim_lines"]
            and paid == receipt["paid"]
        )
        status = "OK" if ok else "MISMATCH"
        print(
            f"{status} {receipt['name']}: rows={rows} claim_lines={claim_lines} "
            f"paid={paid:.2f} sha256={got_hash}"
        )
        if not ok:
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
