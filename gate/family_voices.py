"""Nisaba family voices — Velaru, Gate, Mishara.

Erra, Verra, and Kudurru are dropped as brands. Reflect Velaru as engine;
do not clone Velaru's voice.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

SPEC = "nisaba-family-voices-v1"
INVENTOR = "Nisaba LLC"

ENGINE = {
    "name": "Velaru",
    "role": "proof engine",
    "inherits": [
        "Stranger verify instinct",
        "Fail-closed DNA",
        "Custody wall / no forge-alone",
        "Industrial ops bar",
        "Patent #64/124,027 stack",
    ],
    "not_cloned": [
        "Hero question (each sibling asks differently)",
        "Buyer ICP",
        "Scarcity object",
        "Chrome / twin coloring as substitute for voice",
    ],
}

# ---------------------------------------------------------------------------
# Research-backed voice packs
# ---------------------------------------------------------------------------

VOICES: dict[str, dict[str, Any]] = {
    "velaru": {
        "name": "Velaru",
        "role": "proof rail",
        "question": "Did we commit correctly?",
        "voice_line": "The receipt that neither side controls",
        "scarcity": "Independent verify of ALLOW/BLOCK + silence — not the classifier",
        "reflects_engine": True,
        "url": "https://velaru.xyz",
        "market_problem": (
            "Platforms prove generation. Carriers and GC need stranger-verifiable "
            "refusal, silence, and commit receipts before dispute discovery — "
            "EU AI Act Art 12 logging, FRE 707 prep, AI liability underwriting."
        ),
        "buyer": "GC · carrier counsel · HR AI vendors · compliance",
        "enemy": [
            "Trust-me dashboards",
            "Logs only the vendor controls",
            "Guardrail demos sold as court-grade artifacts",
        ],
        "one_liner_ads": (
            "Show me the receipt. Stranger verify. Neither operator nor vendor forges alone."
        ),
        "citations": [
            {
                "title": "EU AI Act Article 12 — record-keeping / logging for high-risk systems",
                "why": "Tamper-evident attempt records are mandated; vendor logs are not enough",
            },
            {
                "title": "FRE 707 prep / AI liability insurance pullbacks (Mayflower/Hadron class)",
                "why": "Insurers price on independent artifacts, not chat traces",
            },
        ],
        "shipped": [
            "Public /verify",
            "Bind-gate ALLOW/BLOCK",
            "Restraint receipts",
            "Trust Pack / BYOK",
        ],
        "paste_hero": (
            "Can this agent still act right now?\n"
            "Signed public existence. If the fuse is DEAD, capability fails closed."
        ),
    },
    "gate": {
        "name": "Gate",
        "role": "Action OS mouth",
        "question": "Does the irreversible write complete?",
        "voice_line": "Scarcity is the DENY",
        "scarcity": "DENY/DEAD that holds on the welded write — 10 bps register",
        "reflects_engine": True,
        "url": None,
        "market_problem": (
            "Irreversible spend (payout, withdraw, bind-only) still completes on soft-yes "
            "dashboards. Action OS: own permission for any power that needs the door."
        ),
        "buyer": "Operators · carriers · economies · politicians · companies · any entity on the write",
        "enemy": [
            "Soft-yes resurrection",
            "Inventory theater",
            "Timeout as LIVE",
            "Narrative without a halt",
        ],
        "one_liner_ads": (
            "Own the door on irreversible acts. Scarcity is the DENY. CHARGE only."
        ),
        "citations": [
            {
                "title": "Nisaba Action OS formula (shipped)",
                "why": "Company doctrine: serve everybody; DENY is scarcity",
            }
        ],
        "shipped": [
            "/v1/act",
            "Register + weld",
            "Action OS + scorecard",
            "License fuse · restraint",
        ],
        "paste_hero": None,
    },
    "mishara": {
        "name": "Mishara",
        "role": "consumer harm path",
        "question": "Was a person harmed?",
        "voice_line": "When the act already hurt someone",
        "scarcity": "Cryptographic receipt + demand path for the harmed human — not a GP register",
        "reflects_engine": True,
        "url": "https://mishara.onrender.com",
        "market_problem": (
            "FCRA / ECOA adverse action, AI tenant/credit screening, NYC Local Law 144 hiring tools, "
            "and EU AI Act high-risk employment logs create duties — but consumers still leave "
            "with no independent receipt and no demand letter when an AI denied them. "
            "LL144 is mostly agency enforcement; individuals still need artifacts for NYCHRL / Title VII / FCRA claims."
        ),
        "buyer": "Harmed individuals · advocates · workers (not the money path)",
        "enemy": [
            "Action OS cosplay on a consumer door",
            "Vague 'the model said no' without a receipt",
            "Platform grievance forms that never produce verify URLs",
        ],
        "one_liner_ads": (
            "AI denied you. Get the receipt. Know your rights. Demand in writing."
        ),
        "citations": [
            {
                "title": "FCRA §1681m — adverse action notice for consumer reports (housing/credit/employment)",
                "why": "Systemic failure: denials without CRA name, dispute rights, free report window",
            },
            {
                "title": "ECOA / Reg B — specific principal reasons; black-box is not a defense (CFPB circulars)",
                "why": "Consumers need specific reasons; Mishara packages the independent record",
            },
            {
                "title": "CFPB Circular 2026-03 class — AI underwriting still needs specific adverse action reasons",
                "why": "Lenders cannot hide behind uninterpretable models",
            },
            {
                "title": "NYC Local Law 144 AEDT — bias audit + notice; no private right of action alone",
                "why": "Gap: consumers need receipts to leverage NYCHRL / Title VII / DCWP complaints",
                "url": "https://www.nyc.gov/site/dca/about/automated-employment-decision-tools.page",
            },
            {
                "title": "EU AI Act Art 12 + Annex III employment high-risk (Aug 2026)",
                "why": "Logging duties exist; individual still lacks a stranger-held receipt",
            },
        ],
        "shipped": [
            "Harm Receipt (free) — Velaru-signed verify URL",
            "Demand Pack ($99) — rights map + demand letter",
            "Advocate Bundle ($499) — pattern join + counsel export",
            "Anonymous pattern aggregation (no narrative PII)",
        ],
        "gaps": [
            "Attorney referral network still coming",
            "mishara.app DNS must point at Mishara deploy (not Gate)",
        ],
        "paste_hero": (
            "Was a person harmed?\n"
            "When an AI decision already hurt you — hiring, housing, credit, insurance — "
            "get a Velaru-signed receipt, plain-English rights, and a demand letter. "
            "Not the Action OS. The human door."
        ),
    },
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def voice(slug: str, public_url: str = "") -> dict[str, Any]:
    base = (public_url or "").rstrip("/")
    raw = VOICES[slug]
    out = dict(raw)
    if slug == "gate":
        out["url"] = base or out.get("url")
    out["id"] = slug
    out["engine"] = ENGINE
    out["evaluated_at"] = _now()
    out["page"] = f"{base}/family/{slug}" if base else None
    out["manifest"] = f"{base}/.well-known/family/{slug}.json" if base else None
    return out


def manifest(public_url: str) -> dict[str, Any]:
    base = (public_url or "").rstrip("/")
    family = [voice(k, base) for k in ("velaru", "gate", "mishara")]
    return {
        "spec": SPEC,
        "name": "Nisaba family voices",
        "inventor": INVENTOR,
        "evaluated_at": _now(),
        "thesis": (
            "Reflect Velaru as the engine. Keep own gravity. "
            "Bite real markets. Twin chrome is not a voice."
        ),
        "engine": ENGINE,
        "family": family,
        "weakest_voice_fix": {
            "priority": ["mishara"],
            "action": "Keep Gate as Action OS money door. Bind Room occupancy is the 2027 grind.",
        },
        "research_pass": {
            "mishara": "FCRA/ECOA adverse action / LL144 gap / EU Art 12 individual artifact",
        },
        "links": {
            "scorecard": f"{base}/.well-known/scorecard.json",
            "action_os": f"{base}/.well-known/action-os.json",
            "page": f"{base}/family",
        },
        "page": f"{base}/family",
        "their_production": False,
        "gatekeep": "Family voice research. Ours.",
    }


def paste_pack(slug: str) -> str:
    """Plain-text pack for sibling site owners."""
    v = VOICES[slug]
    lines = [
        f"# {v['name']} voice pack — Nisaba family voices v1",
        f"Question: {v['question']}",
        f"Voice: {v['voice_line']}",
        f"Scarcity: {v['scarcity']}",
        "",
        "## Hero",
        v.get("paste_hero") or v["one_liner_ads"],
        "",
        "## Ads",
        v["one_liner_ads"],
        "",
        "## Market problem",
        v["market_problem"],
        "",
        "## Buyer",
        v["buyer"],
        "",
        "## Enemy",
        *[f"- {e}" for e in v["enemy"]],
        "",
        "## Not",
        v.get("paste_not") or "See family manifest.",
        "",
        "## Citations",
    ]
    for c in v.get("citations") or []:
        lines.append(f"- {c['title']} — {c['why']}")
    lines.extend(["", "## Engine (reflect, don't clone)", *[f"- {x}" for x in ENGINE["inherits"]]])
    return "\n".join(lines) + "\n"
