#!/usr/bin/env python3
"""Fail if Nisaba live copy still names an old QUSFI month as current.

  python3 gate/watch_keep.py --repo
  python3 gate/watch_keep.py --live --origin https://gate.velaru.xyz
  python3 gate/watch_keep.py --live --strict

Exit 0 if clean. Exit 2 if stale copy or (with --strict) a fetch failed.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import keep  # noqa: E402


def _fetch(url: str, timeout: int) -> tuple[int | None, str, str | None]:
    req = urllib.request.Request(
        url, headers={"User-Agent": "nisaba-keep/1", "Accept": "text/html,application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                text = raw.decode("utf-8", errors="replace")
            return resp.status, text, None
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            text = raw.decode("utf-8", errors="replace")
        except Exception:
            text = ""
        return exc.code, text, f"http_{exc.code}"
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return None, "", str(exc)


def probe_live(*, origin: str | None, timeout: int) -> dict:
    hits: list[dict[str, str]] = []
    gaps: list[dict[str, str]] = []
    wanted = (origin or "").rstrip("/")
    for brand in keep.brands():
        base = (brand.get("origin") or "").rstrip("/")
        if wanted and base != wanted:
            continue
        if not base:
            gaps.append({"brand": brand["id"], "error": "no_origin"})
            continue
        for path in brand["paths"]:
            url = base + path
            status, text, err = _fetch(url, timeout)
            if err and status is None:
                gaps.append({"brand": brand["id"], "url": url, "error": err})
                continue
            if status and status >= 400:
                gaps.append({"brand": brand["id"], "url": url, "error": f"http_{status}"})
            for hit in keep.hits_in(text, path=url):
                hits.append(hit)
            if path.endswith("qusfi.json") and text.strip().startswith("{"):
                try:
                    body = json.loads(text)
                    live_as_of = (body.get("current") or {}).get("as_of")
                    book_as_of = keep.book()["current_as_of"]
                    if live_as_of and live_as_of != book_as_of:
                        hits.append({"path": url, "stale_label": str(live_as_of)})
                except json.JSONDecodeError:
                    gaps.append({"brand": brand["id"], "url": url, "error": "bad_json"})
    return {"ok": not hits, "hits": hits, "gaps": gaps}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Keep Nisaba mouths on the current QUSFI month")
    parser.add_argument("--repo", action="store_true", help="Scan live copy in this checkout")
    parser.add_argument("--live", action="store_true", help="Fetch brand URLs")
    parser.add_argument("--origin", default="", help="Only probe this origin")
    parser.add_argument("--strict", action="store_true", help="Fail on fetch gaps too")
    parser.add_argument("--timeout", type=int, default=20)
    args = parser.parse_args(argv)
    if not args.repo and not args.live:
        args.repo = True
    report: dict = {"spec": keep.SPEC, "current_as_of": keep.book()["current_as_of"]}
    failed = False
    if args.repo:
        repo = keep.scan_repo()
        report["repo"] = repo
        if not repo.get("ok"):
            failed = True
    if args.live:
        live = probe_live(origin=args.origin or None, timeout=args.timeout)
        report["live"] = live
        if live.get("hits"):
            failed = True
        if args.strict and live.get("gaps"):
            failed = True
    print(json.dumps(report, sort_keys=True))
    if failed:
        print("FAIL keep", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
