"""Issuing webhook commit: SQLite WAL leaf first, then sign, then Stripe body.

The GitHub STH / Merkle root recompute is async. AUTHORIZE never returns
unless the leaf row has committed. A 1200ms internal deadline fail-closes
to DECLINE if that append has not finished.
"""
from __future__ import annotations

import os
import threading
import time
from typing import Any, Callable

try:
    from gate import issuing_dedup as issuing_dedup_mod
    from gate import issuing_mouth as issuing_mouth_mod
    from gate import issuing_settle as issuing_settle_mod
    from gate import issuing_snapshot as issuing_snapshot_mod
    from gate import receipt as receipt_mod
    from gate import snapshot_lint as snapshot_lint_mod
except ImportError:
    import issuing_dedup as issuing_dedup_mod
    import issuing_mouth as issuing_mouth_mod
    import issuing_settle as issuing_settle_mod
    import issuing_snapshot as issuing_snapshot_mod
    import receipt as receipt_mod
    import snapshot_lint as snapshot_lint_mod

SPEC = "gate-issuing-commit-v1"
LOG_DEADLINE_MS = 1200
STRIPE_BUDGET_MS = 2000
CARD_UPDATED = "issuing_card.updated"
CARDHOLDER_UPDATED = "issuing_cardholder.updated"


def persist_engine() -> dict[str, Any]:
    return {
        "spec": SPEC,
        "store": "sqlite",
        "journal_mode": "WAL",
        "postgres": False,
        "in_memory_then_flush": False,
        "sth_github": "async_after_commit",
        "sth_inline_on_webhook": False,
        "log_deadline_ms": LOG_DEADLINE_MS,
        "stripe_budget_ms": STRIPE_BUDGET_MS,
        "plain": (
            "Leaves persist in SQLite WAL on this host. The GitHub STH check "
            "is not on the Stripe hot path — /verify fetches it, push is async."
        ),
    }


def shadow_mode() -> bool:
    return (os.getenv("GATE_ISSUING_SHADOW") or "").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
        "observe",
    )


class Deadline:
    def __init__(self, ms: int = LOG_DEADLINE_MS) -> None:
        self.t0 = time.perf_counter()
        self.budget = max(1, int(ms)) / 1000.0

    def expired(self) -> bool:
        if (os.getenv("GATE_ISSUING_FORCE_DEADLINE") or "").strip() in ("1", "true"):
            return True
        return (time.perf_counter() - self.t0) >= self.budget

    def remaining_ms(self) -> int:
        left = self.budget - (time.perf_counter() - self.t0)
        return max(0, int(left * 1000))


def schedule_sth() -> None:
    if (os.getenv("GATE_EXTERNAL_WITNESS_AUTOPUSH") or "1").strip() in ("0", "false", "no"):
        return

    def _run() -> None:
        try:
            from gate import external_witness as external_witness_mod
        except ImportError:
            import external_witness as external_witness_mod
        try:
            external_witness_mod.push_live()
        except Exception:
            return

    threading.Thread(target=_run, daemon=True, name="gate-sth-push").start()


def _stripe(approved: bool) -> dict[str, Any]:
    return {"approved": bool(approved)}


def fail_closed(
    *,
    reason: str,
    auth: dict[str, Any],
    stripe_event_id: str,
    snap: dict[str, Any],
    deadline: Deadline | None = None,
) -> dict[str, Any]:
    """DECLINE with a signed receipt. Never a bare approved:false with no leaf try."""
    hop = {
        "rail": "issuing",
        "authorization_id": issuing_dedup_mod.authorization_id(auth),
        "stripe_event_id": stripe_event_id or None,
        "stripe_payload_hash": issuing_snapshot_mod.hash_stripe_payload(auth),
        "policy_version_hash": snap.get("policy_version_hash"),
        "reason": reason,
        "fallback": True,
    }
    leaf = {"ok": False}
    try:
        leaf = issuing_dedup_mod.record_leaf(
            auth=auth,
            stripe_event_id=stripe_event_id,
            approved=False,
            hop=hop,
            sign_after_persist=True,
        )
    except Exception:
        issued = receipt_mod.issue_receipt(
            event_id="issuing-fallback",
            fuse_id="issuing",
            job_id=None,
            decision="BLOCK",
            acted=None,
            verify_url=None,
            created_at=__import__("datetime").datetime.now(
                __import__("datetime").timezone.utc
            ).isoformat(),
            hop=hop,
            prev_receipt_hash=None,
        )
        leaf = {"ok": False, "issued": issued, "reason": reason}
    out = {
        "spec": SPEC,
        "approved": False,
        "stripe_response": _stripe(False),
        "reason": reason,
        "leaf": leaf,
        "persist_engine": persist_engine(),
        "within_deadline": bool(deadline and not deadline.expired()),
    }
    return out


def _would_block_tally(approved_intent: bool) -> None:
    if approved_intent:
        return
    try:
        from gate import issuing_shadow as issuing_shadow_mod
    except ImportError:
        import issuing_shadow as issuing_shadow_mod
    issuing_shadow_mod.note_block()


