"""SQLite lock: receipt-tail serialization + ticket consume under two workers."""
from __future__ import annotations

import os
import sys
import tempfile
import threading
import unittest
from collections import Counter
from datetime import datetime, timezone

os.environ.setdefault("GATE_DEV_MODE", "1")
os.environ.setdefault("GATE_SECRET_KEY", "test-secret")
os.environ["GATE_DB_PATH"] = os.path.join(tempfile.gettempdir(), "gate-test-sqlite-lock.db")
os.environ["GATE_SQLITE_BUSY_MS"] = "2000"

import base64

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

_priv = Ed25519PrivateKey.generate()
os.environ["GATE_RECEIPT_PRIVATE_KEY"] = base64.b64encode(
    _priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
).decode("utf-8")
os.environ["GATE_RECEIPT_PUBLIC_KEY"] = base64.b64encode(
    _priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
).decode("utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import db as gate_db  # noqa: E402
import ticket as ticket_mod  # noqa: E402
import app as gate_app  # noqa: E402


class SqliteLockTests(unittest.TestCase):
    def setUp(self):
        path = os.environ["GATE_DB_PATH"]
        for extra in ("", "-wal", "-shm"):
            p = path + extra
            if os.path.exists(p):
                os.remove(p)
        gate_db.init_db()

    def test_connect_sets_busy_and_wal(self):
        h = gate_db.sqlite_health()
        self.assertEqual(h["journal_mode"], "WAL")
        self.assertEqual(h["busy_timeout_ms"], 2000)
        self.assertTrue(h["begin_exclusive_on_receipt_tail"])
        self.assertFalse(h["streaming_wal_replica"])
        conn = gate_db._connect()
        try:
            busy = conn.execute("PRAGMA busy_timeout").fetchone()[0]
            wal = conn.execute("PRAGMA journal_mode").fetchone()[0]
            ck = conn.execute("PRAGMA wal_autocheckpoint").fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(int(busy), 2000)
        self.assertEqual(str(wal).lower(), "wal")
        self.assertEqual(int(ck), 1000)

    def test_concurrent_bind_events_do_not_share_prev(self):
        errors: list[BaseException] = []

        def work(i: int) -> None:
            try:
                gate_db.record_bind_event(
                    fuse_id="fuse_velaru_drill",
                    decision="HALT",
                    job_id=f"pc:LOCK-{i}",
                    hop={"reason": "sqlite_lock_test"},
                )
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        threads = [threading.Thread(target=work, args=(i,)) for i in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        rows = gate_db.list_bind_events_chronological()
        self.assertEqual(len(rows), 8)
        prevs = [r.get("prev_receipt_hash") for r in rows]
        counted = Counter(p for p in prevs if p)
        self.assertTrue(all(v == 1 for v in counted.values()), counted)
        hashes = [r.get("receipt_hash") for r in rows]
        self.assertEqual(len(hashes), len(set(hashes)))

    def test_same_ticket_second_worker_is_replay(self):
        import spend_protocol as spend_protocol_mod

        now = datetime.now(timezone.utc)
        write = spend_protocol_mod.write(job_id="pc:LOCK-TICKET")
        issued = ticket_mod.issue(
            job_id="pc:LOCK-TICKET",
            fuse_id="fuse_velaru_drill",
            event_id="evt-lock",
            receipt_hash="a" * 64,
            redeem_url="http://localhost/v1/pas/bind-ticket/redeem",
            spend_write=write,
        )
        self.assertIsNotNone(issued)
        bearer = issued["bearer"]
        tid = bearer["ticket_id"]
        token = bearer["token"]
        results: list[dict] = []

        def redeem() -> None:
            results.append(
                ticket_mod.redeem(
                    ticket_id=tid,
                    token=token,
                    job_id="pc:LOCK-TICKET",
                    method="POST",
                    path=write["path"],
                    now=now.isoformat(),
                )
            )

        a = threading.Thread(target=redeem)
        b = threading.Thread(target=redeem)
        a.start()
        b.start()
        a.join()
        b.join()
        oks = [r for r in results if r.get("ok")]
        nays = [r for r in results if not r.get("ok")]
        self.assertEqual(len(oks), 1, results)
        self.assertEqual(len(nays), 1, results)
        self.assertIn(nays[0].get("reason"), ("ticket_replay", "job_already_spent"))

    def test_health_exposes_sqlite(self):
        gate_app.GATE_DEV_MODE = True
        gate_app.app.config["TESTING"] = True
        client = gate_app.app.test_client()
        r = client.get("/health")
        self.assertEqual(r.status_code, 200)
        sqlite = r.get_json()["sqlite"]
        self.assertEqual(sqlite["busy_timeout_ms"], 2000)
        self.assertTrue(sqlite["post_fork_connections"])


if __name__ == "__main__":
    unittest.main()
