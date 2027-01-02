#!/usr/bin/env python3
"""License clock desk. Public Florida food and lodging records. No billing."""

from __future__ import annotations

import html
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "licenses.sqlite"
SOURCE = "https://www2.myfloridalicense.com/sto/file_download/extracts"
RULES = [
    (
        "Fla. Stat. § 509.241",
        "https://www.flsenate.gov/Laws/Statutes/2026/509.241",
        "A public food service or lodging establishment must hold a license. Operating without a license is a second-degree misdemeanor.",
    ),
    (
        "Fla. Admin. Code r. 61C-1.002(7)",
        "https://www2.myfloridalicense.com/hr/statutes/documents/61C_2026-03.pdf",
        "An establishment operating on an expired license is deemed to be operating without a license.",
    ),
    (
        "Fla. Admin. Code penalty schedule, 61C",
        "https://www2.myfloridalicense.com/hr/statutes/documents/61C_2026-03.pdf",
        "The March 2026 schedule names operating with a license expired for more than 60 days.",
    ),
    (
        "Fla. Stat. § 509.261",
        "https://www.flsenate.gov/Laws/Statutes/2026/0509.261",
        "The division shall post a closed-for-operation sign on an establishment determined to be operating without a license.",
    ),
]


def connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise SystemExit("license database missing; run python3 clock/build.py")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def meta(conn: sqlite3.Connection) -> dict[str, str]:
    return {row["key"]: row["value"] for row in conn.execute("SELECT key, value FROM meta")}


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value))


def page(title: str, body: str, as_of: str) -> bytes:
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="stylesheet" href="/static/desk.css">
</head>
<body>
<header>
  <a class="brand" href="/">License clock</a>
  <nav>
    <a href="/watch">Watch list</a>
    <a href="/expired">Expired over 60 days</a>
  </nav>
  <form action="/search" method="get">
    <label class="sr" for="q">License number</label>
    <input id="q" name="q" placeholder="License number" autocomplete="off">
    <button type="submit">Open</button>
  </form>
</header>
<main>
{body}
</main>
<footer>
  Records as of {esc(as_of)}. Source files are the Florida DBPR public extracts.
  An inspection date after expiry is the division's recorded contact. It is not a finding that the establishment was open that day.
</footer>
</body>
</html>
"""
    return doc.encode("utf-8")


def counts(conn: sqlite3.Connection) -> dict[str, int]:
    row = conn.execute(
        """
        SELECT
          COUNT(*) AS total,
          COUNT(DISTINCT license_number) AS licenses,
          SUM(CASE WHEN kind='food' THEN 1 ELSE 0 END) AS food,
          SUM(CASE WHEN kind='lodging' THEN 1 ELSE 0 END) AS lodging,
          SUM(expired_over_60) AS expired_over_60,
          SUM(inspected_after_60) AS inspected_after_60
        FROM licenses
        """
    ).fetchone()
    return {key: int(row[key] or 0) for key in row.keys()}


def home(conn: sqlite3.Connection) -> str:
    info = meta(conn)
    c = counts(conn)
    rules = "".join(
        f"<li><a href=\"{esc(url)}\">{esc(name)}</a> — {esc(text)}</li>"
        for name, url, text in RULES
    )
    return f"""
<section class="hero">
  <p class="kicker">Florida food and lodging</p>
  <h1>Licenses past the 60-day line, checked against the state file.</h1>
  <p>Each row is a license number, an expiry date, a status, and the last inspection date printed in the division extract. Open the license to see the source file.</p>
</section>
<section class="stats">
  <a href="/watch"><strong>{c['inspected_after_60']:,}</strong><span>Active location rows inspected more than 60 days after expiry</span></a>
  <a href="/expired"><strong>{c['expired_over_60']:,}</strong><span>Location rows expired more than 60 days</span></a>
  <div><strong>{c['food']:,}</strong><span>Food service rows in the extracts</span></div>
  <div><strong>{c['lodging']:,}</strong><span>Lodging rows in the extracts</span></div>
</section>
<section>
  <h2>The rule on the file</h2>
  <ul class="rules">{rules}</ul>
