import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

DB_PATH = os.getenv("GATE_DB_PATH", os.path.join(os.path.dirname(__file__), "gate.db"))

FREE_HOPS_PER_MONTH = int(os.getenv("GATE_FREE_HOPS", "1000"))
PRO_HOPS_PER_MONTH = int(os.getenv("GATE_PRO_HOPS", "1000000"))
# Issuing webhook budget is 2s. 30s busy wait would eat the Stripe timeout.
DEFAULT_BUSY_MS = 2000
WAL_AUTOCHECKPOINT_PAGES = 1000


def sqlite_busy_ms() -> int:
    raw = (os.getenv("GATE_SQLITE_BUSY_MS") or str(DEFAULT_BUSY_MS)).strip()
    try:
        n = int(raw)
    except ValueError:
        n = DEFAULT_BUSY_MS
    return max(50, min(n, 30_000))


def begin_immediate(conn: sqlite3.Connection) -> None:
    """Take the WAL write lock before SELECT-then-INSERT on the receipt tail.

    WAL + BEGIN IMMEDIATE does not block other writers until the first write.
    EXCLUSIVE does, so two workers cannot SELECT the same prev_receipt_hash.
    """
    if conn.in_transaction:
        conn.execute("COMMIT")
    conn.execute("BEGIN EXCLUSIVE")


