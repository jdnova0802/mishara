#!/usr/bin/env python3
"""Download Florida DBPR food and lodging extracts and build the license clock."""

from __future__ import annotations

import argparse
import csv
import sqlite3
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DB_PATH = DATA / "licenses.sqlite"
BASE = "https://www2.myfloridalicense.com/sto/file_download/extracts"

FOOD = [f"hrfood{i}.csv" for i in range(1, 8)]
LODGING = [f"hrlodge{i}.csv" for i in range(1, 8)]

PRIMARY = {
    "20": "Current",
    "30": "Probation",
    "42": "Suspended",
    "45": "Delinquent",
    "46": "Voluntary relinquishment",
    "47": "Discipline relinquishment",
}
SECONDARY = {
    "10": "Inactive",
    "20": "Active",
}
LODGING_TYPE = {
    "2001": "Hotel",
    "2002": "Motel",
    "2003": "Apartment",
    "2004": "Rooming house",
    "2005": "Bed and breakfast",
    "2006": "Resort condominium",
    "2007": "Resort dwelling",
}
FOOD_RANK = {
    "SEAT": "Seating",
    "NOST": "Non-seating",
    "CATR": "Catering",
    "MFDV": "Mobile food vehicle",
    "HTDG": "Hot dog cart",
    "VEND": "Vending machine",
    "PARK": "Theme park food cart",
}


def parse_date(value: str) -> date | None:
    text = (value or "").strip()
    if not text:
        return None
    for fmt in ("%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def download(name: str, dest: Path) -> None:
    url = f"{BASE}/{name}"
    req = urllib.request.Request(url, headers={"User-Agent": "license-clock/1.0"})
    with urllib.request.urlopen(req, timeout=120) as response:
        dest.write_bytes(response.read())


def kind_label(kind: str, row: dict) -> str:
    if kind == "lodging":
        code = (row.get("License Type Code") or "").strip()
        rank = (row.get("Rank Code") or "").strip()
        label = LODGING_TYPE.get(code, code or "Lodging")
        return f"{label} {rank}".strip()
    rank = (row.get("Rank Code") or "").strip()
    return FOOD_RANK.get(rank, rank or "Food service")


def load_file(path: Path, kind: str, source_file: str, as_of: date) -> list[tuple]:
    rows = []
    with path.open(newline="", encoding="latin-1") as handle:
        for raw in csv.DictReader(handle):
            license_number = (raw.get("License Number") or "").strip().upper()
            if not license_number:
                continue
            expiry = parse_date(raw.get("License Expiry Date") or "")
            inspection = parse_date(raw.get("Last Inspection Date") or "")
            primary = (raw.get("Primary Status Code") or "").strip()
            secondary = (raw.get("Secondary Status Code") or "").strip()
            days_expired = (as_of - expiry).days if expiry else None
            inspection_lag = (inspection - expiry).days if inspection and expiry else None
            expired_over_60 = bool(days_expired is not None and days_expired > 60)
            inspected_after_60 = bool(
                secondary == "20"
                and inspection_lag is not None
                and inspection_lag > 60
            )
            rows.append(
                (
                    license_number,
                    kind,
                    source_file,
                    (raw.get("Business Name") or "").strip(),
                    (raw.get("Licensee Name") or "").strip(),
                    (raw.get("Location Street Address") or "").strip(),
                    (raw.get("Location Address Line 2") or "").strip(),
                    (raw.get("Location City") or "").strip(),
                    (raw.get("Location State Code") or "").strip(),
                    (raw.get("Location Zip Code") or "").strip(),
                    (raw.get("Location County") or "").strip(),
                    (raw.get("District") or "").strip(),
                    (raw.get("License Type Code") or "").strip(),
                    (raw.get("Rank Code") or "").strip(),
                    kind_label(kind, raw),
                    primary,
                    PRIMARY.get(primary, primary or "Unknown"),
                    secondary,
                    SECONDARY.get(secondary, secondary or "Unknown"),
                    expiry.isoformat() if expiry else "",
                    inspection.isoformat() if inspection else "",
                    (raw.get("Number of Seats or Rental Units") or "").strip(),
                    days_expired,
                    inspection_lag,
                    int(expired_over_60),
                    int(inspected_after_60),
                )
            )
    return rows


def build(source_dir: Path | None, refresh: bool, as_of: date) -> Path:
    DATA.mkdir(parents=True, exist_ok=True)
    raw_dir = DATA / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    files = [("food", name) for name in FOOD] + [("lodging", name) for name in LODGING]
    loaded: list[tuple] = []
    for kind, name in files:
        if source_dir is not None:
            path = source_dir / name
            if not path.exists():
                raise SystemExit(f"missing {path}")
        else:
            path = raw_dir / name
            if refresh or not path.exists():
                print(f"download {name}", flush=True)
                download(name, path)
        loaded.extend(load_file(path, kind, name, as_of))

    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE licenses (
            id INTEGER PRIMARY KEY,
            license_number TEXT NOT NULL,
            kind TEXT NOT NULL,
            source_file TEXT NOT NULL,
            business_name TEXT,
            licensee_name TEXT,
            street TEXT,
            street2 TEXT,
            city TEXT,
            state TEXT,
            zip TEXT,
            county TEXT,
            district TEXT,
            type_code TEXT,
            rank_code TEXT,
            type_label TEXT,
            primary_code TEXT,
            primary_label TEXT,
            secondary_code TEXT,
            secondary_label TEXT,
            expiry TEXT,
            last_inspection TEXT,
            seats_or_units TEXT,
            days_expired INTEGER,
            inspection_lag_days INTEGER,
            expired_over_60 INTEGER NOT NULL,
            inspected_after_60 INTEGER NOT NULL
        )
        """
    )
    conn.execute(
        "CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
    )
    conn.executemany(
        """
        INSERT INTO licenses (
            license_number, kind, source_file, business_name, licensee_name,
            street, street2, city, state, zip, county, district, type_code, rank_code,
            type_label, primary_code, primary_label, secondary_code, secondary_label,
            expiry, last_inspection, seats_or_units, days_expired, inspection_lag_days,
            expired_over_60, inspected_after_60
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        loaded,
    )
    conn.executemany(
        "INSERT INTO meta(key, value) VALUES (?, ?)",
        [
            ("as_of", as_of.isoformat()),
            ("built_at", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")),
            ("row_count", str(len(loaded))),
            ("source", BASE),
        ],
    )
    conn.execute("CREATE INDEX idx_license ON licenses(license_number)")
    conn.execute("CREATE INDEX idx_watch ON licenses(inspected_after_60, expired_over_60, kind)")
    conn.execute("CREATE INDEX idx_city ON licenses(city)")
    conn.commit()
    conn.close()
    print(f"wrote {DB_PATH} rows={len(loaded)} as_of={as_of.isoformat()}")
    return DB_PATH


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the Florida food and lodging license clock")
    parser.add_argument("--from-dir", type=Path, help="Read extracts from this folder instead of downloading")
    parser.add_argument("--refresh", action="store_true", help="Download fresh extracts")
    parser.add_argument("--as-of", default=date.today().isoformat())
    args = parser.parse_args()
    build(args.from_dir, args.refresh, date.fromisoformat(args.as_of))


if __name__ == "__main__":
    main()
