"""Single-player exports off the receipt log.

SOC2/ISO-42001-style zip is evidence, not a certificate.
Stripe dispute bundle is one receipt + inclusion proof for a card-network pack.
"""
from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime, timezone
from typing import Any

try:
    from gate import evidence_log as evidence_log_mod
    from gate import receipt as receipt_mod
except ImportError:
    import evidence_log as evidence_log_mod
    import receipt as receipt_mod

AUDIT_SPEC = "gate-audit-pack-v1"
DISPUTE_SPEC = "gate-stripe-dispute-bundle-v1"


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


def _in_range(row: dict[str, Any], start: datetime, end: datetime) -> bool:
    when = _parse(str(row.get("created_at") or ""))
    if when is None:
        return False
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return start <= when <= end


def _hop(row: dict[str, Any]) -> dict[str, Any]:
    hop = row.get("hop") if isinstance(row.get("hop"), dict) else {}
    return hop


def receipts_in_range(
    rows: list[dict[str, Any]], *, start: datetime, end: datetime
) -> list[dict[str, Any]]:
    return [r for r in rows if _in_range(r, start, end)]


def audit_pack(
    rows: list[dict[str, Any]],
    *,
    start: datetime,
    end: datetime,
    public_url: str = "",
) -> bytes:
    selected = receipts_in_range(rows, start=start, end=end)
    leaves = evidence_log_mod.log_from_rows(rows)
    head = evidence_log_mod.signed_tree_head(leaves)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        manifest = {
            "spec": AUDIT_SPEC,
            "certified": False,
            "soc2": False,
            "iso_42001": False,
            "plain": (
                "Zip of receipts and Merkle proofs for a date range. "
                "SOC2/ISO-42001-style evidence pack — not a certification."
            ),
            "start": start.isoformat(),
            "end": end.isoformat(),
            "count": len(selected),
            "public_url": public_url or None,
            "tree_size": head.get("tree_size"),
            "root_hash": head.get("root_hash"),
        }
        zf.writestr(
            "MANIFEST.json",
            json.dumps(manifest, indent=2, sort_keys=True),
        )
        zf.writestr(
            "evidence-head.json",
            json.dumps(head, indent=2, sort_keys=True),
        )
        try:
            from gate import external_witness as external_witness_mod
            from gate import policy_registry as policy_registry_mod
            from gate import policy_transcript as policy_transcript_mod
        except ImportError:
            import external_witness as external_witness_mod
            import policy_registry as policy_registry_mod
            import policy_transcript as policy_transcript_mod
        digest = policy_transcript_mod.policy_hash()
        rules = policy_registry_mod.get(digest) or {}
        zf.writestr("policy.json", json.dumps(rules, indent=2, sort_keys=True))
        zf.writestr(
            "witness.json",
            json.dumps(
                external_witness_mod.glance(
                    live_root=str(head.get("root_hash") or ""),
                    live_size=int(head.get("tree_size") or 0),
                ),
                indent=2,
                sort_keys=True,
            ),
        )
        for row in selected:
            eid = str(row.get("id") or "")
            payload = receipt_mod.receipt_to_public_payload(
                receipt_row=row, public_url=public_url or None, lineage_rows=rows
            )
            proof = evidence_log_mod.proof_bundle(rows, eid)
            zf.writestr(
                f"receipts/{eid}.json",
                json.dumps(payload, indent=2, sort_keys=True),
            )
            if proof:
                zf.writestr(
                    f"proofs/{eid}.json",
                    json.dumps(proof, indent=2, sort_keys=True),
                )
    return buf.getvalue()


def dispute_bundle(
    rows: list[dict[str, Any]],
    event_id: str,
    *,
    public_url: str = "",
) -> dict[str, Any]:
    eid = (event_id or "").strip()
    by_id = {str(r.get("id") or ""): r for r in rows}
    row = by_id.get(eid)
    if not row:
        return {"spec": DISPUTE_SPEC, "ok": False, "error": "unknown_event"}
    proof = evidence_log_mod.proof_bundle(rows, eid)
    if not proof:
        return {"spec": DISPUTE_SPEC, "ok": False, "error": "no_inclusion_proof"}
    hop = _hop(row)
    payload = receipt_mod.receipt_to_public_payload(
        receipt_row=row, public_url=public_url or None, lineage_rows=rows
    )
    return {
        "spec": DISPUTE_SPEC,
        "ok": True,
        "certified": False,
        "plain": (
            "Single receipt plus Merkle inclusion proof, shaped for card-network "
            "chargeback evidence. Not a Visa/MC form-fill and not legal advice."
        ),
        "event_id": eid,
        "card_network": {
            "purpose": "chargeback_evidence",
            "authorization_id": hop.get("authorization_id"),
            "rail": hop.get("rail") or row.get("fuse_id"),
            "decision": row.get("decision"),
            "occurred_at": row.get("created_at"),
            "stripe_payload_hash": hop.get("stripe_payload_hash")
            or (hop.get("decision_sign") or {}).get("stripe_payload_hash"),
        },
        "receipt": payload,
        "inclusion_proof": proof,
        "urls": {
            "receipt": f"{public_url.rstrip('/')}/.well-known/receipt/{eid}.json"
            if public_url
            else None,
            "proof": f"{public_url.rstrip('/')}/.well-known/receipt/{eid}/proof.json"
            if public_url
            else None,
        },
    }