</section>
<section>
  <h2>Files read</h2>
  <p>{c['total']:,} location rows, {c['licenses']:,} license numbers. A lodging license can cover more than one location, so the file repeats the license number. Snapshot date {esc(info.get('as_of', ''))}. Built {esc(info.get('built_at', ''))}.</p>
  <p><a href="{SOURCE}/hrfood1.csv">hrfood1.csv</a> through hrfood7.csv, and <a href="{SOURCE}/hrlodge1.csv">hrlodge1.csv</a> through hrlodge7.csv.</p>
</section>
"""


def table(rows: list[sqlite3.Row], empty: str) -> str:
    if not rows:
        return f"<p class='empty'>{esc(empty)}</p>"
    body = []
    for row in rows:
        body.append(
            "<tr>"
            f"<td><a href=\"/license/{quote(row['license_number'])}\">{esc(row['license_number'])}</a></td>"
            f"<td>{esc(row['business_name'])}</td>"
            f"<td>{esc(row['city'])}{(' · ' + esc(row['street2'])) if row['street2'] else ''}</td>"
            f"<td>{esc(row['type_label'])}</td>"
            f"<td>{esc(row['primary_label'])}</td>"
            f"<td>{esc(row['secondary_label'])}</td>"
            f"<td>{esc(row['expiry'])}</td>"
            f"<td>{esc(row['last_inspection'] or '—')}</td>"
            f"<td>{esc(row['inspection_lag_days'] if row['inspection_lag_days'] is not None else '—')}</td>"
            "</tr>"
        )
    return (
        "<div class='table-wrap'><table><thead><tr>"
        "<th>License</th><th>Business</th><th>City</th><th>Type</th>"
        "<th>Primary</th><th>Secondary</th><th>Expiry</th><th>Last inspection</th><th>Days after expiry</th>"
        "</tr></thead><tbody>"
        + "".join(body)
        + "</tbody></table></div>"
    )


def listing(conn: sqlite3.Connection, query: dict[str, list[str]], mode: str) -> str:
    kind = (query.get("kind") or [""])[0]
    city = (query.get("city") or [""])[0].strip()
    district = (query.get("district") or [""])[0].strip()
    where = ["inspected_after_60 = 1"] if mode == "watch" else ["expired_over_60 = 1"]
    args: list[object] = []
    if kind in ("food", "lodging"):
        where.append("kind = ?")
        args.append(kind)
    if city:
        where.append("upper(city) = ?")
        args.append(city.upper())
    if district:
        where.append("district = ?")
        args.append(district)
    sql = (
        "SELECT * FROM licenses WHERE "
        + " AND ".join(where)
        + " ORDER BY inspection_lag_days DESC, expiry ASC LIMIT 200"
    )
    rows = list(conn.execute(sql, args))
    total = conn.execute(
        "SELECT COUNT(*) FROM licenses WHERE " + " AND ".join(where), args
    ).fetchone()[0]
    title = (
        "Active licenses inspected more than 60 days after expiry"
        if mode == "watch"
        else "Licenses expired more than 60 days"
    )
    note = (
        "Secondary status is Active, and the last inspection date is more than 60 days after the expiry date."
        if mode == "watch"
        else "The expiry date is more than 60 days before the snapshot date. An expired row without a later inspection does not show that the establishment kept operating."
    )
    action = "/watch" if mode == "watch" else "/expired"
    return f"""
<section>
  <h1>{esc(title)}</h1>
  <p>{esc(note)}</p>
  <form class="filters" method="get" action="{action}">
    <label>Kind
      <select name="kind">
        <option value="">All</option>
        <option value="food" {"selected" if kind=="food" else ""}>Food</option>
        <option value="lodging" {"selected" if kind=="lodging" else ""}>Lodging</option>
      </select>
    </label>
    <label>District
      <input name="district" value="{esc(district)}" placeholder="1-7">
    </label>
    <label>City
      <input name="city" value="{esc(city)}" placeholder="MIAMI">
    </label>
    <button type="submit">Filter</button>
  </form>
  <p>{total:,} location rows match. Showing up to 200, longest inspection lag first.</p>
  <p class="hint">On a narrow screen, scroll the table sideways to see status, expiry, and inspection dates.</p>
  {table(rows, "No licenses match this filter.")}
</section>
"""


def license_block(row: sqlite3.Row) -> str:
    source = f"{SOURCE}/{row['source_file']}"
    flags = []
    if row["expired_over_60"]:
        flags.append("Expired more than 60 days before the snapshot date.")
    if row["inspected_after_60"]:
        flags.append("Secondary status is Active, and the last inspection is more than 60 days after expiry.")
    if not flags:
        flags.append("This location row is not on the 60-day watch list for this snapshot.")
    flag_html = "".join(f"<li>{esc(item)}</li>" for item in flags)
    return f"""
