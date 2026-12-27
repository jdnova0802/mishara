"""Strict Stripe-Signature HMAC + timestamp window before any receipt is minted."""
from __future__ import annotations

import os
from typing import Any

SPEC = "gate-issuing-sig-v1"
DEFAULT_TOLERANCE_SEC = 300


def tolerance_sec() -> int:
    raw = (os.getenv("GATE_STRIPE_TOLERANCE_SEC") or str(DEFAULT_TOLERANCE_SEC)).strip()
    try:
        n = int(raw)
    except ValueError:
        n = DEFAULT_TOLERANCE_SEC
    return max(0, min(n, 600))


def header_ok(sig: str) -> bool:
    text = (sig or "").strip()
    if not text:
        return False
    has_t = False
    has_v1 = False
    for part in text.split(","):
        if part.startswith("t=") and part[2:].strip().isdigit():
            has_t = True
        if part.startswith("v1=") and len(part) > 3:
            has_v1 = True
    return has_t and has_v1


def construct_event(payload: bytes, sig: str, secret: str) -> dict[str, Any]:
    if not secret:
        raise ValueError("webhook_secret_missing")
    if not header_ok(sig):
        raise ValueError("signature_header_malformed")
    import stripe

    event = stripe.Webhook.construct_event(
        payload, sig, secret, tolerance=tolerance_sec()
    )
    if not isinstance(event, dict):
        event = dict(event)
    return event
