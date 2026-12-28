"""Daily encrypted snapshots of the receipt DB and Merkle tree.

Unanchored/local-only mode has no other copy. Without this, a dead volume
makes every issued receipt unverifiable. Not a certificate. Not item 142.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

try:
    from gate import db as db_mod
    from gate import evidence_log as evidence_log_mod
    from gate import jcs as jcs_mod
except ImportError:
    import db as db_mod
    import evidence_log as evidence_log_mod
    import jcs as jcs_mod

SPEC = "gate-encrypted-backup-v1"
CADENCE = timedelta(hours=24)


def _iso(dt: datetime | None = None) -> str:
    return (dt or datetime.now(timezone.utc)).replace(microsecond=0).isoformat()


def _parse(ts: str | None) -> datetime | None:
    if not ts:
        return None
    s = str(ts).strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return None


def _key() -> bytes | None:
    raw = (os.getenv("GATE_BACKUP_KEY") or "").strip()
    if not raw:
        return None
    try:
        import base64

        b = base64.b64decode(raw + "=" * (-len(raw) % 4), validate=False)
    except Exception:
        b = raw.encode("utf-8")
    if len(b) >= 32:
        return b[:32]
    return hashlib.sha256(b).digest()


def _state_path() -> Path:
    base = os.getenv("GATE_BACKUP_STATE") or ""
    if base:
        return Path(base)
    dbp = os.getenv("GATE_DB_PATH") or ""
    if dbp:
        return Path(str(dbp) + ".backup-state.json")
    return Path(tempfile.gettempdir()) / "gate-backup-state.json"


def _load_state() -> dict[str, Any]:
    path = _state_path()
    if not path.exists():
        return {"spec": SPEC}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"spec": SPEC}
    return data if isinstance(data, dict) else {"spec": SPEC}


def _save_state(state: dict[str, Any]) -> None:
    path = _state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def configured() -> bool:
    return bool(_key()) and bool(
        (os.getenv("GATE_BACKUP_DIR") or "").strip()
        or (os.getenv("GATE_BACKUP_BUCKET") or "").strip()
        or (os.getenv("GATE_BACKUP_PUT_URL") or "").strip()
    )


def status() -> dict[str, Any]:
    st = _load_state()
    last = _parse(str(st.get("last_ok_at") or ""))
    due = last is None or datetime.now(timezone.utc) - last >= CADENCE
    sqlite = db_mod.sqlite_health()
    return {
        "spec": SPEC,
        "configured": configured(),
        "key_configured": bool(_key()),
        "due": due,
        "last_ok_at": st.get("last_ok_at"),
        "last_locator": st.get("last_locator"),
        "sqlite": sqlite,
        "streaming_wal_replica": False,
        "plain": (
            "Encrypted daily copy of bind_events + Merkle head to GATE_BACKUP_DIR or S3/R2 "
            "(GATE_BACKUP_BUCKET + GATE_BACKUP_ENDPOINT). Not Litestream. "
            "Unanchored hosts have no other copy."
            if configured()
            else (
                "Backup key and S3/R2 destination unset (GATE_BACKUP_KEY + "
                "GATE_BACKUP_BUCKET/GATE_BACKUP_DIR). Local-only history can die with this volume."
            )
        ),
    }


def _sqlite_bytes() -> bytes:
    src = sqlite3.connect(db_mod.DB_PATH)
    try:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        tmp.close()
        dest = sqlite3.connect(tmp.name)
        try:
            src.backup(dest)
        finally:
            dest.close()
        data = Path(tmp.name).read_bytes()
    finally:
        src.close()
        try:
            os.unlink(tmp.name)
        except OSError:
            pass
    return data


def snapshot() -> dict[str, Any]:
    import base64

    rows = db_mod.list_bind_events_chronological(limit=100000)
    leaves = evidence_log_mod.log_from_rows(rows)
    head = evidence_log_mod.signed_tree_head(leaves)
    blob = {
        "spec": SPEC,
        "as_of": _iso(),
        "tree_size": head.get("tree_size"),
        "root_hash": head.get("root_hash"),
        "head": head,
        "sqlite_b64": base64.b64encode(_sqlite_bytes()).decode("ascii"),
    }
    return blob


def encrypt(blob: dict[str, Any]) -> bytes:
    key = _key()
    if not key:
        raise RuntimeError("backup_key_missing")
    nonce = os.urandom(12)
    aes = AESGCM(key)
    pt = jcs_mod.dumps(blob).encode("utf-8")
    ct = aes.encrypt(nonce, pt, spec_aad())
    return nonce + ct


def spec_aad() -> bytes:
    return SPEC.encode("utf-8")


def _put_local(payload: bytes, name: str) -> str:
    dest = Path(os.getenv("GATE_BACKUP_DIR") or tempfile.gettempdir())
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / name
    path.write_bytes(payload)
    return str(path)


def _put_http(payload: bytes, name: str) -> str:
    import requests

    url = (os.getenv("GATE_BACKUP_PUT_URL") or "").strip()
    if url:
        loc = url.rstrip("/") + "/" + name if not url.endswith("=") else url
        r = requests.put(loc, data=payload, timeout=30)
        r.raise_for_status()
        return loc
    bucket = (os.getenv("GATE_BACKUP_BUCKET") or "").strip()
    endpoint = (os.getenv("GATE_BACKUP_ENDPOINT") or "").rstrip("/")
    access = (os.getenv("GATE_BACKUP_ACCESS_KEY") or os.getenv("AWS_ACCESS_KEY_ID") or "").strip()
    secret = (os.getenv("GATE_BACKUP_SECRET_KEY") or os.getenv("AWS_SECRET_ACCESS_KEY") or "").strip()
    region = (os.getenv("GATE_BACKUP_REGION") or "auto").strip() or "auto"
    if not (bucket and endpoint and access and secret):
        raise RuntimeError("backup_destination_missing")
    loc = f"{endpoint}/{bucket}/{name}"
    r = requests.put(
        loc,
        data=payload,
        headers={"Content-Type": "application/octet-stream"},
        auth=_sigv4(access, secret, region),
        timeout=30,
    )
    r.raise_for_status()
    return loc


class _sigv4:
    """Minimal AWS SigV4 signer for PUT Object (S3 / R2)."""

    def __init__(self, access: str, secret: str, region: str):
        self.access = access
        self.secret = secret
        self.region = region

    def __call__(self, request):
        import hashlib
        import hmac
        from datetime import datetime, timezone
        from urllib.parse import urlparse

        now = datetime.now(timezone.utc)
        amz = now.strftime("%Y%m%dT%H%M%SZ")
        datestamp = now.strftime("%Y%m%d")
        parsed = urlparse(request.url)
        host = parsed.netloc
        path = parsed.path or "/"
        payload_hash = hashlib.sha256(request.body or b"").hexdigest()
        canonical = (
            f"PUT\n{path}\n\nhost:{host}\nx-amz-content-sha256:{payload_hash}\n"
            f"x-amz-date:{amz}\n\nhost;x-amz-content-sha256;x-amz-date\n{payload_hash}"
        )
        scope = f"{datestamp}/{self.region}/s3/aws4_request"
        string = f"AWS4-HMAC-SHA256\n{amz}\n{scope}\n{hashlib.sha256(canonical.encode()).hexdigest()}"

        def _hm(key: bytes, msg: str) -> bytes:
            return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

        k_date = _hm(("AWS4" + self.secret).encode("utf-8"), datestamp)
        k_region = hmac.new(k_date, self.region.encode(), hashlib.sha256).digest()
        k_svc = hmac.new(k_region, b"s3", hashlib.sha256).digest()
        k_sign = hmac.new(k_svc, b"aws4_request", hashlib.sha256).digest()
        sig = hmac.new(k_sign, string.encode(), hashlib.sha256).hexdigest()
        request.headers["x-amz-date"] = amz
        request.headers["x-amz-content-sha256"] = payload_hash
        request.headers["Authorization"] = (
            f"AWS4-HMAC-SHA256 Credential={self.access}/{scope}, "
            f"SignedHeaders=host;x-amz-content-sha256;x-amz-date, Signature={sig}"
        )
        return request


_SCHEDULER_STARTED = False


def start_scheduler() -> None:
    """Daily encrypted copy. Local-only mode has no other receipt history."""
    global _SCHEDULER_STARTED
    if _SCHEDULER_STARTED:
        return
    if (os.getenv("GATE_BACKUP_AUTORUN") or "1").strip().lower() in ("0", "false", "no"):
        return
    if not _key():
        return
    import threading
    import time as _time

    def _loop() -> None:
        while True:
            try:
                run(force=False)
            except Exception:
                pass
            _time.sleep(3600)

    threading.Thread(target=_loop, daemon=True, name="gate-backup-daily").start()
    _SCHEDULER_STARTED = True


def run(*, force: bool = False) -> dict[str, Any]:
    st = status()
    if not st["key_configured"]:
        return {**st, "ok": False, "error": "backup_key_missing"}
    if not force and not st["due"] and st.get("last_ok_at"):
        return {**st, "ok": True, "skipped": True}
    try:
        blob = snapshot()
        payload = encrypt(blob)
        name = f"gate-backup-{blob['as_of'].replace(':', '')}.bin"
        try:
            with db_mod.db() as conn:
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except sqlite3.Error:
            pass
        if (os.getenv("GATE_BACKUP_DIR") or "").strip():
            loc = _put_local(payload, name)
        else:
            loc = _put_http(payload, name)
    except Exception as exc:  # noqa: BLE001 — ops path names the failure
        rec = {**st, "ok": False, "error": type(exc).__name__, "plain": str(exc)[:240]}
        return rec
    state = _load_state()
    state["last_ok_at"] = _iso()
    state["last_locator"] = loc
    state["last_root_hash"] = blob.get("root_hash")
    state["last_tree_size"] = blob.get("tree_size")
    _save_state(state)
    return {
        "spec": SPEC,
        "ok": True,
        "locator": loc,
        "tree_size": blob.get("tree_size"),
        "root_hash": blob.get("root_hash"),
        "bytes": len(payload),
        "plain": "Encrypted snapshot written. Decrypt only with GATE_BACKUP_KEY.",
    }