<article class="record">
  <p class="kicker">{esc(row['kind'])} · district {esc(row['district'])}</p>
  <p class="place">{esc(row['business_name'])}<br>{esc(row['street'])}{('<br>' + esc(row['street2'])) if row['street2'] else ''}<br>{esc(row['city'])}, {esc(row['state'])} {esc(row['zip'])}</p>
  <ul class="flags">{flag_html}</ul>
  <dl>
    <div><dt>Licensee</dt><dd>{esc(row['licensee_name'])}</dd></div>
    <div><dt>Type</dt><dd>{esc(row['type_label'])}</dd></div>
    <div><dt>Primary status</dt><dd>{esc(row['primary_code'])} {esc(row['primary_label'])}</dd></div>
    <div><dt>Secondary status</dt><dd>{esc(row['secondary_code'])} {esc(row['secondary_label'])}</dd></div>
    <div><dt>Expiry</dt><dd>{esc(row['expiry'] or '—')}</dd></div>
    <div><dt>Last inspection</dt><dd>{esc(row['last_inspection'] or '—')}</dd></div>
    <div><dt>Days from expiry to inspection</dt><dd>{esc(row['inspection_lag_days'] if row['inspection_lag_days'] is not None else '—')}</dd></div>
    <div><dt>Days expired on snapshot date</dt><dd>{esc(row['days_expired'] if row['days_expired'] is not None else '—')}</dd></div>
    <div><dt>County</dt><dd>{esc(row['county'])}</dd></div>
    <div><dt>Seats or units</dt><dd>{esc(row['seats_or_units'] or '—')}</dd></div>
    <div><dt>Source file</dt><dd><a href="{esc(source)}">{esc(row['source_file'])}</a></dd></div>
  </dl>
</article>
"""


def license_page(conn: sqlite3.Connection, number: str) -> tuple[int, str]:
    rows = list(
        conn.execute(
            "SELECT * FROM licenses WHERE license_number = ? ORDER BY street, street2, city",
            (number.upper(),),
        )
    )
    if not rows:
        return 404, f"<section><h1>No license {esc(number)}</h1><p>That number is not in the extracts used for this snapshot.</p></section>"
    blocks = "".join(license_block(row) for row in rows)
    noun = "location row" if len(rows) == 1 else "location rows"
    return 200, f"""
<section>
  <h1>{esc(rows[0]['license_number'])}</h1>
  <p>{len(rows)} {noun} in the extracts. Open the source file and match the license number, street, expiry, status codes, and inspection date.</p>
  {blocks}
</section>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        print(f"{self.address_string()} {fmt % args}")

    def send_html(self, status: int, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/static/desk.css":
            css = (ROOT / "static" / "desk.css").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/css; charset=utf-8")
            self.send_header("Content-Length", str(len(css)))
            self.end_headers()
            self.wfile.write(css)
            return
        conn = connect()
        try:
            info = meta(conn)
            as_of = info.get("as_of", "")
            query = parse_qs(parsed.query)
            if parsed.path == "/":
                self.send_html(200, page("License clock", home(conn), as_of))
                return
            if parsed.path == "/watch":
                self.send_html(200, page("Watch list", listing(conn, query, "watch"), as_of))
                return
            if parsed.path == "/expired":
                self.send_html(200, page("Expired over 60 days", listing(conn, query, "expired"), as_of))
                return
            if parsed.path == "/search":
                number = (query.get("q") or [""])[0].strip()
                if not number:
                    self.send_html(400, page("License number required", "<section><h1>Enter a license number</h1></section>", as_of))
                    return
                self.send_response(302)
                self.send_header("Location", f"/license/{quote(number.upper())}")
                self.end_headers()
                return
            if parsed.path.startswith("/license/"):
                number = parsed.path.split("/license/", 1)[1]
                status, body = license_page(conn, number)
                self.send_html(status, page(number, body, as_of))
                return
            self.send_html(404, page("Not found", "<section><h1>Page not found</h1></section>", as_of))
        finally:
            conn.close()


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", 8765), Handler)
    print("license clock on http://127.0.0.1:8765", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
