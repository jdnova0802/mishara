"""Cap math uses billing-currency hold, never merchant_amount.

Stripe Issuing authorizations carry three money fields:
- amount / pending_request.amount + currency — card/billing currency (the hold)
- merchant_amount / merchant_currency — what the merchant sees
- amount_details (atm_fee, …) — extras in the billing currency when present

The rolling 24h cap is a number in the mandate currency (USD/USDC). Mixing
merchant_amount into that sum is how a EUR swipe silently inflates or
deflates a USD cap. This module refuses that mix. Cross-currency billing
vs mandate is unsupported_currency / fx_unhedged (fail closed). Merchant
FX is recorded as a buffer, not converted.
"""
from __future__ import annotations

from typing import Any

SPEC = "gate-issuing-fx-v1"
MANDATE_CURRENCIES = frozenset({"USD", "USDC"})


def _obj(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _cents(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return None


def _ccy(value: Any) -> str:
    return str(value or "").strip().upper()


def pending(auth: dict[str, Any] | None) -> dict[str, Any]:
    body = _obj(auth)
    pending_req = body.get("pending_request")
    if pending_req is None:
        return {}
    return _obj(pending_req)


def billing_currency(auth: dict[str, Any] | None) -> str:
    body = _obj(auth)
    pend = pending(body)
    return _ccy(pend.get("currency") or body.get("currency") or "USD") or "USD"


def billing_cents(auth: dict[str, Any] | None) -> int:
    """Hold Stripe is asking about, in the card's billing currency.

    On issuing_authorization.request, top-level amount is often 0; the ask
    is pending_request.amount. Never merchant_amount.
    """
    body = _obj(auth)
    pend = pending(body)
    cents = _cents(pend.get("amount"))
    if cents is None:
        cents = _cents(body.get("amount")) or 0
    details = _obj(pend.get("amount_details") or body.get("amount_details"))
    fee = _cents(details.get("atm_fee")) or 0
    return max(0, cents + fee)


def merchant_cents(auth: dict[str, Any] | None) -> int | None:
    body = _obj(auth)
    pend = pending(body)
    cents = _cents(pend.get("merchant_amount"))
    if cents is None:
        cents = _cents(body.get("merchant_amount"))
    return cents


def merchant_currency(auth: dict[str, Any] | None) -> str:
    body = _obj(auth)
    pend = pending(body)
    return _ccy(pend.get("merchant_currency") or body.get("merchant_currency"))


def dollars(cents: int) -> str:
    return f"{cents / 100.0:.2f}"


def cap_view(
    auth: dict[str, Any] | None,
    *,
    mandate_currency: str = "USD",
) -> dict[str, Any]:
    """Amount + currency the 24h cap must use, plus why merchant_amount is ignored."""
    body = _obj(auth)
    mandate_ccy = _ccy(mandate_currency) or "USD"
    bill_ccy = billing_currency(body)
    if bill_ccy == "USD":
        bill_ccy = "USD"
    hold = billing_cents(body)
    merch_ccy = merchant_currency(body)
    merch = merchant_cents(body)
    buffered = bool(merch_ccy and merch_ccy != bill_ccy)
    ok = bill_ccy in MANDATE_CURRENCIES and bill_ccy == mandate_ccy
    signal = None if ok else "fx_unhedged"
    return {
        "spec": SPEC,
        "ok": ok,
        "signal": signal,
        "amount": dollars(hold),
        "currency": bill_ccy,
        "hold_cents": hold,
        "mandate_currency": mandate_ccy,
        "merchant_amount": dollars(merch) if merch is not None else None,
        "merchant_currency": merch_ccy or None,
        "fx_buffered": buffered,
        "plain": (
            "Cap uses billing-currency hold. Merchant_amount is not converted "
            "and is not added to the 24h window."
            if ok
            else "Billing currency is not the mandate currency. Fail closed — no FX book."
        ),
    }
