"""Keep Nisaba mouths on the current book. Not a PDF parser.

Repo scan fails when live copy still names an old QUSFI month as if it
were current. Live probe fetches brand URLs and applies the same rule.
The SVO PDF hash stays on watch_qusfi.py.
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SPEC = "nisaba-keep-v1"
GATE_ORIGIN = "https://gate.velaru.xyz"
LIVE_COPY = (
    "gate/diligence.py",
    "gate/templates/diligence.html",
    "gate/templates/qusfi.html",
    "gate/templates/bind_room.html",
    "gate/templates/finding_ccb.html",
)
MOUTHS: dict[str, tuple[str, ...]] = {
    "gate": (
        "/qusfi",
        "/diligence",
        "/bind-room",
        "/finding/ccb",
        "/.well-known/qusfi.json",
        "/health",
    ),
    "velaru": ("/verify", "/check", "/health"),
    "mishara": ("/",),
    "erra": ("/erra",),
    "verra": ("/verra",),
}


def _repo_root() -> Path:
    here = Path(__file__).resolve().parent
    if (here / "diligence.py").is_file() and (here.parent / "gate").is_dir():
        return here.parent
    return here


def _lists() -> list[dict[str, Any]]:
    data = json.loads((_repo_root() / "gate" / "data" / "qusfi_lists.json").read_text(encoding="utf-8"))
    return list(data.get("lists") or [])


def book() -> dict[str, str]:
    try:
        from gate import qusfi as qusfi_mod
    except ImportError:
        import qusfi as qusfi_mod
    return {
        "current_as_of": qusfi_mod.CURRENT_AS_OF,
        "prior_as_of": qusfi_mod.PRIOR_AS_OF,
    }


def current_title() -> str:
    try:
        from gate import diligence as diligence_mod
    except ImportError:
        import diligence as diligence_mod
    return diligence_mod.svo_list_words()[0]


def banned_current_labels() -> list[str]:
    """English titles of intermediate lists. Prior and current stay allowed."""
    try:
        from gate import qusfi as qusfi_mod
    except ImportError:
        import qusfi as qusfi_mod
    allow = {qusfi_mod.CURRENT_AS_OF, qusfi_mod.PRIOR_AS_OF}
    out: list[str] = []
    for row in _lists():
        as_of = str(row.get("as_of") or "")
        title = str(row.get("title") or "").strip()
        if as_of and as_of not in allow and title:
            out.append(title)
    return out


def hits_in(text: str, *, path: str) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    blob = text or ""
    for label in banned_current_labels():
        if label and label in blob:
            found.append({"path": path, "stale_label": label})
    return found


def scan_repo(root: Path | None = None) -> dict[str, Any]:
    base = root or _repo_root()
    hits: list[dict[str, str]] = []
    missing: list[str] = []
    for rel in LIVE_COPY:
        path = base / rel
        if not path.is_file():
            missing.append(rel)
            continue
        hits.extend(hits_in(path.read_text(encoding="utf-8"), path=rel))
    return {
        "ok": not hits and not missing,
        "hits": hits,
        "missing": missing,
        "files": list(LIVE_COPY),
    }


def brands() -> list[dict[str, Any]]:
    try:
        from gate import family_voices as voices_mod
    except ImportError:
        import family_voices as voices_mod
    out: list[dict[str, Any]] = []
    for slug, mouths in MOUTHS.items():
        voice = voices_mod.VOICES.get(slug) or {}
        origin = (voice.get("url") or "").rstrip("/")
        if slug == "gate":
            origin = GATE_ORIGIN
        if slug in {"erra", "verra"}:
            origin = "https://velaru.xyz"
        out.append(
            {
                "id": slug,
                "name": voice.get("name") or slug,
                "origin": origin,
                "paths": list(mouths),
            }
        )
    return out


_PULSE: dict[str, Any] | None = None
_PULSE_AT = 0.0
PULSE_TTL_SEC = 900


def _skip_pdf_probe() -> bool:
    if (os.getenv("GATE_KEEP_PROBE") or "").strip() == "0":
        return True
    if (os.getenv("GATE_DEV_MODE") or "").strip() in {"1", "true", "TRUE"}:
        return True
    return False


def pulse(*, force: bool = False, timeout: int = 8) -> dict[str, Any]:
    """Last SVO PDF hash probe. Does not ingest a new list.

    Cached 15 minutes. Dev skips the fetch so a page render is not a scrape.
    """
    global _PULSE, _PULSE_AT
    now = time.monotonic()
    if not force and _PULSE is not None and (now - _PULSE_AT) < PULSE_TTL_SEC:
        return dict(_PULSE)
    meta = book()
    body: dict[str, Any] = {
        "current_as_of": meta["current_as_of"],
        "probed": False,
        "pdf_match": None,
        "probed_at": None,
        "word": "not probed",
        "error": None,
    }
    if _skip_pdf_probe():
        body["word"] = "QUSFI " + meta["current_as_of"] + " · not probed in this process"
        _PULSE = body
        _PULSE_AT = now
        return dict(body)
    try:
        from gate import watch_qusfi as watch_mod
    except ImportError:
        import watch_qusfi as watch_mod
    current = watch_mod.vendored_current()
    expected = (current.get("pdf_sha256") or "").strip().lower()
    url = (current.get("source_url") or watch_mod.DEFAULT_URL).strip()
    probed_at = datetime.now(timezone.utc).isoformat()
    body["probed"] = True
    body["probed_at"] = probed_at
    try:
        live = watch_mod.fetch_sha256(url, timeout=timeout)
    except Exception:
        body["error"] = "fetch_failed"
        body["word"] = "QUSFI " + meta["current_as_of"] + " · probe failed"
        body["pdf_match"] = None
        _PULSE = body
        _PULSE_AT = now
        return dict(body)
    match = live == expected
    body["pdf_match"] = match
    body["pdf_sha256"] = live
    if match:
        body["word"] = "QUSFI " + meta["current_as_of"] + " · PDF hash matches"
    else:
        body["error"] = "pdf_moved"
        body["word"] = "QUSFI " + meta["current_as_of"] + " · PDF moved — vendor the new list"
    _PULSE = body
    _PULSE_AT = now
    return dict(body)


def catalog() -> dict[str, Any]:
    meta = book()
    repo = scan_repo()
    beat = pulse()
    ok = bool(repo.get("ok"))
    if beat.get("pdf_match") is False:
        ok = False
    return {
        "spec": SPEC,
        "firm": "Nisaba LLC",
        "current_as_of": meta["current_as_of"],
        "prior_as_of": meta["prior_as_of"],
        "current_title": current_title(),
        "banned_current_labels": banned_current_labels(),
        "repo": repo,
        "brands": brands(),
        "pdf_watch": "/watch/qusfi.py",
        "pulse": beat,
        "ok": ok,
        "their_production": False,
    }
