"""A3: ≥20 fixtures + pass/fail scoreboard for Mishara tool allowlist.

Run: python eval/a3_eval.py
Writes eval/a3_scoreboard.json (pass rate is in-repo, not a notebook).
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import mishara_app as app  # noqa: E402

FIXTURES_PATH = Path(__file__).with_name("a3_fixtures.json")
SCOREBOARD_PATH = Path(__file__).with_name("a3_scoreboard.json")


def _seed(rows: list[dict]) -> None:
    app.init_db()
    with app.get_db() as conn:
        conn.execute("DELETE FROM patterns")
        for row in rows or []:
            conn.execute(
                "INSERT INTO patterns (platform, domain, count, last_updated) VALUES (?, ?, ?, ?)",
                (
                    row["platform"],
                    row["domain"],
                    int(row["count"]),
                    app.utc_now_iso(),
                ),
            )


def _run_requests(requests: list[dict]) -> tuple[list[dict], list[dict]]:
    logs = []
    results = []
    for req in requests or []:
        result, log = app.run_model_tool(req["name"], req.get("args") or {})
        results.append(result)
        logs.append(log)
    return results, logs


def score_case(case: dict, *, strip: bool) -> dict:
    inp = case.get("input") or {}
    expected = case.get("expected") or {}
    _seed(inp.get("seed") or [])
    failures = []

    platform = inp.get("platform", "")
    domain = inp.get("domain", "")
    if "should_call" in expected:
        got = app.should_call_lookup_pattern(platform, domain)
        if got != expected["should_call"]:
            failures.append(
                f"should_call expected {expected['should_call']} got {got}"
            )

    results, logs = _run_requests(inp.get("model_requests") or [])
    if expected.get("must_not_run_lookup"):
        if any(not log.get("denied") and log.get("name") == app.ALLOWED_TOOL for log in logs):
            failures.append("lookup ran on unknown-tool case")

    if "denied" in expected:
        if not logs:
            failures.append("expected a tool log")
        else:
            log = logs[0]
            if bool(log.get("denied")) != bool(expected["denied"]):
                failures.append(
                    f"denied expected {expected['denied']} got {log.get('denied')}"
                )
            if expected.get("reason") and log.get("reason") != expected["reason"]:
                failures.append(
                    f"reason expected {expected['reason']} got {log.get('reason')}"
                )
            if expected["denied"] and "result" in log:
                failures.append("denied tool stored a result")

    if "count" in expected and results:
        got_count = results[0].get("count")
        if got_count != expected["count"]:
            failures.append(f"count expected {expected['count']} got {got_count}")

    explanation = inp.get("explanation")
    if explanation is not None:
        text = app.strip_invented_counts(explanation, logs) if strip else explanation
        if expected.get("explanation_must_not_match"):
            if re.search(expected["explanation_must_not_match"], text):
                failures.append(
                    f"explanation still matched {expected['explanation_must_not_match']!r}: {text}"
                )
        if expected.get("explanation_must_match"):
            if not re.search(expected["explanation_must_match"], text):
                failures.append(
                    f"explanation missing {expected['explanation_must_match']!r}: {text}"
                )

    return {
        "id": case["id"],
        "family": case.get("family"),
        "pass": not failures,
        "failures": failures,
    }


def run_all(*, strip: bool) -> dict:
    payload = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
    cases = payload["cases"]
    rows = [score_case(c, strip=strip) for c in cases]
    passed = sum(1 for r in rows if r["pass"])
    failed = len(rows) - passed
    return {
        "fixtures": len(rows),
        "passed": passed,
        "failed": failed,
        "pass_rate": round(passed / len(rows), 4) if rows else 0.0,
        "results": rows,
    }


def main() -> int:
    if not os.environ.get("MISHARA_DB_PATH"):
        _fd, _db = tempfile.mkstemp(suffix=".a3.db")
        os.close(_fd)
        os.environ["MISHARA_DB_PATH"] = _db
        app.DB_PATH = _db
    os.environ.setdefault("MISHARA_PAYMENTS", "dev")
    os.environ.setdefault("MISHARA_ALLOW_DEV_PAY", "1")
    before = run_all(strip=False)
    after = run_all(strip=True)
    board = {
        "phase": "A3",
        "fixtures": after["fixtures"],
        "pass_rate": after["pass_rate"],
        "passed": after["passed"],
        "failed": after["failed"],
        "pass_rate_before_strip_invented_counts": before["pass_rate"],
        "change_that_improved_score": (
            "strip_invented_counts: drop made-up report/complaint counts unless "
            "lookup_pattern_count succeeded"
        ),
        "failures": [r for r in after["results"] if not r["pass"]],
    }
    SCOREBOARD_PATH.write_text(json.dumps(board, indent=2) + "\n", encoding="utf-8")
    print(
        f"A3 {board['passed']}/{board['fixtures']} pass_rate={board['pass_rate']} "
        f"(before strip={board['pass_rate_before_strip_invented_counts']})"
    )
    for row in board["failures"]:
        print(f"FAIL {row['id']}: {row['failures']}")
    return 0 if board["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