def _connect():
    db_dir = os.path.dirname(os.path.abspath(DB_PATH))
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    busy_ms = sqlite_busy_ms()
    # isolation_level=None (autocommit) so BEGIN IMMEDIATE is the real lock.
    # Default DEFERRED would let two workers SELECT the same prev_receipt_hash.
    conn = sqlite3.connect(DB_PATH, timeout=busy_ms / 1000.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(f"PRAGMA busy_timeout={busy_ms}")
    conn.execute(f"PRAGMA wal_autocheckpoint={WAL_AUTOCHECKPOINT_PAGES}")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn


def sqlite_health() -> dict:
    """Lock + disk facts. Not a promise the volume cannot fill."""
    busy_ms = sqlite_busy_ms()
    path = os.path.abspath(DB_PATH)
    wal = path + "-wal"
    shm = path + "-shm"
    disk = None
    try:
        usage = os.statvfs(os.path.dirname(path) or ".")
        free = usage.f_bavail * usage.f_frsize
        total = usage.f_blocks * usage.f_frsize
        disk = {
            "free_bytes": free,
            "total_bytes": total,
            "halt_if_free_below_bytes": 32 * 1024 * 1024,
            "tight": free < 32 * 1024 * 1024,
        }
    except OSError:
        disk = None
    wal_bytes = os.path.getsize(wal) if os.path.exists(wal) else 0
    db_bytes = os.path.getsize(path) if os.path.exists(path) else 0
    return {
        "journal_mode": "WAL",
        "busy_timeout_ms": busy_ms,
        "connect_timeout_s": busy_ms / 1000.0,
        "wal_autocheckpoint_pages": WAL_AUTOCHECKPOINT_PAGES,
        "begin_exclusive_on_receipt_tail": True,
        "begin_exclusive_on_ticket_consume": True,
        "post_fork_connections": True,
        "db_bytes": db_bytes,
        "wal_bytes": wal_bytes,
        "shm_exists": os.path.exists(shm),
        "disk": disk,
        "streaming_wal_replica": False,
        "encrypted_daily_backup": True,
        "plain": (
            "Per-request connections. Receipt tail and ticket consume take "
            "BEGIN EXCLUSIVE. Daily encrypted snapshot is not Litestream."
        ),
    }


def init_db():
    with _connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                plan TEXT NOT NULL DEFAULT 'free',
                stripe_customer_id TEXT,
                stripe_subscription_id TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS api_keys (
                id TEXT PRIMARY KEY,
                account_id TEXT NOT NULL,
                key_prefix TEXT NOT NULL,
                key_hash TEXT NOT NULL,
                label TEXT NOT NULL DEFAULT 'default',
                created_at TEXT NOT NULL,
                revoked INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (account_id) REFERENCES accounts(id)
            );
            CREATE TABLE IF NOT EXISTS usage (
                account_id TEXT NOT NULL,
                period TEXT NOT NULL,
                hops INTEGER NOT NULL DEFAULT 0,
                checks INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (account_id, period)
            );
            CREATE TABLE IF NOT EXISTS install_orders (
                id TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                stripe_session_id TEXT UNIQUE,
                amount_cents INTEGER NOT NULL DEFAULT 250000,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS bind_events (
                id TEXT PRIMARY KEY,
                account_id TEXT,
                fuse_id TEXT NOT NULL,
                job_id TEXT,
                decision TEXT NOT NULL,
                acted INTEGER,
                verify_url TEXT,
                hop_json TEXT,
                prev_receipt_hash TEXT,
                receipt_hash TEXT,
                receipt_signature TEXT,
                receipt_public_key_fingerprint TEXT,
                created_at TEXT NOT NULL
            );
            """
        )
        cols = {row[1] for row in conn.execute("PRAGMA table_info(install_orders)").fetchall()}
        if "product" not in cols:
            conn.execute(
                "ALTER TABLE install_orders ADD COLUMN product TEXT NOT NULL DEFAULT 'install_sprint'"
            )

        # bind_events: receipt chain columns (added after the initial bootstrap).
        bind_cols = {row[1] for row in conn.execute("PRAGMA table_info(bind_events)").fetchall()}
        if "prev_receipt_hash" not in bind_cols:
            conn.execute("ALTER TABLE bind_events ADD COLUMN prev_receipt_hash TEXT")
        if "receipt_hash" not in bind_cols:
            conn.execute("ALTER TABLE bind_events ADD COLUMN receipt_hash TEXT")
        if "receipt_signature" not in bind_cols:
            conn.execute("ALTER TABLE bind_events ADD COLUMN receipt_signature TEXT")
        if "receipt_public_key_fingerprint" not in bind_cols:
            conn.execute("ALTER TABLE bind_events ADD COLUMN receipt_public_key_fingerprint TEXT")
        if "charge_id" not in bind_cols:
            conn.execute("ALTER TABLE bind_events ADD COLUMN charge_id TEXT")
        if "receipt_signature_ml_dsa" not in bind_cols:
            conn.execute("ALTER TABLE bind_events ADD COLUMN receipt_signature_ml_dsa TEXT")

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS bind_tickets (
                id TEXT PRIMARY KEY,
                job_id TEXT NOT NULL,
                fuse_id TEXT,
                event_id TEXT,
                receipt_hash TEXT,
                token_hash TEXT NOT NULL,
                not_before TEXT NOT NULL,
                not_after TEXT NOT NULL,
                consumed_at TEXT,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_bind_tickets_job ON bind_tickets(job_id);
            CREATE INDEX IF NOT EXISTS idx_bind_events_job ON bind_events(job_id, created_at);
            CREATE UNIQUE INDEX IF NOT EXISTS idx_bind_events_prev_hash
                ON bind_events(prev_receipt_hash)
                WHERE prev_receipt_hash IS NOT NULL;
            CREATE UNIQUE INDEX IF NOT EXISTS idx_bind_events_receipt_hash
                ON bind_events(receipt_hash)
                WHERE receipt_hash IS NOT NULL;
            CREATE TABLE IF NOT EXISTS gate_chain_lock (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                n INTEGER NOT NULL DEFAULT 0
            );
            INSERT OR IGNORE INTO gate_chain_lock (id, n) VALUES (1, 0);
            CREATE TABLE IF NOT EXISTS officer_attests (
                receipt_hash TEXT PRIMARY KEY,
                officer_key_fingerprint TEXT NOT NULL,
                body_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        try:
            from gate import issuing_dedup as issuing_dedup_mod
        except ImportError:
            import issuing_dedup as issuing_dedup_mod
        issuing_dedup_mod.ensure_schema(conn)
        ticket_cols = {row[1] for row in conn.execute("PRAGMA table_info(bind_tickets)").fetchall()}
        if "spend_fingerprint" not in ticket_cols:
            conn.execute("ALTER TABLE bind_tickets ADD COLUMN spend_fingerprint TEXT")
        if "license_id" not in ticket_cols:
            conn.execute("ALTER TABLE bind_tickets ADD COLUMN license_id TEXT")
        if "counterpart_fingerprint" not in ticket_cols:
            conn.execute("ALTER TABLE bind_tickets ADD COLUMN counterpart_fingerprint TEXT")

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS license_parents (
                license_id TEXT PRIMARY KEY,
                state TEXT NOT NULL,
                charge_id TEXT,
                updated_at TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_bind_tickets_license ON bind_tickets(license_id);
            """
        )
        # account_id binds a license to its owner on first CHARGE. Only the owner can
        # kill (DEAD) or re-charge it; demo/unowned callers can never touch an owned
        # license (closes the unauthenticated kill-switch).
        lp_cols = {row[1] for row in conn.execute("PRAGMA table_info(license_parents)").fetchall()}
        if "account_id" not in lp_cols:
            conn.execute("ALTER TABLE license_parents ADD COLUMN account_id TEXT")

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS settlement_members (
                member_id TEXT PRIMARY KEY,
                state TEXT NOT NULL DEFAULT 'ACTIVE',
                risk_limit_cents INTEGER NOT NULL DEFAULT 0,
                margin_rate_bps INTEGER NOT NULL DEFAULT 500,
                default_fund_weight INTEGER NOT NULL DEFAULT 1,
                posted_collateral_cents INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_settlement_members_state ON settlement_members(state);

            -- Optional: store settlement windows so auditors can refer to finality by id.
            CREATE TABLE IF NOT EXISTS settlement_windows (
                id TEXT PRIMARY KEY,
                state TEXT NOT NULL,
                opened_at TEXT NOT NULL,
                cutoff_at TEXT,
                settled_at TEXT,
                finality_hash TEXT,
                window_duration_minutes INTEGER NOT NULL DEFAULT 60,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_settlement_windows_opened_at ON settlement_windows(opened_at);

            CREATE TABLE IF NOT EXISTS settlement_net_positions (
                window_id TEXT NOT NULL,
                member_id TEXT NOT NULL,
                asset_class TEXT NOT NULL,
                gross_pay_cents INTEGER NOT NULL DEFAULT 0,
                gross_receive_cents INTEGER NOT NULL DEFAULT 0,
                net_cents INTEGER NOT NULL DEFAULT 0,
                obligation_count INTEGER NOT NULL DEFAULT 0,
                settled INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (window_id, member_id, asset_class),
                FOREIGN KEY (window_id) REFERENCES settlement_windows(id)
            );

            CREATE TABLE IF NOT EXISTS settlement_waterfall_steps (
                window_id TEXT NOT NULL,
                layer INTEGER NOT NULL,
                source TEXT NOT NULL,
                available_cents INTEGER NOT NULL DEFAULT 0,
                consumed_cents INTEGER NOT NULL DEFAULT 0,
                remaining_loss_cents INTEGER NOT NULL DEFAULT 0,
                allocations_json TEXT,
                PRIMARY KEY (window_id, layer, source),
                FOREIGN KEY (window_id) REFERENCES settlement_windows(id)
            );

            -- Idempotency keys: prevents duplicate checkout submissions
            -- (common with retries / double-click / flaky network).
            CREATE TABLE IF NOT EXISTS idempotency_keys (
                scope TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                request_fingerprint TEXT NOT NULL,
                redirect_url TEXT,
                install_order_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (scope, idempotency_key)
            );
            CREATE INDEX IF NOT EXISTS idx_idempotency_scope_key ON idempotency_keys(scope, idempotency_key);
            CREATE TABLE IF NOT EXISTS page_visits (
                day TEXT NOT NULL,
                path TEXT NOT NULL,
                referrer TEXT NOT NULL,
                kind TEXT NOT NULL,
                src TEXT NOT NULL DEFAULT '',
                hits INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (day, path, referrer, kind, src)
            );
            """
        )

        visit_cols = {row[1] for row in conn.execute("PRAGMA table_info(page_visits)").fetchall()}
        if visit_cols and "src" not in visit_cols:
            conn.execute("ALTER TABLE page_visits RENAME TO page_visits_old")
            conn.execute(
                """CREATE TABLE page_visits (
                    day TEXT NOT NULL,
                    path TEXT NOT NULL,
                    referrer TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    src TEXT NOT NULL DEFAULT '',
                    hits INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (day, path, referrer, kind, src)
                )"""
            )
            conn.execute(
                """INSERT INTO page_visits (day, path, referrer, kind, src, hits)
                   SELECT day, path, referrer, kind, '', hits FROM page_visits_old"""
            )
            conn.execute("DROP TABLE page_visits_old")

        # Seed a default member so the public registry is never empty.
        row = conn.execute("SELECT COUNT(*) AS n FROM settlement_members").fetchone()
        if row and row["n"] == 0:
            conn.execute(
                """
                INSERT INTO settlement_members (
                    member_id, state, risk_limit_cents, margin_rate_bps,
                    default_fund_weight, posted_collateral_cents, created_at, updated_at
                ) VALUES (?, 'ACTIVE', ?, ?, ?, ?, ?, ?)
                """,
                (
                    "gate",
                    0,
                    500,
                    1,
                    0,
                    utc_now(),
                    utc_now(),
                ),
            )


@contextmanager
def db():
    conn = _connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def current_period():
    return datetime.now(timezone.utc).strftime("%Y-%m")


def create_account(email: str, password_hash: str) -> str:
    account_id = str(uuid.uuid4())
    with db() as conn:
        conn.execute(
            "INSERT INTO accounts (id, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (account_id, email.lower().strip(), password_hash, utc_now()),
        )
    return account_id


def get_account_by_email(email: str):
    with db() as conn:
        return conn.execute(
            "SELECT * FROM accounts WHERE email = ?", (email.lower().strip(),)
        ).fetchone()


def get_account(account_id: str):
    with db() as conn:
        return conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()


def create_api_key(account_id: str, key_hash: str, key_prefix: str, label: str = "default") -> str:
    key_id = str(uuid.uuid4())
    with db() as conn:
        conn.execute(
            """INSERT INTO api_keys (id, account_id, key_prefix, key_hash, label, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (key_id, account_id, key_prefix, key_hash, label, utc_now()),
        )
    return key_id


def get_api_key_by_hash(key_hash: str):
    with db() as conn:
        row = conn.execute(
            """SELECT k.*, a.plan, a.email, a.id AS account_id
               FROM api_keys k JOIN accounts a ON a.id = k.account_id
               WHERE k.key_hash = ? AND k.revoked = 0""",
            (key_hash,),
        ).fetchone()
        return row


def list_api_keys(account_id: str):
    with db() as conn:
        return conn.execute(
            "SELECT id, key_prefix, label, created_at FROM api_keys WHERE account_id = ? AND revoked = 0",
            (account_id,),
        ).fetchall()


def hop_limit(plan: str) -> int:
    return PRO_HOPS_PER_MONTH if plan == "pro" else FREE_HOPS_PER_MONTH


def increment_usage(account_id: str, field: str = "hops") -> dict:
    period = current_period()
    with db() as conn:
        conn.execute(
            f"""INSERT INTO usage (account_id, period, {field}, checks)
                VALUES (?, ?, 1, 0)
                ON CONFLICT(account_id, period) DO UPDATE SET {field} = {field} + 1""",
            (account_id, period),
        )
        row = conn.execute(
            "SELECT hops, checks FROM usage WHERE account_id = ? AND period = ?",
            (account_id, period),
        ).fetchone()
    return {"period": period, "hops": row["hops"], "checks": row["checks"]}


def get_usage(account_id: str):
    period = current_period()
    with db() as conn:
        row = conn.execute(
            "SELECT hops, checks FROM usage WHERE account_id = ? AND period = ?",
            (account_id, period),
        ).fetchone()
    if not row:
        return {"period": period, "hops": 0, "checks": 0}
    return {"period": period, "hops": row["hops"], "checks": row["checks"]}


def set_plan(account_id: str, plan: str, stripe_customer_id=None, stripe_subscription_id=None):
    with db() as conn:
        conn.execute(
            """UPDATE accounts SET plan = ?, stripe_customer_id = COALESCE(?, stripe_customer_id),
               stripe_subscription_id = COALESCE(?, stripe_subscription_id) WHERE id = ?""",
            (plan, stripe_customer_id, stripe_subscription_id, account_id),
        )


INSTALL_SLOTS = int(os.getenv("GATE_INSTALL_SLOTS", "2"))


def install_slots_remaining() -> int:
    period = current_period()
    with db() as conn:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(install_orders)").fetchall()}
        if "product" in cols:
            row = conn.execute(
                """SELECT COUNT(*) AS n FROM install_orders
                   WHERE status = 'paid' AND product = 'install_sprint' AND created_at LIKE ?""",
                (f"{period}%",),
            ).fetchone()
        else:
            row = conn.execute(
                """SELECT COUNT(*) AS n FROM install_orders
                   WHERE status = 'paid' AND created_at LIKE ?""",
                (f"{period}%",),
            ).fetchone()
    booked = row["n"] if row else 0
    return max(0, INSTALL_SLOTS - booked)


def create_install_order(
    email: str, stripe_session_id: str, amount_cents: int = 250000, product: str = "install_sprint"
) -> str:
    order_id = str(uuid.uuid4())
    with db() as conn:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(install_orders)").fetchall()}
        if "product" in cols:
            conn.execute(
                """INSERT INTO install_orders (id, email, stripe_session_id, amount_cents, status, created_at, product)
                   VALUES (?, ?, ?, ?, 'pending', ?, ?)""",
                (order_id, email.lower().strip(), stripe_session_id, amount_cents, utc_now(), product),
            )
        else:
            conn.execute(
                """INSERT INTO install_orders (id, email, stripe_session_id, amount_cents, status, created_at)
                   VALUES (?, ?, ?, ?, 'pending', ?)""",
                (order_id, email.lower().strip(), stripe_session_id, amount_cents, utc_now()),
            )
    return order_id


def record_bind_event(
    *,
    fuse_id: str,
    decision: str,
    job_id: str | None = None,
    account_id: str | None = None,
    acted: bool | None = None,
    verify_url: str | None = None,
    hop: dict | None = None,
    charge_id: str | None = None,
    event_id: str | None = None,
) -> str:
    import json

    event_id = event_id or str(uuid.uuid4())

    try:
        from gate import receipt as receipt_mod
    except ImportError:
        import receipt as receipt_mod

    try:
        from gate import clock as clock_mod
    except ImportError:
        import clock as clock_mod

    hop = hop if isinstance(hop, dict) else {}
    # Hash Merkle off-lock so issue_receipt does not open a second SQLite
    # connection while this worker holds BEGIN EXCLUSIVE.
    hop["decision_sign"] = receipt_mod.bind_decision_sign(hop)

    last_err: sqlite3.IntegrityError | None = None
    for _attempt in range(16):
        with db() as conn:
            # Append-only chain: the previous receipt_hash becomes the pointer.
            begin_immediate(conn)
            # First write under EXCLUSIVE so WAL actually serializes (SELECT is not enough).
            conn.execute("UPDATE gate_chain_lock SET n = n + 1 WHERE id = 1")
            prev = conn.execute(
                "SELECT receipt_hash FROM bind_events ORDER BY rowid DESC LIMIT 1"
            ).fetchone()
            prev_receipt_hash = prev["receipt_hash"] if prev and prev["receipt_hash"] else None
            created_at = utc_now()
            hop = clock_mod.attach(
                hop, started_at=created_at, decision=decision, acted=acted
            )

            receipt_issue = receipt_mod.issue_receipt(
                event_id=event_id,
                fuse_id=fuse_id,
                job_id=job_id,
                decision=decision,
                acted=acted,
                verify_url=verify_url,
                created_at=created_at,
                hop=hop,
                prev_receipt_hash=prev_receipt_hash,
            )
            if receipt_issue.get("unsigned_halt"):
                raise RuntimeError(
                    "receipt_unsigned_halt: GATE_RECEIPT_PRIVATE_KEY required outside GATE_DEV_MODE"
                )

            try:
                conn.execute(
                    """INSERT INTO bind_events
                       (id, account_id, fuse_id, job_id, decision, acted, verify_url, hop_json,
                        prev_receipt_hash, receipt_hash, receipt_signature, receipt_public_key_fingerprint,
                        created_at, charge_id, receipt_signature_ml_dsa)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        event_id,
                        account_id,
                        fuse_id,
                        job_id,
                        decision,
                        None if acted is None else (1 if acted else 0),
                        verify_url,
                        json.dumps(hop) if hop is not None else None,
                        prev_receipt_hash,
                        receipt_issue.get("receipt_hash"),
                        receipt_issue.get("receipt_signature"),
                        receipt_issue.get("receipt_public_key_fingerprint"),
                        created_at,
                        charge_id,
                        receipt_issue.get("receipt_signature_ml_dsa"),
                    ),
                )
            except sqlite3.IntegrityError as exc:
                last_err = exc
                conn.execute("ROLLBACK")
                continue
            conn.commit()
            return event_id
    raise last_err or sqlite3.IntegrityError("bind_events chain insert failed")


def list_bind_events(account_id: str | None, limit: int = 50) -> list:
    import json

    with db() as conn:
        if account_id:
            rows = conn.execute(
                """SELECT * FROM bind_events WHERE account_id = ?
                   ORDER BY created_at DESC LIMIT ?""",
                (account_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """SELECT * FROM bind_events WHERE account_id IS NULL
                   ORDER BY created_at DESC LIMIT ?""",
                (limit,),
            ).fetchall()
    out = []
    for r in rows:
        item = dict(r)
        if item.get("hop_json"):
            try:
                item["hop"] = json.loads(item["hop_json"])
            except ValueError:
                item["hop"] = None
        item.pop("hop_json", None)
        if item.get("acted") is not None:
            item["acted"] = bool(item["acted"])
        out.append(item)
    return out


def list_bind_events_chronological(limit: int = 10000) -> list:
    """All bind events with receipt hashes, oldest first (Merkle evidence log order)."""
    import json

    with db() as conn:
        rows = conn.execute(
            """SELECT * FROM bind_events
               WHERE receipt_hash IS NOT NULL
               ORDER BY created_at ASC, id ASC
               LIMIT ?""",
            (limit,),
        ).fetchall()
    out = []
    for r in rows:
        item = dict(r)
        if item.get("hop_json"):
            try:
                item["hop"] = json.loads(item["hop_json"])
            except ValueError:
                item["hop"] = None
        item.pop("hop_json", None)
        if item.get("acted") is not None:
            item["acted"] = bool(item["acted"])
        out.append(item)
    return out


def _ensure_clearance_stamps(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS clearance_stamps (
            evaluation_id TEXT PRIMARY KEY,
            receipt_hash TEXT NOT NULL,
            upstream_id TEXT,
            created_at TEXT NOT NULL
        )
        """
    )


def record_clearance_stamp(
    *,
    evaluation_id: str,
    receipt_hash: str,
    upstream_id: str = "",
    created_at: str,
) -> None:
    eid = (evaluation_id or "").strip()
    leaf = (receipt_hash or "").strip().lower()
    if not eid or not leaf:
        return
    with db() as conn:
        _ensure_clearance_stamps(conn)
        conn.execute(
            """
            INSERT INTO clearance_stamps (evaluation_id, receipt_hash, upstream_id, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(evaluation_id) DO NOTHING
            """,
            (eid, leaf, (upstream_id or "").strip() or None, created_at),
        )


def list_clearance_stamps(limit: int = 1_000_000) -> list:
    """Rows shaped for the evidence log: id, receipt_hash, created_at."""
    with db() as conn:
        _ensure_clearance_stamps(conn)
        rows = conn.execute(
            """
            SELECT evaluation_id AS id, receipt_hash, created_at
            FROM clearance_stamps
            ORDER BY created_at ASC, evaluation_id ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def with_clearance_stamps(rows: list) -> list:
    """Bind rows plus clearance stamps, still ordered by the evidence log."""
    return list(rows) + list_clearance_stamps()


def latest_bind_event_for_job(job_id: str) -> dict | None:
    jid = (job_id or "").strip()
    if not jid:
        return None
    with db() as conn:
        row = conn.execute(
            """SELECT * FROM bind_events WHERE job_id = ?
               ORDER BY created_at DESC, id DESC LIMIT 1""",
            (jid,),
        ).fetchone()
    if not row:
        return None
    item = dict(row)
    if item.get("acted") is not None:
        item["acted"] = bool(item["acted"])
    return item


def latest_bind_event_any() -> dict | None:
    import json

    with db() as conn:
        row = conn.execute(
            "SELECT * FROM bind_events ORDER BY created_at DESC, id DESC LIMIT 1"
        ).fetchone()
    if not row:
        return None
    item = dict(row)
    if item.get("hop_json"):
        try:
            item["hop"] = json.loads(item["hop_json"])
        except ValueError:
            item["hop"] = None
    item.pop("hop_json", None)
    if item.get("acted") is not None:
        item["acted"] = bool(item["acted"])
    return item


def list_license_parents(limit: int = 50) -> list:
    cap = max(1, min(int(limit or 50), 200))
    with db() as conn:
        rows = conn.execute(
            """SELECT license_id, state, charge_id, updated_at, created_at
               FROM license_parents
               ORDER BY updated_at DESC LIMIT ?""",
            (cap,),
        ).fetchall()
    return [dict(r) for r in rows]


def _ensure_bypass_canaries(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS bypass_canaries (
            id TEXT PRIMARY KEY,
            write_path TEXT NOT NULL,
            job_id TEXT,
            reporter TEXT NOT NULL,
            note TEXT,
            license_id TEXT,
            bypass_suspected INTEGER NOT NULL DEFAULT 0,
            killed_parent INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )


def record_bypass_canary(
    *,
    write_path: str,
    job_id: str | None,
    reporter: str,
    note: str = "",
    license_id: str | None = None,
    bypass_suspected: bool = False,
    killed_parent: bool = False,
) -> dict:
    cid = str(uuid.uuid4())
    ts = utc_now()
    with db() as conn:
        _ensure_bypass_canaries(conn)
        conn.execute(
            """INSERT INTO bypass_canaries
               (id, write_path, job_id, reporter, note, license_id,
                bypass_suspected, killed_parent, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                cid,
                (write_path or "").strip(),
                (job_id or "").strip() or None,
                (reporter or "").strip(),
                (note or "").strip(),
                (license_id or "").strip() or None,
                1 if bypass_suspected else 0,
                1 if killed_parent else 0,
                ts,
            ),
        )
    return {
        "id": cid,
        "write_path": write_path,
        "job_id": job_id,
        "reporter": reporter,
        "note": note,
        "license_id": license_id,
        "bypass_suspected": bool(bypass_suspected),
        "killed_parent": bool(killed_parent),
        "created_at": ts,
    }


def list_bypass_canaries(limit: int = 25) -> list:
    cap = max(1, min(int(limit or 25), 200))
    with db() as conn:
        _ensure_bypass_canaries(conn)
        rows = conn.execute(
            """SELECT * FROM bypass_canaries
               ORDER BY created_at DESC LIMIT ?""",
            (cap,),
        ).fetchall()
    out = []
    for r in rows:
        item = dict(r)
        item["bypass_suspected"] = bool(item.get("bypass_suspected"))
        item["killed_parent"] = bool(item.get("killed_parent"))
        out.append(item)
    return out


def insert_bind_ticket(
    *,
    ticket_id: str,
    job_id: str,
    fuse_id: str | None,
    event_id: str | None,
    receipt_hash: str | None,
    token_hash: str,
    not_before: str,
    not_after: str,
    spend_fingerprint: str | None = None,
    license_id: str | None = None,
    counterpart_fingerprint: str | None = None,
) -> None:
    with db() as conn:
        conn.execute(
            """INSERT INTO bind_tickets
               (id, job_id, fuse_id, event_id, receipt_hash, token_hash,
                not_before, not_after, spend_fingerprint, license_id,
                counterpart_fingerprint, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                ticket_id,
                job_id,
                fuse_id,
                event_id,
                receipt_hash,
                token_hash,
                not_before,
                not_after,
                spend_fingerprint,
                license_id,
                counterpart_fingerprint,
                utc_now(),
            ),
        )


def get_bind_ticket(ticket_id: str) -> dict | None:
    tid = (ticket_id or "").strip()
    if not tid:
        return None
    with db() as conn:
        row = conn.execute("SELECT * FROM bind_tickets WHERE id = ?", (tid,)).fetchone()
    return dict(row) if row else None


def consume_bind_ticket(
    *,
    ticket_id: str,
    token_hash: str,
    job_id: str,
    now: str,
    spend_fingerprint: str | None = None,
    counterpart_fingerprint: str | None = None,
) -> dict:
    with db() as conn:
        # Serialize spend races: one job_id, one consumed ticket, ever.
        begin_immediate(conn)
        row = conn.execute("SELECT * FROM bind_tickets WHERE id = ?", (ticket_id,)).fetchone()
        if not row:
            return {"ok": False, "reason": "ticket_not_found"}
        if row["token_hash"] != token_hash:
            return {"ok": False, "reason": "ticket_token_mismatch"}
        if row["job_id"] != job_id:
            return {"ok": False, "reason": "ticket_job_mismatch"}
        # Job-level exclusivity — a second ticket for the same job must not allow_bind.
        prior = conn.execute(
            """SELECT id FROM bind_tickets
               WHERE job_id = ? AND consumed_at IS NOT NULL AND id != ?
               LIMIT 1""",
            (job_id, ticket_id),
        ).fetchone()
        if prior:
            return {"ok": False, "reason": "job_already_spent", "prior_ticket_id": prior["id"]}
        issued_fp = ""
        try:
            issued_fp = (row["spend_fingerprint"] or "").strip()
        except (IndexError, KeyError):
            issued_fp = ""
        presented_fp = (spend_fingerprint or "").strip()
        if issued_fp:
            if not presented_fp:
                return {"ok": False, "reason": "ticket_spend_mismatch"}
            if issued_fp.lower() != presented_fp.lower():
                return {"ok": False, "reason": "ticket_spend_mismatch"}
        issued_cp = ""
        try:
            issued_cp = (row["counterpart_fingerprint"] or "").strip()
        except (IndexError, KeyError):
            issued_cp = ""
        presented_cp = (counterpart_fingerprint or "").strip()
        if issued_cp:
            if not presented_cp:
                return {"ok": False, "reason": "counterpart_mismatch"}
            if issued_cp.lower() != presented_cp.lower():
                return {"ok": False, "reason": "counterpart_mismatch"}
        if row["consumed_at"]:
            return {"ok": False, "reason": "ticket_replay"}
        if row["not_after"] < now:
            return {"ok": False, "reason": "ticket_expired"}
        if row["not_before"] > now:
            return {"ok": False, "reason": "ticket_not_yet_valid"}
        cur = conn.execute(
            """UPDATE bind_tickets SET consumed_at = ?
               WHERE id = ? AND consumed_at IS NULL AND token_hash = ?
                 AND not_after >= ? AND not_before <= ?""",
            (now, ticket_id, token_hash, now, now),
        )
        if cur.rowcount != 1:
            return {"ok": False, "reason": "ticket_replay"}
    return {"ok": True}


def get_license_parent(license_id: str) -> dict | None:
    lid = (license_id or "").strip()
    if not lid:
        return None
    with db() as conn:
        row = conn.execute(
            "SELECT * FROM license_parents WHERE license_id = ?", (lid,)
        ).fetchone()
    return dict(row) if row else None


def upsert_license_parent(
    *, license_id: str, state: str, charge_id: str | None = None, account_id: str | None = None
) -> None:
    lid = (license_id or "").strip()
    st = (state or "").strip().upper()
    if not lid or st not in {"UNSIGNED", "LIVE", "DEAD"}:
        raise ValueError("license parent requires license_id and UNSIGNED|LIVE|DEAD")
    now = utc_now()
    owner = (account_id or "").strip() or None
    with db() as conn:
        # Owner is sticky: once set it is preserved on later state changes. COALESCE
        # keeps the existing owner unless this call supplies one (first CHARGE binds it).
        conn.execute(
            """INSERT INTO license_parents (license_id, state, charge_id, account_id, updated_at, created_at)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(license_id) DO UPDATE SET
                 state = excluded.state,
                 charge_id = excluded.charge_id,
                 account_id = COALESCE(license_parents.account_id, excluded.account_id),
                 updated_at = excluded.updated_at""",
            (lid, st, charge_id, owner, now, now),
        )


def count_unconsumed_tickets_for_license(license_id: str) -> int:
    lid = (license_id or "").strip()
    if not lid:
        return 0
    with db() as conn:
        row = conn.execute(
            """SELECT COUNT(*) AS n FROM bind_tickets
               WHERE license_id = ? AND consumed_at IS NULL""",
            (lid,),
        ).fetchone()
    return int(row["n"] if row else 0)


def list_restraint_events(limit: int = 200) -> list:
    """Production HALT/BLOCK only. Metered account, not demo, no hop body in the query result beyond reason extraction."""
    import json

    cap = max(1, min(int(limit or 200), 500))
    with db() as conn:
        rows = conn.execute(
            """SELECT * FROM bind_events
               WHERE account_id IS NOT NULL
                 AND UPPER(decision) IN ('HALT', 'BLOCK')
                 AND (acted IS NULL OR acted = 0)
               ORDER BY created_at DESC, id DESC
               LIMIT ?""",
            (cap,),
        ).fetchall()
    out = []
    for r in rows:
        item = dict(r)
        if item.get("hop_json"):
            try:
                item["hop"] = json.loads(item["hop_json"])
            except ValueError:
                item["hop"] = None
        item.pop("hop_json", None)
        if item.get("acted") is not None:
            item["acted"] = bool(item["acted"])
        out.append(item)
    return out


def consumed_spend_job_ids() -> list[str]:
    with db() as conn:
        rows = conn.execute(
            """SELECT DISTINCT job_id FROM bind_tickets
               WHERE consumed_at IS NOT NULL AND job_id IS NOT NULL
               ORDER BY job_id ASC"""
        ).fetchall()
    return [r["job_id"] for r in rows]


def unconsumed_tickets_for_job(job_id: str) -> list[dict]:
    """IN_FLIGHT probe: issued tickets for job_id that have not been redeemed.

    A Never issued while these exist still means 'no redeemed leaf' — but the
    write is liminal (cancellable via expiry), not ABSENT.
    """
    jid = (job_id or "").strip()
    if not jid:
        return []
    with db() as conn:
        rows = conn.execute(
            """SELECT id, job_id, not_before, not_after, created_at, consumed_at
               FROM bind_tickets
               WHERE job_id = ? AND consumed_at IS NULL
               ORDER BY created_at ASC""",
            (jid,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_bind_event(event_id: str) -> dict | None:
    import json

    with db() as conn:
        row = conn.execute(
            "SELECT * FROM bind_events WHERE id = ?",
            (event_id,),
        ).fetchone()
    if not row:
        return None
    item = dict(row)
    if item.get("hop_json"):
        try:
            item["hop"] = json.loads(item["hop_json"])
        except ValueError:
            item["hop"] = None
    item.pop("hop_json", None)
    if item.get("acted") is not None:
        item["acted"] = bool(item["acted"])
    return item


def mark_install_paid(stripe_session_id: str):
    with db() as conn:
        conn.execute(
            "UPDATE install_orders SET status = 'paid' WHERE stripe_session_id = ?",
            (stripe_session_id,),
        )
    # Close checkout → delivery ledger loop (not production claim).
    ensure_weld_order_from_session(stripe_session_id)


_PREFINALITY_EXTRA_COLUMNS = (
    ("amount", "REAL"),
    ("currency", "TEXT"),
    ("counterparty", "TEXT"),
    ("authorization_id", "TEXT"),
    ("card_id", "TEXT"),
    ("merchant_category", "TEXT"),
    ("event_id", "TEXT"),
    ("mandate_json", "TEXT"),
    ("demo", "INTEGER NOT NULL DEFAULT 0"),
)


def _ensure_prefinality_table(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS prefinality_evaluations (
            id TEXT PRIMARY KEY,
            account_id TEXT,
            rail TEXT NOT NULL,
            decision TEXT NOT NULL,
            fingerprint TEXT NOT NULL,
            agent_id TEXT,
            signals_json TEXT,
            receipt_jwt TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    # Evidence-grade record: migrate older tables to carry amount/auth-id/mandate so a
    # decision can be reconstructed and a rolling spend window can be summed.
    have = {row["name"] for row in conn.execute("PRAGMA table_info(prefinality_evaluations)")}
    for name, decl in _PREFINALITY_EXTRA_COLUMNS:
        if name not in have:
            conn.execute(f"ALTER TABLE prefinality_evaluations ADD COLUMN {name} {decl}")
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_prefinality_created ON prefinality_evaluations(created_at DESC)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_prefinality_agent ON prefinality_evaluations(agent_id, created_at DESC)"
    )
    # Dedupe Stripe webhook retries of the same authorization (many NULLs allowed).
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_prefinality_auth "
        "ON prefinality_evaluations(authorization_id) WHERE authorization_id IS NOT NULL"
    )


def record_prefinality_evaluation(
    *,
    evaluation_id: str,
    account_id: str | None,
    rail: str,
    decision: str,
    fingerprint: str,
    agent_id: str | None,
    signals: list,
    receipt_jwt: str | None,
    created_at: str,
    amount: float | None = None,
    currency: str | None = None,
    counterparty: str | None = None,
    authorization_id: str | None = None,
    card_id: str | None = None,
    merchant_category: str | None = None,
    event_id: str | None = None,
    mandate: dict | None = None,
    demo: bool = False,
) -> None:
    import json

    with db() as conn:
        _ensure_prefinality_table(conn)
        # INSERT OR IGNORE so a Stripe retry of the same authorization_id neither
        # duplicates the row nor inflates the rolling spend sum.
        conn.execute(
            """INSERT OR IGNORE INTO prefinality_evaluations
               (id, account_id, rail, decision, fingerprint, agent_id, signals_json,
                receipt_jwt, created_at, amount, currency, counterparty, authorization_id,
                card_id, merchant_category, event_id, mandate_json, demo)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                evaluation_id,
                account_id,
                rail,
                decision.upper(),
                fingerprint,
                agent_id,
                json.dumps(signals or []),
                receipt_jwt,
                created_at,
                amount,
                currency,
                counterparty,
                authorization_id,
                card_id,
                merchant_category,
                event_id,
                json.dumps(mandate or {}) if mandate is not None else None,
                1 if demo else 0,
            ),
        )


def approved_amount_in_window(
    *,
    agent_id: str,
    rail: str,
    since: str,
    exclude_authorization_id: str | None = None,
    currency: str | None = None,
) -> float:
    """Sum of GO decision amounts for an agent on a rail since `since` (ISO ts).

    Used for the rolling Issuing/OCT daily cap. Excludes the current authorization
    so a Stripe retry recomputes the same window total. Same-currency only —
    merchant_amount in another book is not in this sum."""
    aid = (agent_id or "").strip()
    if not aid:
        return 0.0
    ccy = (currency or "").strip().upper()
    with db() as conn:
        _ensure_prefinality_table(conn)
        sql = """SELECT authorization_id, amount, currency FROM prefinality_evaluations
                   WHERE agent_id = ? AND rail = ? AND decision = 'GO'
                     AND amount IS NOT NULL AND created_at >= ?"""
        args: list = [aid, rail, since]
        if exclude_authorization_id:
            sql += " AND (authorization_id IS NULL OR authorization_id != ?)"
            args.append(exclude_authorization_id)
        if ccy:
            sql += " AND UPPER(COALESCE(currency, 'USD')) = ?"
            args.append(ccy)
        rows = conn.execute(sql, args).fetchall()
    total = 0.0
    try:
        from gate import issuing_settle as issuing_settle_mod
    except ImportError:
        try:
            import issuing_settle as issuing_settle_mod
        except ImportError:
            issuing_settle_mod = None
    for row in rows:
        amt = float(row["amount"] or 0)
        auth_id = str(row["authorization_id"] or "")
        if issuing_settle_mod and auth_id:
            adj = issuing_settle_mod.adjustment(auth_id)
            if adj == -1.0:
                continue
            if adj:
                amt = adj if adj > 0 else max(0.0, amt + adj)
        total += max(0.0, amt)
    return total


def _ensure_x402_payments_table(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS x402_settled_payments (
            nonce TEXT PRIMARY KEY,
            resource TEXT,
            amount TEXT,
            settled INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )


def reserve_x402_payment(*, nonce: str, resource: str = "", amount: str = "") -> bool:
    """Atomically claim a payment-payload nonce before settling.

    Returns True if newly reserved, False if it was already seen (replay). The
    PRIMARY KEY makes this race-safe across concurrent requests."""
    key = (nonce or "").strip()
    if not key:
        return True
    with db() as conn:
        _ensure_x402_payments_table(conn)
        try:
            conn.execute(
                "INSERT INTO x402_settled_payments (nonce, resource, amount, created_at) "
                "VALUES (?, ?, ?, ?)",
                (key, resource or "", amount or "", utc_now()),
            )
            return True
        except sqlite3.IntegrityError:
            return False


def mark_x402_settled(nonce: str) -> None:
    key = (nonce or "").strip()
    if not key:
        return
    with db() as conn:
        _ensure_x402_payments_table(conn)
        conn.execute(
            "UPDATE x402_settled_payments SET settled = 1 WHERE nonce = ?", (key,)
        )


def release_x402_payment(nonce: str) -> None:
    """Release a reservation that never settled, so a genuine retry can proceed."""
    key = (nonce or "").strip()
    if not key:
        return
    with db() as conn:
        _ensure_x402_payments_table(conn)
        conn.execute(
            "DELETE FROM x402_settled_payments WHERE nonce = ? AND settled = 0", (key,)
        )


def _ensure_consumed_receipts_table(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS consumed_receipts (
            jti TEXT PRIMARY KEY,
            rail TEXT,
            fingerprint TEXT,
            used_at TEXT NOT NULL
        )
        """
    )


def consume_receipt(*, jti: str, rail: str = "", fingerprint: str = "") -> bool:
    """Single-use gate: claim a receipt's jti the first time it actions a live rail.

    Returns True if newly consumed, False if the receipt was already used (replay)."""
    key = (jti or "").strip()
    if not key:
        return False
    with db() as conn:
        _ensure_consumed_receipts_table(conn)
        try:
            conn.execute(
                "INSERT INTO consumed_receipts (jti, rail, fingerprint, used_at) "
                "VALUES (?, ?, ?, ?)",
                (key, rail or "", fingerprint or "", utc_now()),
            )
            return True
        except sqlite3.IntegrityError:
            return False


def get_prefinality_evaluation_by_authorization(authorization_id: str) -> dict | None:
    """One stored decision for a Stripe authorization id. No card numbers."""
    import json

    aid = (authorization_id or "").strip()
    if not aid:
        return None
    with db() as conn:
        _ensure_prefinality_table(conn)
        row = conn.execute(
            "SELECT * FROM prefinality_evaluations WHERE authorization_id = ?",
            (aid,),
        ).fetchone()
    if not row:
        return None
    item = dict(row)
    if item.get("signals_json"):
        try:
            item["signals"] = json.loads(item["signals_json"])
        except ValueError:
            item["signals"] = []
    item.pop("signals_json", None)
    return item


def get_prefinality_evaluation(evaluation_id: str) -> dict | None:
    import json

    eid = (evaluation_id or "").strip()
    if not eid:
        return None
    with db() as conn:
        _ensure_prefinality_table(conn)
        row = conn.execute(
            "SELECT * FROM prefinality_evaluations WHERE id = ?", (eid,)
        ).fetchone()
    if not row:
        return None
    item = dict(row)
    if item.get("signals_json"):
        try:
            item["signals"] = json.loads(item["signals_json"])
        except ValueError:
            item["signals"] = []
    item.pop("signals_json", None)
    return item


def _ensure_charge_authority_table(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS charge_authority_used (
            charge_id TEXT PRIMARY KEY,
            purpose TEXT NOT NULL,
            subject TEXT,
            consumed_at TEXT NOT NULL
        )
        """
    )


def charge_authority_consumed(charge_id: str) -> bool:
    cid = (charge_id or "").strip()
    if not cid:
        return False
    with db() as conn:
        _ensure_charge_authority_table(conn)
        row = conn.execute(
            "SELECT 1 FROM charge_authority_used WHERE charge_id = ?", (cid,)
        ).fetchone()
    return bool(row)


def consume_charge_authority(*, charge_id: str, purpose: str, subject: str = "") -> None:
    cid = (charge_id or "").strip()
    if not cid:
        raise ValueError("charge_id required")
    with db() as conn:
        _ensure_charge_authority_table(conn)
        conn.execute(
            """INSERT INTO charge_authority_used (charge_id, purpose, subject, consumed_at)
               VALUES (?, ?, ?, ?)""",
            (cid, (purpose or "").strip()[:64], (subject or "").strip()[:128], utc_now()),
        )


def _ensure_cleared_flow_table(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS cleared_flow_ledger (
            id TEXT PRIMARY KEY,
            weld_order_id TEXT,
            install_session_id TEXT,
            cleared_cents INTEGER NOT NULL,
            hop_count INTEGER NOT NULL DEFAULT 0,
            note TEXT,
            created_at TEXT NOT NULL
        )
        """
    )


def _ensure_weld_orders_table(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS weld_orders (
            id TEXT PRIMARY KEY,
            install_order_id TEXT,
            stripe_session_id TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL,
            write_kind TEXT,
            amount_cents INTEGER NOT NULL,
            status TEXT NOT NULL,
            their_production INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )


def ensure_weld_order_from_session(stripe_session_id: str) -> dict | None:
    """Link a paid install/operator checkout to a weld_orders delivery row."""
    sid = (stripe_session_id or "").strip()
    if not sid:
        return None
    order = get_install_order_by_session(sid)
    if not order:
        return None
    order = dict(order)
    if (order.get("status") or "") != "paid":
        return None
    with db() as conn:
        _ensure_weld_orders_table(conn)
        existing = conn.execute(
            "SELECT * FROM weld_orders WHERE stripe_session_id = ?", (sid,)
        ).fetchone()
        if existing:
            return dict(existing)
        wid = str(uuid.uuid4())
        conn.execute(
            """INSERT INTO weld_orders
               (id, install_order_id, stripe_session_id, email, write_kind, amount_cents,
                status, their_production, created_at)
               VALUES (?, ?, ?, ?, ?, ?, 'paid_delivery', 0, ?)""",
            (
                wid,
                order["id"],
                sid,
                order["email"],
                None,
                int(order["amount_cents"] or 0),
                utc_now(),
            ),
        )
        row = conn.execute("SELECT * FROM weld_orders WHERE id = ?", (wid,)).fetchone()
    return dict(row) if row else None


def record_cleared_flow(
    *,
    cleared_cents: int,
    hop_count: int = 0,
    weld_order_id: str | None = None,
    install_session_id: str | None = None,
    note: str = "",
) -> dict:
    cents = int(cleared_cents or 0)
    hops = max(0, int(hop_count or 0))
    if cents < 0:
        raise ValueError("cleared_cents must be >= 0")
    if not weld_order_id and not install_session_id:
        raise ValueError("weld_order_id or install_session_id required")
    eid = str(uuid.uuid4())
    with db() as conn:
        _ensure_cleared_flow_table(conn)
        conn.execute(
            """INSERT INTO cleared_flow_ledger
               (id, weld_order_id, install_session_id, cleared_cents, hop_count, note, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                eid,
                (weld_order_id or "").strip() or None,
                (install_session_id or "").strip() or None,
                cents,
                hops,
                (note or "").strip()[:500],
                utc_now(),
            ),
        )
    return {
        "id": eid,
        "cleared_cents": cents,
        "hop_count": hops,
        "weld_order_id": weld_order_id,
        "install_session_id": install_session_id,
        "their_production": False,
    }


def cleared_flow_totals() -> dict:
    with db() as conn:
        _ensure_cleared_flow_table(conn)
        row = conn.execute(
            """SELECT COALESCE(SUM(cleared_cents), 0) AS cents,
                      COALESCE(SUM(hop_count), 0) AS hops,
                      COUNT(*) AS n
               FROM cleared_flow_ledger"""
        ).fetchone()
    return {
        "cleared_cents": int(row["cents"] if row else 0),
        "hop_count": int(row["hops"] if row else 0),
        "entries": int(row["n"] if row else 0),
    }


def get_install_order_by_session(stripe_session_id: str):
    with db() as conn:
        return conn.execute(
            "SELECT * FROM install_orders WHERE stripe_session_id = ?",
            (stripe_session_id,),
        ).fetchone()


def get_idempotency_record(scope: str, idempotency_key: str) -> dict | None:
    with db() as conn:
        row = conn.execute(
            """SELECT scope, idempotency_key, request_fingerprint, redirect_url,
                      install_order_id, created_at, updated_at
               FROM idempotency_keys
               WHERE scope = ? AND idempotency_key = ?""",
            (scope, idempotency_key),
        ).fetchone()
    return dict(row) if row else None


def create_idempotency_record(
    *,
    scope: str,
    idempotency_key: str,
    request_fingerprint: str,
    redirect_url: str,
    install_order_id: str,
) -> None:
    # Insert-if-absent. If it exists, we rely on request_fingerprint checks in the caller.
    with db() as conn:
        conn.execute(
            """INSERT OR IGNORE INTO idempotency_keys
               (scope, idempotency_key, request_fingerprint, redirect_url, install_order_id, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                scope,
                idempotency_key,
                request_fingerprint,
                redirect_url,
                install_order_id,
                utc_now(),
                utc_now(),
            ),
        )


def count_accounts() -> int:
    with db() as conn:
        row = conn.execute("SELECT COUNT(*) AS n FROM accounts").fetchone()
    return row["n"] if row else 0


def total_hops_period() -> int:
    period = current_period()
    with db() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(hops), 0) AS n FROM usage WHERE period = ?",
            (period,),
        ).fetchone()
    return row["n"] if row else 0


def paid_installs_period() -> int:
    period = current_period()
    with db() as conn:
        row = conn.execute(
            """SELECT COUNT(*) AS n FROM install_orders
               WHERE status = 'paid' AND created_at LIKE ?""",
            (f"{period}%",),
        ).fetchone()
    return row["n"] if row else 0


def list_paid_installs(limit: int = 50):
    with db() as conn:
        return conn.execute(
            """SELECT id, email, amount_cents, status, created_at, stripe_session_id
               FROM install_orders WHERE status = 'paid'
               ORDER BY created_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()


def list_settlement_members(limit: int = 50) -> list[dict]:
    """Public-ish registry view for settlement risk committee semantics."""
    with db() as conn:
        rows = conn.execute(
            """SELECT member_id, state, risk_limit_cents, margin_rate_bps,
                      default_fund_weight, posted_collateral_cents,
                      created_at, updated_at
               FROM settlement_members
               ORDER BY created_at DESC
               LIMIT ?""",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def list_settlement_windows(limit: int = 20) -> list[dict]:
    """Settlement windows recorded by the settlement engine (audit trail)."""
    with db() as conn:
        rows = conn.execute(
            """SELECT id, state, opened_at, cutoff_at, settled_at,
                      finality_hash, window_duration_minutes, created_at
               FROM settlement_windows
               ORDER BY opened_at DESC
               LIMIT ?""",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def _table_cols(conn, name: str) -> set[str]:
    exists = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (name,),
    ).fetchone()
    if not exists:
        return set()
    return {r[1] for r in conn.execute(f"PRAGMA table_info({name})").fetchall()}


def _ensure_dogfood_table(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS dogfood_welds (
            id TEXT PRIMARY KEY,
            write_path TEXT NOT NULL,
            operator TEXT NOT NULL,
            note TEXT,
            created_at TEXT NOT NULL
        )
        """
    )


def _ensure_third_party_welds(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS third_party_welds (
            id TEXT PRIMARY KEY,
            write_path TEXT NOT NULL,
            counterparty TEXT NOT NULL,
            note TEXT,
            stripe_session_id TEXT,
            exclusive_door_url TEXT,
            door_kind TEXT,
            worker_fingerprint TEXT,
            exclusivity_attested INTEGER NOT NULL DEFAULT 0,
            release_credential_in_door INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )
    cols = {row[1] for row in conn.execute("PRAGMA table_info(third_party_welds)").fetchall()}
    for col, decl in (
        ("exclusive_door_url", "TEXT"),
        ("door_kind", "TEXT"),
        ("worker_fingerprint", "TEXT"),
        ("exclusivity_attested", "INTEGER NOT NULL DEFAULT 0"),
        ("release_credential_in_door", "INTEGER NOT NULL DEFAULT 0"),
    ):
        if col not in cols:
            conn.execute(f"ALTER TABLE third_party_welds ADD COLUMN {col} {decl}")


def has_dogfood_weld() -> bool:
    """First-party dogfood weld — never flips their_production."""
    with db() as conn:
        _ensure_dogfood_table(conn)
        row = conn.execute("SELECT COUNT(*) AS n FROM dogfood_welds").fetchone()
    return bool(row and row["n"] > 0)


def has_gate_production_weld() -> bool:
    """Third-party production weld with exclusivity attestation only."""
    with db() as conn:
        _ensure_third_party_welds(conn)
        row = conn.execute(
            """SELECT COUNT(*) AS n FROM third_party_welds
               WHERE COALESCE(exclusivity_attested, 0) = 1
                 AND COALESCE(release_credential_in_door, 0) = 1
                 AND exclusive_door_url IS NOT NULL
                 AND TRIM(exclusive_door_url) != ''"""
        ).fetchone()
    return bool(row and row["n"] > 0)


def record_dogfood_weld(*, write_path: str, operator: str, note: str = "") -> dict:
    wid = str(uuid.uuid4())
    ts = datetime.now(timezone.utc).isoformat()
    path = (write_path or "").strip()
    op = (operator or "").strip()
    if not path or not op:
        raise ValueError("write_path and operator required")
    with db() as conn:
        _ensure_dogfood_table(conn)
        conn.execute(
            """INSERT INTO dogfood_welds (id, write_path, operator, note, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (wid, path, op, (note or "").strip(), ts),
        )
    return {
        "id": wid,
        "write_path": path,
        "operator": op,
        "note": note,
        "created_at": ts,
        "their_production": False,
    }


def record_production_weld(
    *,
    write_path: str,
    counterparty: str,
    note: str = "",
    stripe_session_id: str | None = None,
    exclusive_door_url: str | None = None,
    door_kind: str | None = None,
    worker_fingerprint: str | None = None,
    release_credential_in_door: bool = False,
) -> dict:
    """Record a third-party production weld. Requires exclusivity attestation fields."""
    wid = str(uuid.uuid4())
    ts = datetime.now(timezone.utc).isoformat()
    path = (write_path or "").strip()
    party = (counterparty or "").strip()
    door = (exclusive_door_url or "").strip()
    kind = (door_kind or "").strip().lower()
    fingerprint = (worker_fingerprint or "").strip()[:128]
    if not path or not party:
        raise ValueError("write_path and counterparty required")
    if not door:
        raise ValueError("exclusive_door_url required — the only mouth on their irreversible write")
    low = door.lower()
    if low.startswith("http://localhost") or "127.0.0.1" in low or "0.0.0.0" in low:
        raise ValueError("exclusive_door_url must not be localhost")
    if not low.startswith("https://"):
        raise ValueError("exclusive_door_url must be https")
    if kind not in ("cloudflare_worker", "gosu", "inline_proxy", "other"):
        raise ValueError("door_kind must be cloudflare_worker|gosu|inline_proxy|other")
    if not release_credential_in_door:
        raise ValueError(
            "release credential must live only in the exclusive door — the caller does not hold the payout or bind secret"
        )
    with db() as conn:
        _ensure_third_party_welds(conn)
        conn.execute(
            """INSERT INTO third_party_welds
               (id, write_path, counterparty, note, stripe_session_id,
                exclusive_door_url, door_kind, worker_fingerprint, exclusivity_attested,
                release_credential_in_door, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 1, ?)""",
            (
                wid,
                path,
                party,
                (note or "").strip(),
                (stripe_session_id or "").strip() or None,
                door,
                kind,
                fingerprint or None,
                ts,
            ),
        )
    return {
        "id": wid,
        "write_path": path,
        "counterparty": party,
        "note": note,
        "stripe_session_id": stripe_session_id,
        "exclusive_door_url": door,
        "door_kind": kind,
        "worker_fingerprint": fingerprint or None,
        "exclusivity_attested": True,
        "release_credential_in_door": True,
        "created_at": ts,
        "their_production": True,
        "dogfood": False,
    }


def latest_dogfood_weld() -> dict | None:
    with db() as conn:
        _ensure_dogfood_table(conn)
        row = conn.execute(
            """SELECT id, write_path, operator, note, created_at
               FROM dogfood_welds ORDER BY created_at DESC LIMIT 1"""
        ).fetchone()
    return dict(row) if row else None


def latest_production_weld() -> dict | None:
    with db() as conn:
        _ensure_third_party_welds(conn)
        row = conn.execute(
            """SELECT id, write_path, counterparty, note, stripe_session_id,
                      exclusive_door_url, door_kind, worker_fingerprint,
                      exclusivity_attested, created_at
               FROM third_party_welds ORDER BY created_at DESC LIMIT 1"""
        ).fetchone()
    return dict(row) if row else None


PULSE_MIN_INTERVAL_SEC = 300


def _ensure_pulse_table(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS pulse_samples (
            id TEXT PRIMARY KEY,
            sampled_at TEXT NOT NULL,
            health_ok INTEGER NOT NULL,
            velaru_ok INTEGER NOT NULL,
            tree_size INTEGER,
            root_hash TEXT,
            tree_shrunk INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_pulse_sampled_at ON pulse_samples(sampled_at)"
    )


def last_pulse_sample() -> dict | None:
    with db() as conn:
        _ensure_pulse_table(conn)
        row = conn.execute(
            """SELECT id, sampled_at, health_ok, velaru_ok, tree_size, root_hash, tree_shrunk
               FROM pulse_samples ORDER BY sampled_at DESC LIMIT 1"""
        ).fetchone()
    return dict(row) if row else None


def record_pulse_sample(
    *,
    health_ok: bool,
    velaru_ok: bool,
    tree_size: int | None,
    root_hash: str | None,
    min_interval_sec: int = PULSE_MIN_INTERVAL_SEC,
    force: bool = False,
) -> dict | None:
    """Append a pulse if the last sample is old enough. Returns the row or None if skipped."""
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()
    with db() as conn:
        _ensure_pulse_table(conn)
        last = conn.execute(
            """SELECT sampled_at, tree_size FROM pulse_samples
               ORDER BY sampled_at DESC LIMIT 1"""
        ).fetchone()
        if last and not force:
            try:
                prev = datetime.fromisoformat(last["sampled_at"].replace("Z", "+00:00"))
            except ValueError:
                prev = now
            if (now - prev).total_seconds() < min_interval_sec:
                return None
        prior_size = last["tree_size"] if last else None
        shrunk = 0
        if (
            prior_size is not None
            and tree_size is not None
            and tree_size < int(prior_size)
        ):
            shrunk = 1
        row = {
            "id": str(uuid.uuid4()),
            "sampled_at": now_iso,
            "health_ok": 1 if health_ok else 0,
            "velaru_ok": 1 if velaru_ok else 0,
            "tree_size": tree_size,
            "root_hash": root_hash,
            "tree_shrunk": shrunk,
        }
        conn.execute(
            """INSERT INTO pulse_samples
               (id, sampled_at, health_ok, velaru_ok, tree_size, root_hash, tree_shrunk)
               VALUES (:id, :sampled_at, :health_ok, :velaru_ok, :tree_size, :root_hash, :tree_shrunk)""",
            row,
        )
    return row


WATCHED_PAGES = ("/", "/bind-room", "/diligence", "/issuing-mouth")


def record_page_visit(*, day: str, path: str, referrer: str, kind: str, src: str = "") -> None:
    if path not in WATCHED_PAGES:
        return
    if kind not in ("human", "crawler"):
        kind = "human"
    token = (src or "").strip().lower()[:40]
    with db() as conn:
        conn.execute(
            """INSERT INTO page_visits (day, path, referrer, kind, src, hits)
               VALUES (?, ?, ?, ?, ?, 1)
               ON CONFLICT(day, path, referrer, kind, src)
               DO UPDATE SET hits = hits + 1""",
            (day, path, referrer[:120], kind, token),
        )


def visit_report(days: int = 14) -> dict:
    from datetime import timedelta

    end = datetime.now(timezone.utc).date()
    start = end - timedelta(days=max(int(days), 1) - 1)
    with db() as conn:
        rows = conn.execute(
            """SELECT day, path, referrer, kind, src, hits FROM page_visits
               WHERE day >= ? AND day <= ?
               ORDER BY day, path, hits DESC""",
            (start.isoformat(), end.isoformat()),
        ).fetchall()
    by_page: dict[str, dict] = {
        p: {"human": 0, "crawler": 0, "referrers": {}, "sources": {}} for p in WATCHED_PAGES
    }
    daily: dict[str, dict] = {}
    for row in rows:
        item = dict(row)
        page = by_page.setdefault(
            item["path"], {"human": 0, "crawler": 0, "referrers": {}, "sources": {}}
        )
        page[item["kind"]] = page.get(item["kind"], 0) + item["hits"]
        if item["kind"] == "human":
            refs = page["referrers"]
            refs[item["referrer"]] = refs.get(item["referrer"], 0) + item["hits"]
            token = (item.get("src") or "").strip()
            if token:
                sources = page["sources"]
                sources[token] = sources.get(token, 0) + item["hits"]
        bucket = daily.setdefault(item["day"], {"human": 0, "crawler": 0})
        bucket[item["kind"]] = bucket.get(item["kind"], 0) + item["hits"]
    return {
        "spec": "gate-visits-v1",
        "since": start.isoformat(),
        "through": end.isoformat(),
        "note": (
            "Counts start when this log shipped. No IP is stored. Referrer is the host only. "
            "sources counts human hits whose src query is a short token, for outreach batches."
        ),
        "pages": by_page,
        "days": daily,
    }


def pulse_history(limit: int = 500) -> list[dict]:
    with db() as conn:
        _ensure_pulse_table(conn)
        rows = conn.execute(
            """SELECT id, sampled_at, health_ok, velaru_ok, tree_size, root_hash, tree_shrunk
               FROM pulse_samples ORDER BY sampled_at DESC LIMIT ?""",
            (int(limit),),
        ).fetchall()
    return [dict(r) for r in rows]


def pulse_summary() -> dict:
    rows = pulse_history(limit=10000)
    rows_asc = list(reversed(rows))
    total = len(rows_asc)
    up = sum(1 for r in rows_asc if r.get("health_ok"))
    shrunk = sum(1 for r in rows_asc if r.get("tree_shrunk"))
    first = rows_asc[0]["sampled_at"] if rows_asc else None
    last = rows_asc[-1]["sampled_at"] if rows_asc else None
    pct = None
    if total >= 20:
        pct = round(100.0 * up / total, 3)
    return {
        "spec": "gate-uptime-v1",
        "not": [
            "SLA",
            "99.9% claim without a sample window",
            "multi-region availability",
        ],
        "samples": total,
        "up": up,
        "tree_shrunk_samples": shrunk,
        "pct_up": pct,
        "pct_note": (
            "pct_up is null until 20 samples exist. History starts when this process first samples."
            if pct is None
            else "Percent of stored samples with health_ok. Not a contracted SLA."
        ),
        "first_sample_at": first,
        "last_sample_at": last,
        "sample_interval_sec": PULSE_MIN_INTERVAL_SEC,
    }


def _ensure_spend_mandates(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS spend_mandates (
            id TEXT PRIMARY KEY,
            fingerprint TEXT NOT NULL,
            agent_id TEXT NOT NULL,
            terms_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            not_after TEXT NOT NULL,
            status TEXT NOT NULL,
            demo INTEGER NOT NULL DEFAULT 0,
            card_id TEXT
        )
        """
    )
    have = {row["name"] for row in conn.execute("PRAGMA table_info(spend_mandates)")}
    if "card_id" not in have:
        conn.execute("ALTER TABLE spend_mandates ADD COLUMN card_id TEXT")
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_spend_mandates_agent ON spend_mandates(agent_id, created_at DESC)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_spend_mandates_card ON spend_mandates(card_id)"
    )


def _spend_mandate_row(row) -> dict | None:
    if row is None:
        return None
    import json

    terms = {}
    try:
        parsed = json.loads(row["terms_json"] or "{}")
        if isinstance(parsed, dict):
            terms = parsed
    except json.JSONDecodeError:
        terms = {}
    return {
        "mandate_id": row["id"],
        "fingerprint": row["fingerprint"],
        "agent_id": row["agent_id"],
        "terms": terms,
        "created_at": row["created_at"],
        "not_after": row["not_after"],
        "status": row["status"],
        "demo": bool(row["demo"]),
        "card_id": row["card_id"] if "card_id" in row.keys() else None,
    }


def insert_spend_mandate(
    *,
    mandate_id: str,
    fingerprint: str,
    agent_id: str,
    terms: dict,
    created_at: str,
    not_after: str,
    status: str,
    demo: bool,
    card_id: str | None = None,
) -> None:
    import json

    with db() as conn:
        _ensure_spend_mandates(conn)
        conn.execute(
            """
            INSERT INTO spend_mandates (
                id, fingerprint, agent_id, terms_json, created_at, not_after, status, demo, card_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                mandate_id,
                fingerprint,
                agent_id,
                json.dumps(terms, sort_keys=True, separators=(",", ":")),
                created_at,
                not_after,
                status,
                1 if demo else 0,
                card_id,
            ),
        )


def get_spend_mandate(mandate_id: str) -> dict | None:
    with db() as conn:
        _ensure_spend_mandates(conn)
        row = conn.execute(
            "SELECT * FROM spend_mandates WHERE id = ?",
            (mandate_id,),
        ).fetchone()
    return _spend_mandate_row(row)


def revoke_spend_mandate(mandate_id: str, *, revoked_at: str) -> dict | None:
    with db() as conn:
        _ensure_spend_mandates(conn)
        cur = conn.execute(
            """
            UPDATE spend_mandates
            SET status = 'revoked'
            WHERE id = ? AND status = 'bound'
            """,
            (mandate_id,),
        )
        if cur.rowcount == 0:
            row = conn.execute(
                "SELECT * FROM spend_mandates WHERE id = ?",
                (mandate_id,),
            ).fetchone()
            return _spend_mandate_row(row)
        row = conn.execute(
            "SELECT * FROM spend_mandates WHERE id = ?",
            (mandate_id,),
        ).fetchone()
    _ = revoked_at
    return _spend_mandate_row(row)


def list_spend_mandates(*, agent_id: str | None = None, card_id: str | None = None) -> list[dict]:
    clauses = []
    args: list[str] = []
    if agent_id:
        clauses.append("agent_id = ?")
        args.append(agent_id)
    if card_id:
        clauses.append("card_id = ?")
        args.append(card_id)
    if not clauses:
        return []
    where = " OR ".join(clauses)
    with db() as conn:
        _ensure_spend_mandates(conn)
        rows = conn.execute(
            f"SELECT * FROM spend_mandates WHERE {where}",
            args,
        ).fetchall()
    return [r for r in (_spend_mandate_row(row) for row in rows) if r]


def put_officer_attest(row: dict) -> None:
    import json

    receipt_hash = (row.get("receipt_hash") or "").strip().lower()
    fp = row.get("officer_key_fingerprint") or ""
    created = row.get("created_at") or utc_now()
    with db() as conn:
        conn.execute(
            """
            INSERT INTO officer_attests (receipt_hash, officer_key_fingerprint, body_json, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(receipt_hash) DO UPDATE SET
                officer_key_fingerprint = excluded.officer_key_fingerprint,
                body_json = excluded.body_json,
                created_at = excluded.created_at
            """,
            (receipt_hash, fp, json.dumps(row, separators=(",", ":")), created),
        )


def get_officer_attest(receipt_hash: str) -> dict | None:
    import json

    key = (receipt_hash or "").strip().lower()
    if not key:
        return None
    with db() as conn:
        row = conn.execute(
            "SELECT body_json FROM officer_attests WHERE receipt_hash = ?",
            (key,),
        ).fetchone()
    if not row:
        return None
    try:
        body = json.loads(row["body_json"])
    except (TypeError, json.JSONDecodeError):
        return None
    return body if isinstance(body, dict) else None


def latch_spend_mandate_card(mandate_id: str, card_id: str) -> dict | None:
    """Attach a Stripe card id once. A second, different card does not overwrite."""
    with db() as conn:
        _ensure_spend_mandates(conn)
        conn.execute(
            """
            UPDATE spend_mandates
            SET card_id = ?
            WHERE id = ? AND (card_id IS NULL OR card_id = '')
            """,
            (card_id, mandate_id),
        )
        row = conn.execute(
            "SELECT * FROM spend_mandates WHERE id = ?",
            (mandate_id,),
        ).fetchone()
    return _spend_mandate_row(row)