def handle(
    *,
    auth: dict[str, Any],
    stripe_event_id: str,
    etype: str,
    evaluate_fn: Callable[[dict[str, Any]], dict[str, Any]],
    snap: dict[str, Any] | None = None,
) -> dict[str, Any]:
    deadline = Deadline()
    etype = (etype or "").strip()
    auth = auth if isinstance(auth, dict) else {}
    engine = persist_engine()

    if etype in (CARD_UPDATED, CARDHOLDER_UPDATED):
        issuing_snapshot_mod.invalidate()
        return {
            "spec": SPEC,
            "stripe_response": {"received": True, "invalidated": "snapshot"},
            "ignored": etype,
            "persist_engine": engine,
        }

    if etype in (issuing_settle_mod.UPDATED, issuing_settle_mod.TXN_CREATED):
        rec = issuing_settle_mod.apply_event(
            etype=etype, obj=auth, event_id=stripe_event_id
        )
        return {
            "spec": SPEC,
            "stripe_response": {"received": True, "settled": rec.get("kind")},
            "settlement": rec,
            "persist_engine": engine,
        }

    if etype and (
        issuing_dedup_mod.skip_event_type(etype)
        or etype != issuing_dedup_mod.REQUEST_TYPE
    ):
        return {
            "spec": SPEC,
            "stripe_response": {"received": True, "ignored": etype},
            "ignored": etype,
            "persist_engine": engine,
        }

    snap = snap if isinstance(snap, dict) else issuing_snapshot_mod.require_signed()
    if not snap.get("ok"):
        return fail_closed(
            reason=str(snap.get("error") or "snapshot_stale"),
            auth=auth,
            stripe_event_id=stripe_event_id,
            snap=snap,
            deadline=deadline,
        )
    if snapshot_lint_mod.evaluate().get("open"):
        return fail_closed(
            reason="snapshot_lint_open",
            auth=auth,
            stripe_event_id=stripe_event_id,
            snap=snap,
            deadline=deadline,
        )

    prior = issuing_dedup_mod.find(
        auth_id=issuing_dedup_mod.authorization_id(auth),
        stripe_event_id=stripe_event_id,
    )
    if prior:
        return {
            "spec": SPEC,
            "approved": bool(prior.get("approved")),
            "stripe_response": _stripe(bool(prior.get("approved"))),
            "replay": True,
            "reason": None,
            "leaf": prior,
            "persist_engine": engine,
        }

    if deadline.expired():
        return fail_closed(
            reason="log_deadline",
            auth=auth,
            stripe_event_id=stripe_event_id,
            snap=snap,
            deadline=deadline,
        )

    try:
        from gate import intent_context as intent_context_mod
    except ImportError:
        import intent_context as intent_context_mod

    def _eval(body: dict[str, Any]) -> dict[str, Any]:
        agent_id = ""
        mandate = body.get("mandate") if isinstance(body.get("mandate"), dict) else {}
        agent_id = str(mandate.get("agent_id") or body.get("agent_id") or "")
        ctx = intent_context_mod.into_context(agent_id, body.get("context") if isinstance(body.get("context"), dict) else {})
        wrapped = dict(body)
        wrapped["context"] = ctx
        return evaluate_fn(wrapped)

    with issuing_snapshot_mod.webhook_guard():
        out = issuing_mouth_mod.decide(auth, evaluate_fn=_eval)

    intended_approved = bool(out.get("approved"))
    if shadow_mode():
        _would_block_tally(intended_approved)

    if deadline.expired() and intended_approved:
        return fail_closed(
            reason="log_deadline",
            auth=auth,
            stripe_event_id=stripe_event_id,
            snap=snap,
            deadline=deadline,
        )

    hop = {
        "rail": "issuing",
        "authorization_id": issuing_dedup_mod.authorization_id(auth),
        "stripe_event_id": stripe_event_id or None,
        "stripe_payload_hash": issuing_snapshot_mod.hash_stripe_payload(auth),
        "policy_version_hash": snap.get("policy_version_hash"),
        "signals": (out.get("gate") or {}).get("signals") if isinstance(out.get("gate"), dict) else None,
        "shadow": shadow_mode(),
        "intended_approved": intended_approved,
    }

    try:
        from gate import issuing_stepup as issuing_stepup_mod
    except ImportError:
        import issuing_stepup as issuing_stepup_mod

    signals = hop.get("signals") or []
    if issuing_stepup_mod.should_hold(signals) and intended_approved is False:
        issuing_stepup_mod.notify(auth=auth, signals=list(signals), snap=snap)

    try:
        leaf = issuing_dedup_mod.record_leaf(
            auth=auth,
            stripe_event_id=stripe_event_id,
            approved=intended_approved if not shadow_mode() else intended_approved,
            hop=hop,
            sign_after_persist=True,
        )
    except Exception:
        return fail_closed(
            reason="log_append_failed",
            auth=auth,
            stripe_event_id=stripe_event_id,
            snap=snap,
            deadline=deadline,
        )

    if not leaf.get("ok") and not leaf.get("replay"):
        return fail_closed(
            reason="log_append_failed",
            auth=auth,
            stripe_event_id=stripe_event_id,
            snap=snap,
            deadline=deadline,
        )

    schedule_sth()
    stripe_approved = True if shadow_mode() else bool(leaf.get("approved"))
    return {
        "spec": SPEC,
        "approved": stripe_approved,
        "intended_approved": intended_approved,
        "stripe_response": _stripe(stripe_approved),
        "leaf": leaf,
        "reason": None if stripe_approved else (hop.get("reason") or (signals[0] if signals else "NO_GO")),
        "persist_engine": engine,
        "elapsed_ms": out.get("elapsed_ms"),
        "within_deadline": not deadline.expired(),
        "shadow": shadow_mode(),
        "mouth": out,
    }
