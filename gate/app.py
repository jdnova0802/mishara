"""
Gate API — external commercial layer for Velaru fuse engine.
Metered proxy: identity, billing, docs, 402 on limit.
"""
import hashlib
import json
import os
import re
import secrets
import uuid
from functools import wraps

import bcrypt
import requests
import stripe
from dotenv import load_dotenv
from flask import (
    Flask,
    Response,
    abort,
    flash,
    g,
    jsonify,
    make_response,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

try:
    from gate import db
except ImportError:
    import db

try:
    from gate import demo_limit
except ImportError:
    import demo_limit

try:
    from gate import audiences
except ImportError:
    import audiences

try:
    from gate import notify
except ImportError:
    import notify

try:
    from gate import public_url as public_url_mod
except ImportError:
    import public_url as public_url_mod

try:
    from gate import listings as listings_mod
except ImportError:
    import listings as listings_mod

try:
    from gate import protocol_surface as protocol_surface_mod
except ImportError:
    import protocol_surface as protocol_surface_mod

try:
    from gate import mcp_server
except ImportError:
    import mcp_server

try:
    from gate import fields
except ImportError:
    import fields

try:
    from gate import weld
except ImportError:
    import weld

try:
    from gate import bind_room as bind_room_mod
except ImportError:
    import bind_room as bind_room_mod

try:
    from gate import bind_room_demo as bind_room_demo_mod
except ImportError:
    import bind_room_demo as bind_room_demo_mod

try:
    from gate import sku_names as sku_names_mod
except ImportError:
    import sku_names as sku_names_mod

try:
    from gate import trust_corrections as trust_corrections_mod
except ImportError:
    import trust_corrections as trust_corrections_mod

try:
    from gate import receipt_card as receipt_card_mod
except ImportError:
    import receipt_card as receipt_card_mod

try:
    from gate import diligence as diligence_mod
except ImportError:
    import diligence as diligence_mod

try:
    from gate import operator_invoice as operator_mod
except ImportError:
    import operator_invoice as operator_mod

try:
    from gate import register as register_mod
except ImportError:
    import register as register_mod

try:
    from gate import positioning as positioning_mod
except ImportError:
    import positioning as positioning_mod

try:
    from gate import action_os as action_os_mod
except ImportError:
    import action_os as action_os_mod

try:
    from gate import scorecard as scorecard_mod
except ImportError:
    import scorecard as scorecard_mod

try:
    from gate import production_skin as production_skin_mod
except ImportError:
    import production_skin as production_skin_mod

try:
    from gate import proof_suite as proof_suite_mod
except ImportError:
    import proof_suite as proof_suite_mod

try:
    from gate import science_pri as science_pri_mod
except ImportError:
    import science_pri as science_pri_mod

try:
    from gate import legal as legal_mod
except ImportError:
    import legal as legal_mod

try:
    from gate import runbook as runbook_mod
except ImportError:
    import runbook as runbook_mod

try:
    from gate import live as live_mod
except ImportError:
    import live as live_mod

try:
    from gate import public_surface as public_surface_mod
except ImportError:
    import public_surface as public_surface_mod

try:
    from gate import track_record as track_record_mod
except ImportError:
    import track_record as track_record_mod

try:
    from gate import regulator as regulator_mod
except ImportError:
    import regulator as regulator_mod

try:
    from gate import canary as canary_mod
except ImportError:
    import canary as canary_mod

try:
    from gate import family_voices as family_voices_mod
except ImportError:
    import family_voices as family_voices_mod

try:
    from gate import bound
except ImportError:
    import bound

try:
    from gate import exclusive
except ImportError:
    import exclusive

try:
    from gate import floor
except ImportError:
    import floor

try:
    from gate import particular
except ImportError:
    import particular

try:
    from gate import liturgy as liturgy_mod
except ImportError:
    import liturgy as liturgy_mod

try:
    from gate import inhabitant as inhabitant_mod
except ImportError:
    import inhabitant as inhabitant_mod

try:
    from gate import ticket as ticket_mod
except ImportError:
    import ticket as ticket_mod

try:
    from gate import spend_protocol as spend_protocol_mod
except ImportError:
    import spend_protocol as spend_protocol_mod

try:
    from gate import command_radiation as command_radiation_mod
except ImportError:
    import command_radiation as command_radiation_mod

try:
    from gate import epoch as epoch_mod
except ImportError:
    import epoch as epoch_mod

try:
    from gate import counterpart as counterpart_mod
except ImportError:
    import counterpart as counterpart_mod

try:
    from gate import license_fuse as license_fuse_mod
except ImportError:
    import license_fuse as license_fuse_mod

try:
    from gate import restraint as restraint_mod
except ImportError:
    import restraint as restraint_mod

try:
    from gate import officer_attest as officer_attest_mod
except ImportError:
    import officer_attest as officer_attest_mod

try:
    from gate import link_graph as link_graph_mod
except ImportError:
    import link_graph as link_graph_mod

try:
    from gate import anomaly_detection as anomaly_detection_mod
except ImportError:
    import anomaly_detection as anomaly_detection_mod

try:
    from gate import atlas as atlas_mod
except ImportError:
    import atlas as atlas_mod

try:
    from gate import circuit_breaker as circuit_breaker_mod
except ImportError:
    import circuit_breaker as circuit_breaker_mod

try:
    from gate import triple_vote as triple_vote_mod
except ImportError:
    import triple_vote as triple_vote_mod

try:
    from gate import gate_rules as gate_rules_mod
except ImportError:
    import gate_rules as gate_rules_mod

try:
    from gate import arp as arp_mod
except ImportError:
    import arp as arp_mod

try:
    from gate import large_surfaces as large_surfaces_mod
except ImportError:
    import large_surfaces as large_surfaces_mod

try:
    from gate import live_map as live_map_mod
except ImportError:
    import live_map as live_map_mod

try:
    from gate import vertical_surfaces as vertical_surfaces_mod
except ImportError:
    import vertical_surfaces as vertical_surfaces_mod

try:
    from gate import wire as wire_mod
except ImportError:
    import wire as wire_mod

try:
    from gate import v1 as v1_mod
except ImportError:
    import v1 as v1_mod

try:
    from gate import dogfood as dogfood_mod
except ImportError:
    import dogfood as dogfood_mod

try:
    from gate import readback as readback_mod
except ImportError:
    import readback as readback_mod

try:
    from gate import sanitize as sanitize_mod
except ImportError:
    import sanitize as sanitize_mod

try:
    from gate import challenge as challenge_mod
except ImportError:
    import challenge as challenge_mod

try:
    from gate import standing as standing_mod
except ImportError:
    import standing as standing_mod

try:
    from gate import gotham as gotham_mod
except ImportError:
    import gotham as gotham_mod

try:
    from gate import interlock as interlock_mod
except ImportError:
    import interlock as interlock_mod

try:
    from gate import erra_curve as erra_curve_mod
except ImportError:
    import erra_curve as erra_curve_mod

try:
    from gate import harm_tiers as harm_tiers_mod
except ImportError:
    import harm_tiers as harm_tiers_mod

try:
    from gate import step_up as step_up_mod
except ImportError:
    import step_up as step_up_mod

try:
    from gate import assumptions as assumptions_mod
except ImportError:
    import assumptions as assumptions_mod

try:
    from gate import ledger as ledger_mod
except ImportError:
    import ledger as ledger_mod

try:
    from gate import calibration as calibration_mod
except ImportError:
    import calibration as calibration_mod

try:
    from gate import tns as tns_mod
except ImportError:
    import tns as tns_mod

try:
    from gate import kudurru as kudurru_mod
except ImportError:
    import kudurru as kudurru_mod

try:
    from gate import case_file as case_file_mod
except ImportError:
    import case_file as case_file_mod

try:
    from gate import campaign as campaign_mod
except ImportError:
    import campaign as campaign_mod

try:
    from gate import opsec as opsec_mod
except ImportError:
    import opsec as opsec_mod

try:
    from gate import honey_receipt as honey_receipt_mod
except ImportError:
    import honey_receipt as honey_receipt_mod

try:
    from gate import inbound as inbound_mod
except ImportError:
    import inbound as inbound_mod

try:
    from gate import ido as ido_mod
except ImportError:
    import ido as ido_mod

try:
    from gate import stix_export as stix_export_mod
except ImportError:
    import stix_export as stix_export_mod

try:
    from gate import tlog as tlog_mod
except ImportError:
    import tlog as tlog_mod

try:
    from gate import media_provenance as media_provenance_mod
except ImportError:
    import media_provenance as media_provenance_mod

try:
    from gate import auto_response as auto_response_mod
except ImportError:
    import auto_response as auto_response_mod

try:
    from gate import vrs as vrs_mod
except ImportError:
    import vrs as vrs_mod

try:
    from gate import ontology_links as ontology_links_mod
except ImportError:
    import ontology_links as ontology_links_mod

try:
    from gate import revocation as revocation_mod
except ImportError:
    import revocation as revocation_mod

try:
    from gate import bridging as bridging_mod
except ImportError:
    import bridging as bridging_mod

try:
    from gate import live_channel as live_channel_mod
except ImportError:
    import live_channel as live_channel_mod

try:
    from gate import pop_breaker as pop_breaker_mod
except ImportError:
    import pop_breaker as pop_breaker_mod

try:
    from gate import zkml_spike as zkml_spike_mod
except ImportError:
    import zkml_spike as zkml_spike_mod

try:
    from gate import exposure_bond as exposure_bond_mod
except ImportError:
    import exposure_bond as exposure_bond_mod

try:
    from gate import head_lease as head_lease_mod
except ImportError:
    import head_lease as head_lease_mod

try:
    from gate import hinge as hinge_mod
except ImportError:
    import hinge as hinge_mod

try:
    from gate import stranger_graph as stranger_graph_mod
except ImportError:
    import stranger_graph as stranger_graph_mod

try:
    from gate import media_untrusted as media_untrusted_mod
except ImportError:
    import media_untrusted as media_untrusted_mod

try:
    from gate import key_transparency as key_transparency_mod
except ImportError:
    import key_transparency as key_transparency_mod

try:
    from gate import absence as absence_mod
except ImportError:
    import absence as absence_mod

try:
    from gate import policy_transcript as policy_transcript_mod
except ImportError:
    import policy_transcript as policy_transcript_mod

try:
    from gate import exclusive_session as exclusive_session_mod
except ImportError:
    import exclusive_session as exclusive_session_mod

try:
    from gate import signing_custody as signing_custody_mod
except ImportError:
    import signing_custody as signing_custody_mod

try:
    from gate import agent_bureau as agent_bureau_mod
except ImportError:
    import agent_bureau as agent_bureau_mod

try:
    from gate import precedence as precedence_mod
except ImportError:
    import precedence as precedence_mod

try:
    from gate import custody as custody_mod
except ImportError:
    import custody as custody_mod

try:
    from gate import safe_mode as safe_mode_mod
except ImportError:
    import safe_mode as safe_mode_mod

try:
    from gate import prefinality as prefinality_mod
except ImportError:
    import prefinality as prefinality_mod

try:
    from gate import rtp_adapter as rtp_adapter_mod
except ImportError:
    import rtp_adapter as rtp_adapter_mod

try:
    from gate import x402_challenge as x402_challenge_mod
except ImportError:
    import x402_challenge as x402_challenge_mod

try:
    from gate import x402_facilitator as x402_facilitator_mod
except ImportError:
    import x402_facilitator as x402_facilitator_mod

try:
    from gate import x402_audit as x402_audit_mod
except ImportError:
    import x402_audit as x402_audit_mod

try:
    from gate import x402_agent_demo as x402_agent_demo_mod
except ImportError:
    import x402_agent_demo as x402_agent_demo_mod

try:
    from gate import issuing_mouth as issuing_mouth_mod
except ImportError:
    import issuing_mouth as issuing_mouth_mod

try:
    from gate import spend_mandate as spend_mandate_mod
except ImportError:
    import spend_mandate as spend_mandate_mod

try:
    from gate import sink_mouth as sink_mouth_mod
except ImportError:
    import sink_mouth as sink_mouth_mod

try:
    from gate import exclusion as exclusion_mod
except ImportError:
    import exclusion as exclusion_mod

try:
    from gate import evidence_log as evidence_log_mod
except ImportError:
    import evidence_log as evidence_log_mod

load_dotenv()

VELARU_BASE = os.getenv("VELARU_API_URL", "https://velaru.onrender.com").rstrip("/")
VELARU_VERIFY = os.getenv("VELARU_VERIFY_URL", "https://velaru.xyz/verify").rstrip("/")
GATE_PUBLIC_URL = public_url_mod.resolve_public_url()
GATE_DEV_MODE = os.getenv("GATE_DEV_MODE", "0") == "1"
OPS_TOKEN = os.getenv("GATE_OPS_TOKEN", "")

app = Flask(__name__)
app.jinja_env.filters["agent_text"] = sanitize_mod.html_agent
app.config["SECRET_KEY"] = os.getenv("GATE_SECRET_KEY", os.urandom(32).hex())
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
if not GATE_DEV_MODE and GATE_PUBLIC_URL.startswith("https"):
    app.config["SESSION_COOKIE_SECURE"] = True

stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "")
STRIPE_PUBLISHABLE_KEY = os.getenv("STRIPE_PUBLISHABLE_KEY", "")
STRIPE_PRICE_ID = os.getenv("STRIPE_PRICE_ID", "")
STRIPE_INSTALL_PRICE_ID = os.getenv("STRIPE_INSTALL_PRICE_ID", "")
STRIPE_BIND_ROOM_PRICE_ID = os.getenv("STRIPE_BIND_ROOM_PRICE_ID", "")
BIND_ROOM_PAYMENT_LINK = os.getenv(
    "VELARU_BIND_ROOM_PAYMENT_LINK",
    "https://buy.stripe.com/aFabIU4wqcxmavd3EE8Vi04",
).strip()
# Dedicated price. Do not alias STRIPE_INSTALL_PRICE_ID: rotating the install
# price must not retarget the diligence deposit, and an unset diligence id
# must fail closed instead of silently charging the install SKU.
STRIPE_DILIGENCE_PRICE_ID = os.getenv("STRIPE_DILIGENCE_PRICE_ID", "").strip()
DILIGENCE_PAYMENT_LINK = os.getenv("VELARU_DILIGENCE_PAYMENT_LINK", "").strip()
STRIPE_REFUSAL_PRICE_ID = os.getenv("STRIPE_REFUSAL_PRICE_ID", "")
STRIPE_WELD_PRICE_ID = os.getenv("STRIPE_WELD_PRICE_ID", "")
STRIPE_FLOOR_PRICE_ID = os.getenv("STRIPE_FLOOR_PRICE_ID", "")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")

PRO_PRICE_LABEL = os.getenv("GATE_PRO_PRICE_LABEL", "$99/mo")
INSTALL_PRICE_LABEL = os.getenv("GATE_INSTALL_PRICE_LABEL", "$2,500")
INSTALL_PRICE_CENTS = int(os.getenv("GATE_INSTALL_PRICE_CENTS", "250000"))
BIND_ROOM_PRICE_LABEL = os.getenv("GATE_BIND_ROOM_PRICE_LABEL", "$1,750")
BIND_ROOM_PRICE_CENTS = int(os.getenv("GATE_BIND_ROOM_PRICE_CENTS", "175000"))
DILIGENCE_DEPOSIT_LABEL = os.getenv("GATE_DILIGENCE_DEPOSIT_LABEL", "$2,500")
DILIGENCE_DEPOSIT_CENTS = int(os.getenv("GATE_DILIGENCE_DEPOSIT_CENTS", "250000"))
DILIGENCE_REVIEW_BAND = os.getenv("GATE_DILIGENCE_REVIEW_BAND", "$5,000–$8,000")
DILIGENCE_RETAINER_BAND = os.getenv("GATE_DILIGENCE_RETAINER_BAND", "$10,000–$40,000/mo")
REFUSAL_PRICE_LABEL = os.getenv("GATE_REFUSAL_PRICE_LABEL", "$7,500")
REFUSAL_PRICE_CENTS = int(os.getenv("GATE_REFUSAL_PRICE_CENTS", "750000"))
WELD_PRICE_LABEL = os.getenv("GATE_WELD_PRICE_LABEL", operator_mod.WELD_PRICE_LABEL)
WELD_PRICE_CENTS = int(os.getenv("GATE_WELD_PRICE_CENTS", str(operator_mod.WELD_PRICE_CENTS)))
FLOOR_PRICE_LABEL = os.getenv("GATE_FLOOR_PRICE_LABEL", operator_mod.FLOOR_PRICE_LABEL)
FLOOR_PRICE_CENTS = int(os.getenv("GATE_FLOOR_PRICE_CENTS", str(operator_mod.FLOOR_PRICE_CENTS)))
CONTACT_EMAIL = os.getenv("GATE_CONTACT_EMAIL", "hello@velaru.xyz")
META_PIXEL_ID = (os.getenv("GATE_META_PIXEL_ID") or "").strip()
# Google Ads / gtag id. Off unless GATE_GA_ID is set in env (no hardcoded default).
GA_ID = (os.getenv("GATE_GA_ID") or "").strip()
OPERATOR_WRITES = frozenset(operator_mod.WRITES)
OCSP_TIMEOUT = float(os.getenv("GATE_OCSP_TIMEOUT", "5"))

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def init():
    db.init_db()
    try:
        from gate import encrypted_backup as encrypted_backup_mod
    except ImportError:
        import encrypted_backup as encrypted_backup_mod
    encrypted_backup_mod.start_scheduler()
    try:
        from gate import issuing_bootstrap as issuing_bootstrap_mod
    except ImportError:
        import issuing_bootstrap as issuing_bootstrap_mod
    issuing_bootstrap_mod.ensure()


@app.before_request
def _ensure_db():
    if not getattr(app, "_db_ready", False):
        init()
        app._db_ready = True


def advertised_url() -> str:
    return public_url_mod.resolve_public_url()



def _ops_authorized() -> bool:
    """Dogfood/production attestation is not a public form."""
    import secrets as _secrets
    got = (
        (request.headers.get("X-Ops-Token") or "")
        or (request.form.get("ops_token") or "")
        or (request.args.get("token") or "")
    ).strip()
    if OPS_TOKEN:
        return bool(got) and _secrets.compare_digest(got, OPS_TOKEN)
    return GATE_DEV_MODE


def _sink_oct_authorized() -> bool:
    """Inbound OCT/Fast Funds webhook auth. A money-rail webhook must not be open.

    Requires a shared secret (X-Sink-Token == GATE_SINK_WEBHOOK_SECRET) when one is
    configured. If none is set, fail closed in production and allow only in dev mode
    (mirrors the Stripe Issuing webhook's signed-vs-dev posture)."""
    import secrets as _secrets

    secret = (os.getenv("GATE_SINK_WEBHOOK_SECRET") or "").strip()
    got = (request.headers.get("X-Sink-Token") or "").strip()
    if secret:
        return bool(got) and _secrets.compare_digest(got, secret)
    return GATE_DEV_MODE


def _write_authorized() -> bool:
    """Auth for public write endpoints (e.g. deny-registry register): ops token or a
    valid API key. Sets g.account_id when a key authenticates."""
    if _ops_authorized():
        return True
    try:
        row = authenticate_api_key()
    except Exception:
        row = None
    if row:
        g.api_account = row
        g.plan = row["plan"]
        g.account_id = row["account_id"]
        return True
    return False


ARCHIVE_NOINDEX_PREFIXES = (
    "/this", "/bound", "/only", "/floor", "/mass", "/tattoo", "/scanner", "/uplink",
    "/inhabitant", "/afterward", "/capture", "/refusal", "/positioning", "/science",
    "/production-skin", "/runbook", "/dogfood", "/production-weld", "/docs", "/install",
    "/action-os", "/family", "/scorecard", "/proof", "/stack", "/status", "/focus",
    "/signup", "/login", "/dashboard", "/issuing-mouth", "/sink-mouth", "/x402-mouth",
)
PUBLIC_WELLKNOWN = frozenset(
    {
        "/.well-known/gate.json",
        "/.well-known/operator.json",
        "/.well-known/register.json",
        "/.well-known/legal.json",
        "/.well-known/mcp.json",
        "/.well-known/ard.json",
        "/.well-known/ai-catalog.json",
        "/.well-known/x402.json",
        "/.well-known/x402-mouth.json",
        "/.well-known/opportunities.json",
        "/.well-known/live.json",
        "/.well-known/canary.json",
        "/.well-known/clear.json",
        "/.well-known/rail-truth.json",
        "/.well-known/qusfi.json",
        "/.well-known/crin.json",
        "/.well-known/jdx.json",
        "/.well-known/iid.json",
        "/.well-known/gsib.json",
        "/.well-known/ires.json",
        "/.well-known/pdeal.json",
        "/.well-known/fail.json",
        "/.well-known/far405.json",
        "/.well-known/chips.json",
        "/.well-known/chaps.json",
        "/.well-known/mdb.json",
        "/.well-known/tree.json",
        "/.well-known/parent.json",
        "/.well-known/mismatch.json",
        "/.well-known/conflict.json",
        "/.well-known/stale.json",
        "/.well-known/open.json",
        "/.well-known/lei.json",
        "/.well-known/exception.json",
        "/.well-known/uk.json",
        "/.well-known/inc.json",
        "/.well-known/began.json",
        "/.well-known/theraplay.json",
        "/.well-known/house.json",
        "/.well-known/ceded.json",
        "/.well-known/object.json",
        "/.well-known/file.json",
        "/.well-known/keep.json",
        "/.well-known/finding/ccb-svo.json",
        "/.well-known/security.txt",
        "/.well-known/deny-registry.json",
        "/.well-known/seal.json",
        "/.well-known/seal-anchor.json",
        "/.well-known/evidence-head.json",
        "/.well-known/build.json",
        "/.well-known/receipt-keys.json",
        "/.well-known/evidence-witness.json",
        "/.well-known/record.json",
        "/.well-known/incidents.json",
        "/.well-known/red-team.json",
        "/.well-known/uptime.json",
        "/.well-known/evidence-watch.json",
        "/.well-known/evidence-consistency.json",
        "/.well-known/evidence-leaves.json",
        "/.well-known/go.json",
        "/.well-known/never.json",
        "/.well-known/prefinality.json",
        "/.well-known/signature-audit.json",
        "/.well-known/positive-clear.json",
        "/.well-known/scenario-3.json",
        "/.well-known/uapa-seal.json",
        "/.well-known/admt.json",
        "/.well-known/trusted-contact.json",
        "/.well-known/fednow-prepush.json",
        "/.well-known/nacha-false-pretenses.json",
        "/.well-known/cl7-handoff.json",
        "/.well-known/stair.json",
        "/.well-known/dsp-reject.json",
        "/.well-known/issuing-mouth.json",
        "/.well-known/spend-mandate.json",
        "/.well-known/sink-mouth.json",
        "/.well-known/regulator.json",
    }
)


_VISIT_PATHS = {"/", "/bind-room", "/diligence", "/issuing-mouth", "/verticals", "/industries"}
_CRAWLER_MARKS = (
    "bot",
    "crawler",
    "spider",
    "slurp",
    "bingpreview",
    "facebookexternal",
    "embedly",
    "quora",
    "pinterest",
    "redditbot",
    "applebot",
    "gptbot",
    "claudebot",
    "amazonbot",
    "bytespider",
    "ahrefs",
    "semrush",
    "dotbot",
    "petalbot",
)


def _visit_kind(user_agent: str) -> str:
    ua = (user_agent or "").lower()
    if any(mark in ua for mark in _CRAWLER_MARKS):
        return "crawler"
    return "human"


_SRC_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")


def _visit_src() -> str:
    """Outreach batch token from ?src=. Anything else is untagged."""
    raw = (request.args.get("src") or "").strip().lower()
    if _SRC_RE.fullmatch(raw):
        return raw
    return ""


def _referrer_host() -> str:
    from urllib.parse import urlparse

    raw = (request.referrer or "").strip()
    if not raw:
        return "direct"
    host = (urlparse(raw).netloc or "").lower()
    return host or "direct"


@app.after_request
def _count_watched_page(resp):
    try:
        path = request.path or ""
        if (
            request.method == "GET"
            and path in _VISIT_PATHS
            and resp.status_code == 200
            and (request.headers.get("Sec-Purpose") or "").lower() != "prefetch"
        ):
            db.record_page_visit(
                day=db.utc_now()[:10],
                path=path,
                referrer=_referrer_host(),
                kind=_visit_kind(request.headers.get("User-Agent") or ""),
                src=_visit_src(),
            )
    except Exception:
        pass
    return resp


@app.after_request
def _archive_noindex(resp):
    path = request.path or ""
    archive = any(path == p or path.startswith(p + "/") for p in ARCHIVE_NOINDEX_PREFIXES)
    wk = path.startswith("/.well-known/") and path not in PUBLIC_WELLKNOWN
    if archive or wk:
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
    return resp


@app.after_request
def _harden_buyer_surface(resp):
    """Security headers + strip prospect-visible their_production:false."""
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    resp.headers.setdefault(
        "Permissions-Policy",
        "camera=(), microphone=(), geolocation=(), payment=()",
    )
    resp.headers.setdefault(
        "Content-Security-Policy",
        (
            "default-src 'self'; "
            "base-uri 'self'; "
            "frame-ancestors 'none'; "
            "form-action 'self' https://checkout.stripe.com mailto:; "
            "script-src 'self' 'unsafe-inline' https://www.googletagmanager.com "
            "https://connect.facebook.net; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com data:; "
            "img-src 'self' data: https:; "
            "connect-src 'self' https://www.google-analytics.com "
            "https://www.googletagmanager.com https://velaru.xyz https://*.velaru.xyz "
            "https://checkout.stripe.com https://raw.githubusercontent.com; "
            "frame-src https://js.stripe.com https://checkout.stripe.com"
        ),
    )
    forwarded = (request.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower()
    host = (request.host or "").split(":")[0].lower()
    local_host = host in ("localhost", "127.0.0.1", "0.0.0.0", "test") or host.endswith(".local")
    # Always emit HSTS on HTTPS / production hosts. Skip plain local HTTP only.
    if request.is_secure or forwarded == "https" or not local_host:
        resp.headers.setdefault(
            "Strict-Transport-Security",
            "max-age=31536000; includeSubDomains",
        )

    if getattr(resp, "direct_passthrough", False):
        return resp
    ctype = ((resp.content_type or "").split(";")[0] or "").strip().lower()
    try:
        if ctype == "application/json":
            scrubbed = public_surface_mod.scrub_json_bytes(resp.get_data())
            if scrubbed is not None:
                resp.set_data(scrubbed)
        elif ctype in ("text/plain", "text/html"):
            text = resp.get_data(as_text=True)
            cleaned = public_surface_mod.scrub_text_demo_smell(text)
            if cleaned != text:
                resp.set_data(cleaned)
    except Exception:
        # Never break a response over scrubbing.
        pass
    return resp


@app.errorhandler(404)
def not_found(_err):
    if request.path.startswith("/.well-known/") or request.path.startswith("/v1/") or (
        request.accept_mimetypes.best == "application/json"
        and not request.accept_mimetypes.accept_html
    ):
        return jsonify({"error": "not_found", "path": request.path}), 404
    return (
        render_template(
            "404.html",
            path=request.path,
            surface=public_surface_mod.surface_clock(),
            contact_email=CONTACT_EMAIL,
        ),
        404,
    )


_EMPTY_LIVE = {
    "tree_size": 0,
    "root_hash": "",
    "root_short": "—",
    "timestamp": "",
    "stopped_writes": 0,
    "sunday_utc": False,
    "next_mass_iso": "",
    "next_sunday_utc": "",
    "keep_word": "",
    "keep_as_of": "",
    "keep_match": None,
    "keep_probed_at": "",
}


def public_live():
    """Evidence head, stopped writes, and the next Sunday mass. Cached per request."""
    cached = getattr(g, "_public_live", None)
    if cached is not None:
        return cached
    try:
        try:
            from gate import evidence_log as evidence_log_mod
            from gate import liturgy as liturgy_mod
        except ImportError:
            import evidence_log as evidence_log_mod
            import liturgy as liturgy_mod

        rows = db.list_bind_events_chronological()
        leaves = evidence_log_mod.log_from_rows(db.with_clearance_stamps(rows))
        head = evidence_log_mod.signed_tree_head(leaves)
        root = (head.get("root_hash") or "").strip()
        try:
            from gate import keep as keep_mod
        except ImportError:
            import keep as keep_mod
        beat = keep_mod.pulse()
        live = {
            "tree_size": int(head.get("tree_size") or 0),
            "root_hash": root,
            "root_short": (root[:12] + "…") if root else "—",
            "timestamp": head.get("timestamp") or "",
            "stopped_writes": liturgy_mod.stopped_write_count(rows),
            "sunday_utc": liturgy_mod.stranger_mass(advertised_url(), rows)["sunday_utc"],
            "next_mass_iso": liturgy_mod.next_mass_start().isoformat(),
            "next_sunday_utc": liturgy_mod.next_sunday_utc(),
            "keep_word": beat.get("word") or "",
            "keep_as_of": beat.get("current_as_of") or "",
            "keep_match": beat.get("pdf_match"),
            "keep_probed_at": beat.get("probed_at") or "",
        }
    except Exception:
        live = dict(_EMPTY_LIVE)
    g._public_live = live
    return live


@app.context_processor
def inject_globals():
    path = request.path or ""
    bind_surface = path in ("/", "/bind-room") or path.startswith("/bind-room")
    return {
        "gate_public_url": advertised_url(),
        "install_price": INSTALL_PRICE_LABEL,
        "bind_room_price": BIND_ROOM_PRICE_LABEL,
        "refusal_price": REFUSAL_PRICE_LABEL,
        "weld_price": WELD_PRICE_LABEL,
        "floor_price": FLOOR_PRICE_LABEL,
        "surface": public_surface_mod.surface_clock(),
        "install_slots": db.install_slots_remaining(),
        "contact_email": CONTACT_EMAIL,
        "meta_pixel_id": META_PIXEL_ID,
        "ga_id": GA_ID,
        "bind_surface": bind_surface,
        "live": public_live(),
        "protocol_doors": protocol_surface_mod.doors(advertised_url()),
    }


@app.after_request
def cors_discovery(resp):
    path = request.path or ""
    if (
        path.startswith("/.well-known/")
        or path.startswith("/listings/")
        or path.startswith("/bind-room")
        or path.startswith("/operator")
        or path.startswith("/register")
        or path.startswith("/focus")
        or path.startswith("/refusal")
        or path in (
            "/mcp",
            "/llms.txt",
            "/openapi.json",
            "/health",
            "/robots.txt",
            "/sitemap.xml",
            "/bound",
            "/only",
            "/floor",
            "/this",
            "/capture",
            "/scanner",
            "/uplink",
            "/mass",
            "/tattoo",
        )
        or path.startswith("/demo/")
        or path == "/liquidations"
        or path.startswith("/v1/liquidation-fact/")
    ):
        resp.headers.setdefault("Access-Control-Allow-Origin", "*")
        resp.headers.setdefault(
            "Access-Control-Allow-Headers",
            "Authorization, Content-Type, Mcp-Session-Id, X-Gate-Key, X-API-Key",
        )
        resp.headers.setdefault("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
    return resp


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("account_id"):
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def current_account():
    account_id = session.get("account_id")
    if not account_id:
        return None
    return db.get_account(account_id)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def check_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode()).hexdigest()


def generate_api_key() -> tuple[str, str, str]:
    suffix = secrets.token_urlsafe(24)
    raw = f"gate_sk_live_{suffix}"
    prefix = raw[:20]
    return raw, prefix, hash_api_key(raw)


def extract_api_key():
    auth = request.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return request.headers.get("X-Gate-Key", "").strip() or request.headers.get("X-API-Key", "").strip()


def authenticate_api_key():
    raw = extract_api_key()
    if not raw:
        return None
    row = db.get_api_key_by_hash(hash_api_key(raw))
    return row


def usage_payload(account_id: str, plan: str):
    usage = db.get_usage(account_id)
    limit = db.hop_limit(plan)
    return {
        "period": usage["period"],
        "hops": usage["hops"],
        "checks": usage["checks"],
        "hop_limit": limit,
        "remaining_hops": max(0, limit - usage["hops"]),
        "plan": plan,
    }


def payment_required_response(account_id: str, plan: str):
    usage = usage_payload(account_id, plan)
    return (
        jsonify(
            {
                "error": {
                    "type": "payment_required",
                    "code": "hop_limit_exceeded",
                    "message": "Lab hop budget exhausted. Production is the weld at /operator — not a Pro plan.",
                    "request_id": f"req_{uuid.uuid4().hex[:16]}",
                    "usage": usage,
                    "operator_url": f"{advertised_url()}/operator",
                    "economics_url": f"{advertised_url()}/pricing",
                    "x402Version": 2,
                }
            }
        ),
        402,
        {
            "X-Gate-Usage-Hops": str(usage["hops"]),
            "X-Gate-Usage-Limit": str(usage["hop_limit"]),
            "X-Payment-Required": "stripe",
        },
    )


def velaru_request(method: str, path: str, **kwargs):
    url = f"{VELARU_BASE}{path}"
    headers = kwargs.pop("headers", {})
    headers.setdefault("Content-Type", "application/json")
    headers.setdefault("User-Agent", "GateAPI/1.0")
    timeout = kwargs.pop("timeout", OCSP_TIMEOUT)
    return requests.request(method, url, headers=headers, timeout=timeout, **kwargs)


def fail_closed(reason: str, fuse_id=None):
    """OCSP-shaped: unreachable is HALT, never LIVE. Relying party must not act."""
    payload = {
        "ok": False,
        "halt": True,
        "fail_closed": True,
        "ocsp": True,
        "verdict": False,
        "state": "UNREACHABLE",
        "acted": False,
        "message": "Relying party MUST halt. Timeout or upstream failure is not LIVE.",
        "reason": reason,
        "fuse_id": fuse_id,
        "charge": "CHARGE webhook is the only DEAD→LIVE path on the engine.",
        "spec": "gate-ocsp-fuse-v1",
    }
    bound.attach(payload, 503)
    headers = {
        "Cache-Control": "no-store",
        "X-Gate-Fail-Closed": "1",
        "X-Gate-Halt": "1",
    }
    return payload, 503, headers


def velaru_fuse(method: str, path: str, fuse_id=None, **kwargs):
    try:
        r = velaru_request(method, path, timeout=OCSP_TIMEOUT, **kwargs)
    except requests.Timeout:
        return fail_closed("ocsp_timeout", fuse_id)
    except requests.RequestException as e:
        return fail_closed(f"upstream_unreachable:{e}", fuse_id)
    if r.status_code >= 500:
        return fail_closed(f"upstream_{r.status_code}", fuse_id)
    try:
        data = r.json()
    except ValueError:
        return fail_closed("upstream_non_json", fuse_id)
    return data, r.status_code, {}


def metered_api(view=None, *, count_usage=True):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            row = authenticate_api_key()
            if not row:
                return (
                    jsonify(
                        {
                            "error": {
                                "type": "authentication_error",
                                "code": "invalid_api_key",
                                "message": "Missing or invalid Gate API key. Create one at /dashboard.",
                                "request_id": f"req_{uuid.uuid4().hex[:16]}",
                            }
                        }
                    ),
                    401,
                )

            g.api_account = row
            g.plan = row["plan"]
            g.account_id = row["account_id"]

            usage = db.get_usage(g.account_id)
            if usage["hops"] >= db.hop_limit(g.plan):
                return payment_required_response(g.account_id, g.plan)

            response = fn(*args, **kwargs)
            if isinstance(response, tuple):
                payload, status = response[0], response[1]
                extra_headers = response[2] if len(response) > 2 else {}
            else:
                payload, status, extra_headers = response, 200, {}

            if count_usage and 200 <= status < 300:
                updated = db.increment_usage(g.account_id, "hops")
                extra_headers = dict(extra_headers or {})
                extra_headers["X-Gate-Usage-Hops"] = str(updated["hops"])
                extra_headers["X-Gate-Usage-Limit"] = str(db.hop_limit(g.plan))
                extra_headers["X-Gate-Plan"] = g.plan
            elif 200 <= status < 300:
                extra_headers = dict(extra_headers or {})
                usage = usage_payload(g.account_id, g.plan)
                extra_headers["X-Gate-Usage-Hops"] = str(usage["hops"])
                extra_headers["X-Gate-Usage-Limit"] = str(usage["hop_limit"])
                extra_headers["X-Gate-Plan"] = g.plan

            if isinstance(payload, dict):
                return jsonify(payload), status, extra_headers
            return payload, status, extra_headers

        return wrapped

    if view is not None:
        return decorator(view)
    return decorator


# ── Web pages ────────────────────────────────────────────────────────────────


def _keep():
    try:
        from gate import keep as keep_mod
    except ImportError:
        import keep as keep_mod
    return keep_mod


def _checkout_surface() -> dict:
    """Which commercial doors are armed. Booleans only — no price ids or secrets."""
    diligence_env = (os.getenv("STRIPE_DILIGENCE_PRICE_ID") or "").strip()
    install_env = (os.getenv("STRIPE_INSTALL_PRICE_ID") or "").strip()
    return {
        "secret_key": bool(stripe.api_key),
        "webhook": bool(STRIPE_WEBHOOK_SECRET),
        "install_price": bool(install_env),
        "diligence_price": bool(diligence_env),
        "diligence_aliases_install": bool(diligence_env and install_env and diligence_env == install_env),
        "weld_price": bool(STRIPE_WELD_PRICE_ID),
        "floor_price": bool(STRIPE_FLOOR_PRICE_ID),
        "bind_room_payment_link": bool(BIND_ROOM_PAYMENT_LINK),
        "operator_checkout": bool(stripe.api_key and STRIPE_WELD_PRICE_ID and STRIPE_FLOOR_PRICE_ID),
        "notify_webhook": bool((os.getenv("GATE_NOTIFY_WEBHOOK") or "").strip()),
        "notify_email": bool(notify.configured().get("email")),
    }


def _checkout_gaps() -> list[str]:
    surface = _checkout_surface()
    gaps = []
    if not x402_challenge_mod.payto_configured():
        gaps.append("x402_payto")
    if not (surface["secret_key"] and surface["install_price"]):
        gaps.append("install_checkout")
    if not (surface["secret_key"] and surface["diligence_price"]):
        gaps.append("diligence_checkout")
    if surface["diligence_aliases_install"]:
        gaps.append("diligence_price_aliases_install")
    if not surface["operator_checkout"]:
        gaps.append("operator_checkout")
    if not surface["webhook"]:
        gaps.append("stripe_webhook")
    if not (surface["notify_webhook"] or surface["notify_email"]):
        gaps.append("paid_order_notify")
    return gaps


@app.route("/health")
def health():
    velaru_ok = False
    try:
        r = velaru_request("GET", "/health", timeout=10, params={"format": "json"})
        velaru_ok = r.status_code == 200
    except requests.RequestException:
        pass
    pub = advertised_url()
    local = public_url_mod.is_local_url(pub)
    https_ok = public_url_mod.public_ok(pub)
    db_path = os.getenv("GATE_DB_PATH", "./gate.db")
    ephemeral_db = public_url_mod.db_path_is_ephemeral(db_path)
    payload = {
        "status": "ok",
        "service": "gate-api",
        "velaru_reachable": velaru_ok,
        "velaru_base": VELARU_BASE,
        "public_url": pub,
        "local": local,
        "https": https_ok,
        "ephemeral_db": ephemeral_db,
        "dev_mode": GATE_DEV_MODE,
        "listings": f"{pub}/.well-known/listings.json",
        "keep": _keep().catalog(),
        "mcp": f"{pub}/mcp",
        "bind_room": f"{pub}/bind-room",
        "diligence": f"{pub}/diligence",
        "operator": f"{pub}/operator",
        "bound": f"{pub}/bound",
        "only": f"{pub}/only",
        "floor": f"{pub}/floor",
        "this": f"{pub}/this",
        "capture": f"{pub}/capture",
        "scanner": f"{pub}/scanner",
        "uplink": f"{pub}/uplink",
        "inhabitant": f"{pub}/inhabitant",
        "afterward": f"{pub}/afterward",
        "mass": f"{pub}/mass",
        "refusal": f"{pub}/refusal",
        "tattoo": f"{pub}/tattoo",
        "x402": {
            "configured": bool(x402_challenge_mod.payto_configured()),
            # Ready = CDP credentials present. Do not leak key ids / lengths.
            "facilitator_ready": bool(x402_facilitator_mod.facilitator_ready()),
            "placeholder_rejected": bool(x402_challenge_mod.payto_debug().get("placeholder_rejected")),
            "gaps": x402_agent_demo_mod.config_status(
                payto_configured=bool(x402_challenge_mod.payto_configured()),
                facilitator_ready=bool(x402_facilitator_mod.facilitator_ready()),
                placeholder_rejected=bool(
                    x402_challenge_mod.payto_debug().get("placeholder_rejected")
                ),
            ).get("gaps"),
            "dogfood": f"{pub}/demo/x402/agent",
            "mouth": f"{pub}/x402-mouth",
        },
        "checkout": _checkout_surface(),
        "issuing_mouth": {
            "enabled": bool(issuing_mouth_mod.issuing_enabled()),
            "money_real": bool(issuing_mouth_mod.config().get("money_real")),
            "webhook": f"{pub}/v1/issuing/authorization",
            "dogfood": f"{pub}/demo/issuing/mouth",
        },
        "sink_mouth": {
            "enabled": bool(sink_mouth_mod.sink_enabled()),
            "money_real": False,
            "webhook": f"{pub}/v1/sink/oct",
            "dogfood": f"{pub}/demo/sink/mouth",
            "page": f"{pub}/sink-mouth",
        },
    }
    prod_public = (not local) and https_ok
    if GATE_DEV_MODE:
        status_code = 200
    elif not prod_public:
        payload["status"] = "not_public"
        payload["message"] = "GATE_PUBLIC_URL is still local/http. Set https origin or rely on RENDER_EXTERNAL_URL."
        status_code = 503
    else:
        payload["status"] = "ok" if velaru_ok and not ephemeral_db else "degraded"
        gaps = _checkout_gaps()
        if gaps:
            payload["status"] = "degraded"
            payload["checkout_gaps"] = gaps
        status_code = 200
    try:
        track_record_mod.maybe_sample_pulse(
            health_ok=payload.get("status") in ("ok", "degraded"),
            velaru_ok=velaru_ok,
        )
    except Exception:
        pass
    if status_code == 503:
        return jsonify(payload), 503
    return jsonify(payload)


@app.route("/ops/orders")
def ops_orders():
    token = request.args.get("token") or request.headers.get("X-Ops-Token", "")
    if not OPS_TOKEN or token != OPS_TOKEN:
        return jsonify({"error": "unauthorized"}), 401
    rows = db.list_paid_installs()
    return jsonify(
        {
            "paid_installs": [dict(r) for r in rows],
            "slots_remaining": db.install_slots_remaining(),
            "hops_month": db.total_hops_period(),
            "accounts": db.count_accounts(),
        }
    )


@app.route("/")
def index():
    return render_template(
        "index.html",
        public_url=advertised_url(),
        velaru_base=VELARU_BASE,
        pro_price=PRO_PRICE_LABEL,
        install_price=INSTALL_PRICE_LABEL,
        install_slots=db.install_slots_remaining(),
    )


@app.route("/status")
def status_page():
    velaru_ok = False
    velaru_data = {}
    try:
        r = velaru_request("GET", "/health", timeout=10, params={"format": "json"})
        velaru_ok = r.status_code == 200
        velaru_data = r.json() if velaru_ok else {}
    except requests.RequestException:
        pass
    return render_template(
        "status.html",
        velaru_ok=velaru_ok,
        velaru_data=velaru_data,
        velaru_base=VELARU_BASE,
        accounts=db.count_accounts(),
        hops_month=db.total_hops_period(),
        installs_month=db.paid_installs_period(),
        install_slots=db.install_slots_remaining(),
        public_url=advertised_url(),
    )


@app.route("/trust")
def trust():
    return render_template(
        "trust.html",
        velaru_base=VELARU_BASE,
        public_url=advertised_url(),
        surface=public_surface_mod.surface_clock(),
    )


@app.route("/trust/corrections")
def trust_corrections():
    ledger = trust_corrections_mod.ledger()
    return render_template("corrections.html", entries=ledger["rows"], ledger=ledger)


@app.route("/v1/corrections", methods=["GET", "POST"])
def corrections_api():
    if request.method == "GET":
        return jsonify(trust_corrections_mod.ledger())
    body = request.get_json(silent=True) or {}
    try:
        rec = trust_corrections_mod.append_version(
            body.get("id") or "",
            status=body.get("status") or "",
            note=body.get("note") or "",
        )
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    return jsonify(rec)


@app.route("/trust/claims")
def trust_claims():
    return render_template("claims.html")


@app.route("/doors")
def doors_page():
    return render_template("doors.html")


@app.route("/compliance/mandate-registry")
def mandate_registry():
    base = advertised_url()
    mandates = [
        {
            "title": "Spend protocol",
            "plain": "The write a spender must hash before the mouth will honor it.",
            "href": f"{base}/.well-known/spend-protocol.json",
        },
        {
            "title": "Spend mandate",
            "plain": "Bound amount, counterparty, categories, expiry — signed before authorization.",
            "href": f"{base}/.well-known/spend-mandate.json",
        },
        {
            "title": "Restraint inventory",
            "plain": "HALT/BLOCK this mouth actually printed. Empty is honest.",
            "href": f"{base}/.well-known/restraint.json",
        },
        {
            "title": "Officer attest",
            "plain": "They hold the key. Gate verifies the receipt hash. Not a Gate-held officer key.",
            "href": f"{base}/.well-known/officer-attest.json",
        },
        {
            "title": "License fuse",
            "plain": "Fuse lookup contract for LIVE / ARMED / DEAD.",
            "href": f"{base}/.well-known/license-fuse.json",
        },
    ]
    return render_template("mandate_registry.html", mandates=mandates)


@app.route("/check")
def check_page():
    from datetime import datetime, timezone

    feed = restraint_mod.inventory(advertised_url(), limit=50)
    events = feed.get("events") or []
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    liveness = dogfood_mod.feed_liveness(
        events, generated_at=generated_at, verify_url=advertised_url() + "/check"
    )
    incidents = dogfood_mod.incident_receipts(verify_url=advertised_url() + "/check")
    return render_template(
        "check.html",
        generated_at=generated_at,
        events=events,
        incidents=incidents["rows"],
        liveness=liveness,
        fuse_sku=sku_names_mod.VELARU_FUSE,
    )


@app.route("/v1/check/liveness")
def check_liveness_api():
    from datetime import datetime, timezone

    feed = restraint_mod.inventory(advertised_url(), limit=50)
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    return jsonify(
        dogfood_mod.feed_liveness(
            feed.get("events") or [],
            generated_at=generated_at,
            verify_url=advertised_url() + "/check",
        )
    )


@app.route("/v1/incident-receipts")
def incident_receipts_api():
    return jsonify(dogfood_mod.incident_receipts(verify_url=advertised_url() + "/check"))


@app.route("/industries")
def industries_redirect():
    return redirect("/verticals", code=302)


@app.route("/verticals")
def verticals_page():
    return bind_room_demo()


@app.route("/demo/bind-room")
def bind_room_demo():
    raw = request.args.get("domain")
    selected = bind_room_demo_mod.normalize_domain(raw) if raw else "insurance"
    domain_error = None
    if raw and selected is None:
        domain_error = f"{raw!r} is not a vertical."
        selected = None
    return render_template(
        "bind_room_demo.html",
        domains=bind_room_demo_mod.catalog(),
        selected=selected,
        domain_error=domain_error,
        allowed=sorted(bind_room_demo_mod.DOMAINS.keys()),
    ), (400 if domain_error else 200)


@app.route("/demo/bind-room/run", methods=["POST"])
def bind_room_demo_run():
    payload = request.get_json(silent=True) or {}
    status, body = bind_room_demo_mod.run(
        domain=payload.get("domain") or request.args.get("domain"),
        company=payload.get("company"),
        public_url=advertised_url(),
    )
    return jsonify(body), status


@app.route("/demo/bind-room/hearback", methods=["POST"])
def bind_room_demo_hearback():
    payload = request.get_json(silent=True) or {}
    status, body = readback_mod.hearback(
        domain=payload.get("domain") or request.args.get("domain"),
        company=payload.get("company"),
    )
    return jsonify(body), status


@app.route("/demo/bind-room/confirm", methods=["POST"])
def bind_room_demo_confirm():
    payload = request.get_json(silent=True) or {}
    status, body = readback_mod.confirm(
        domain=payload.get("domain") or request.args.get("domain"),
        company=payload.get("company"),
        confirm_token=payload.get("confirm_token"),
        public_url=advertised_url(),
    )
    return jsonify(body), status


@app.route("/demo/bind-room/domains.json")
def bind_room_demo_domains():
    return jsonify(
        {
            "spec": bind_room_demo_mod.SPEC,
            "domains": bind_room_demo_mod.catalog(),
            "aliases": bind_room_demo_mod.ALIASES,
        }
    )


@app.route("/verify", strict_slashes=False)
def verify_redirect():
    """On-site stranger check. Query string prefills the form; it does not bounce off-site."""
    try:
        from gate import seal_anchor as seal_anchor_mod
    except ImportError:
        import seal_anchor as seal_anchor_mod
    return render_template(
        "verify.html",
        velaru_verify=VELARU_VERIFY,
        unanchored=seal_anchor_mod.unanchored_banner(),
    )


@app.route("/build", strict_slashes=False)
def build_page():
    try:
        from gate import seal_anchor as seal_anchor_mod
        from gate import evidence_log as evidence_log_mod
        from gate import build_identity as build_identity_mod
    except ImportError:
        import seal_anchor as seal_anchor_mod
        import evidence_log as evidence_log_mod
        import build_identity as build_identity_mod
    rows = db.with_clearance_stamps(db.list_bind_events_chronological())
    leaves = evidence_log_mod.log_from_rows(rows)
    head = evidence_log_mod.signed_tree_head(leaves)
    snap = build_identity_mod.snapshot(public_url=advertised_url(), tree_head=head)
    return render_template(
        "build.html",
        unanchored=seal_anchor_mod.unanchored_banner(),
        snap=snap,
    )


@app.route("/regulator")
def regulator_page():
    """Regulator / policy-staff verify surface — not commercial."""
    desk = regulator_mod.manifest(advertised_url())
    return render_template(
        "regulator.html",
        public_url=advertised_url(),
        surface=public_surface_mod.surface_clock(),
        naic_asks=desk["naic_asks"],
        hmt=desk["hmt_q15"],
        docket=desk["docket"],
        live=desk["live"],
        prefill=(request.args.get("event_id") or "").strip(),
    )


@app.route("/.well-known/regulator.json")
def well_known_regulator():
    return jsonify(regulator_mod.manifest(advertised_url()))


@app.route("/demo/regulator/mint", methods=["POST"])
def demo_regulator_mint():
    """Mint one public NO_GO receipt for stranger E2E verify — no API key."""
    ok, msg = demo_limit.allow_demo(request)
    if not ok:
        return jsonify({"error": {"code": "rate_limited", "message": msg}}), 429
    body = request.get_json(silent=True) or {}
    blocked = fields.pii_error(body)
    if blocked:
        return blocked, 400
    try:
        out = regulator_mod.mint_sample(
            public_url=advertised_url(),
            job_id=(body.get("job_id") or None),
        )
    except RuntimeError as exc:
        return jsonify({"error": {"code": "mint_halt", "message": str(exc)}}), 503
    return jsonify(out), 200


@app.route("/v1/regulator/verify", methods=["GET", "POST"])
def regulator_verify():
    """Stranger check: receipt signature + Merkle inclusion + OTS probe."""
    if request.method == "POST":
        body = request.get_json(silent=True) or {}
        event_id = (body.get("event_id") or request.args.get("event_id") or "").strip()
    else:
        event_id = (request.args.get("event_id") or "").strip()
    out = regulator_mod.verify_bundle(public_url=advertised_url(), event_id=event_id)
    status = 200 if out.get("ok") or out.get("error") == "event_not_found" else 200
    if out.get("error") == "event_id_required":
        return jsonify(out), 400
    if out.get("error") == "event_not_found":
        return jsonify(out), 404
    return jsonify(out), status


@app.route("/record")
def record_page():
    desk = track_record_mod.manifest(advertised_url())
    return render_template(
        "record.html",
        public_url=advertised_url(),
        surface=public_surface_mod.surface_clock(),
        incidents=desk["incidents"],
        red_team=desk["red_team"],
        watch=desk["evidence_watch"],
        uptime=desk["uptime"],
        shared_failure=desk["shared_failure"],
        first_bottleneck=desk["first_bottleneck"],
        thirty_second_trust=desk["thirty_second_trust"],
        scvd=desk["scvd_invite"],
    )


@app.route("/incidents")
def incidents_alias():
    return redirect(url_for("record_page"))


@app.route("/incidents/<incident_id>")
def incident_page(incident_id: str):
    row = track_record_mod.incident_by_id(incident_id)
    if not row:
        abort(404)
    return redirect(url_for("record_page") + "#" + row["id"])


@app.route("/.well-known/record.json")
def well_known_record():
    return jsonify(track_record_mod.manifest(advertised_url()))


@app.route("/.well-known/incidents.json")
def well_known_incidents():
    return jsonify(
        {
            "spec": "gate-incidents-v1",
            "page": f"{advertised_url()}/record",
            "incidents": [dict(x) for x in track_record_mod.INCIDENTS],
        }
    )


@app.route("/.well-known/red-team.json")
def well_known_red_team():
    body = dict(track_record_mod.RED_TEAM)
    body["page"] = f"{advertised_url()}/record"
    return jsonify(body)


@app.route("/.well-known/uptime.json")
def well_known_uptime():
    body = db.pulse_summary()
    body["page"] = f"{advertised_url()}/record"
    body["health"] = f"{advertised_url()}/health"
    return jsonify(body)


@app.route("/.well-known/evidence-watch.json")
def well_known_evidence_watch():
    desk = track_record_mod.manifest(advertised_url())
    return jsonify(desk["evidence_watch"])


@app.route("/v1/evidence-watch/register", methods=["POST", "GET"])
def evidence_watch_register():
    """Self-register as an independent unpaid evidence-head watcher."""
    try:
        from gate import independent_watch as iw
    except ImportError:
        import independent_watch as iw

    if request.method == "GET":
        return jsonify(iw.manifest(advertised_url()))
    payload = request.get_json(silent=True) or {}
    out = iw.register(payload, user_agent=request.headers.get("User-Agent"))
    status = 200 if out.get("ok") else 400
    return jsonify(out), status


@app.route("/watch/evidence-head.py")
def watch_evidence_head_script():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "watch_evidence_head.py")
    with open(here, "r", encoding="utf-8") as fh:
        text = fh.read()
    return Response(text, mimetype="text/x-python")


@app.route("/watch/qusfi.py")
def watch_qusfi_script():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "watch_qusfi.py")
    with open(here, "r", encoding="utf-8") as fh:
        text = fh.read()
    return Response(text, mimetype="text/x-python")


GONE_AUDIENCE_SLUGS = frozenset({"partners"})


def _gone_410(message: str = "Gone — wholesale partner desk offline.") -> Response:
    return Response(
        message,
        status=410,
        headers={"X-Robots-Tag": "noindex, nofollow", "Cache-Control": "no-store, max-age=0"},
    )


@app.route("/partners")
@app.route("/broker-relay")
@app.route("/for/partners")
def gone_partner_surfaces():
    return _gone_410()


@app.route("/start")
def start_hub():
    plates = audiences.plate_list()
    return render_template("start.html", plates=plates, public_url=advertised_url())


@app.route("/focus")
def focus_hub():
    core = audiences.core_gtm_plates()
    return render_template("focus.html", plates=core, public_url=advertised_url())


@app.route("/for/<slug>")
def audience_plate(slug):
    if slug in GONE_AUDIENCE_SLUGS:
        return _gone_410()
    plate = audiences.get_plate(slug)
    if not plate:
        abort(404)
    return render_template(
        "audience.html",
        slug=slug,
        plate=plate,
        public_url=advertised_url(),
        contact_email=CONTACT_EMAIL,
    )


@app.route("/pitch/<slug>")
def audience_pitch(slug):
    if not audiences.get_plate(slug):
        abort(404)
    return redirect(url_for("audience_plate", slug=slug))


@app.route("/.well-known/opportunities.json")
def well_known_opportunities():
    return jsonify(audiences.opportunities_manifest(advertised_url(), CONTACT_EMAIL))


@app.route("/demo/hop", methods=["POST"])
def demo_hop():
    ok, msg = demo_limit.allow_demo(request)
    if not ok:
        return jsonify({"error": {"code": "rate_limited", "message": msg}}), 429
    body = request.get_json(silent=True) or {}
    fuse_id = (body.get("fuse_id") or "fuse_velaru_drill").strip()
    if not demo_limit.validate_demo_fuse(fuse_id):
        return jsonify({"error": {"code": "demo_fuse_only", "message": "Demo limited to public fuses."}}), 400
    data, status, extra = velaru_fuse(
        "POST", "/api/v1/fuse/hop", fuse_id=fuse_id, json={"fuse_id": fuse_id}
    )
    if isinstance(data, dict):
        data["demo"] = True
        data["signup_url"] = f"{advertised_url()}/signup"
        bound.attach(data, status, demo=True)
        if status < 500:
            receipt_card_mod.stamp_museum_hop(
                data, fuse_id=fuse_id, public_url=advertised_url()
            )
    return data, status, extra


@app.route("/demo/lookup")
def demo_lookup():
    ok, msg = demo_limit.allow_demo(request)
    if not ok:
        return jsonify({"error": {"code": "rate_limited", "message": msg}}), 429
    fuse_id = request.args.get("fuse_id", "fuse_velaru_drill").strip()
    if not demo_limit.validate_demo_fuse(fuse_id):
        return jsonify({"error": {"code": "demo_fuse_only", "message": "Demo limited to public fuses."}}), 400
    data, status, extra = velaru_fuse(
        "GET", "/api/v1/fuse/lookup", fuse_id=fuse_id, params={"fuse_id": fuse_id}
    )
    if isinstance(data, dict):
        data["demo"] = True
    return data, status, extra


def _demo_gate():
    ok, msg = demo_limit.allow_demo(request)
    if not ok:
        return None, (jsonify({"error": {"code": "rate_limited", "message": msg}}), 429)
    return True, None


def run_welded_act(fuse_id: str, action: str):
    """Clearance permit only. Gate never executes the irreversible write here.

    `acted` means clearance would allow the exclusive door to proceed — not that
    money left or a bind committed. `write_executed` is always false from Gate.
    """
    hop, status, extra = velaru_fuse("POST", "/api/v1/fuse/hop", fuse_id=fuse_id, json={"fuse_id": fuse_id})
    extra = dict(extra or {})
    extra["X-Gate-Closed-World"] = "1"
    extra["X-Gate-Write-Executed"] = "0"

    if status >= 500 or (isinstance(hop, dict) and hop.get("halt")):
        if isinstance(hop, dict):
            hop["acted"] = False
            hop["write_executed"] = False
            hop["side_effect"] = False
            hop["clearance_only"] = True
            hop["action"] = action
            hop["welded"] = True
            hop["closed_world"] = True
            bound.attach(hop, status, closed_world=True)
        return hop, status, extra

    allowed = bool(isinstance(hop, dict) and hop.get("verdict") is True)
    result = {
        "spec": "gate-welded-act-v2",
        "welded": True,
        "closed_world": True,
        "clearance_only": True,
        "side_effect": False,
        "write_executed": False,
        "action": action,
        "acted": allowed,
        "clearance_allows": allowed,
        "halt": not allowed,
        "fuse_id": fuse_id,
        "hop": hop,
        "message": (
            "Clearance permit — hop LIVE/verdict true. Gate did not execute the write. "
            "Exclusive door (worker/Gosu) must enforce; bypass is out of protocol."
            if allowed
            else "Clearance refuse — DEAD or verdict false. No side door. write_executed=false."
        ),
        "their_production": False,
    }
    extra["X-Gate-Acted"] = "1" if allowed else "0"
    bound.attach(result, 200, closed_world=True)
    return result, 200, extra


@app.route("/demo/act", methods=["POST"])
def demo_act():
    _, err = _demo_gate()
    if err:
        return err
    body = request.get_json(silent=True) or {}
    fuse_id = (body.get("fuse_id") or "fuse_velaru_drill").strip()
    action = (body.get("action") or "demo").strip()[:128]
    if not demo_limit.validate_demo_fuse(fuse_id):
        return jsonify({"error": {"code": "demo_fuse_only", "message": "Demo limited to public fuses."}}), 400
    data, status, extra = run_welded_act(fuse_id, action)
    if isinstance(data, dict):
        data["demo"] = True
        data["signup_url"] = f"{advertised_url()}/signup"
        bound.attach(data, status, demo=True, closed_world=True)
    return data, status, extra


def _pas_incoming():
    raw = request.get_json(silent=True) or {}
    blocked = fields.pii_error(raw)
    if blocked:
        return None, blocked, 400
    return fields.allowlist_pas(raw), None, 200


def _verify_from(hop):
    if not isinstance(hop, dict):
        return None
    return hop.get("verify_url") or hop.get("restraint_permalink")


def _redeem_url() -> str:
    return f"{advertised_url()}/v1/pas/bind-ticket/redeem"


def _order_dict(order) -> dict | None:
    if order is None:
        return None
    return dict(order)


def _commit_bind_room_spend(order) -> dict | None:
    return bind_room_mod.commit_paid_order(
        _order_dict(order),
        redeem_url=_redeem_url(),
    )


def _finalize_spend_plan(
    plan: dict,
    *,
    fuse_id: str,
    job_id: str | None,
    hop_d: dict,
    status: int,
    extra: dict,
    account_id,
    charge_id: str | None,
    epoch_meta: dict | None,
    decision: str,
    acted: bool,
    spend_write: dict | None = None,
    license_id: str | None = None,
    counterpart: dict | None = None,
    high_stakes: bool = False,
):
    jid = (job_id or "").strip() or None
    fp = spend_protocol_mod.fingerprint(spend_write)
    if acted and not jid:
        acted = False
        decision = "HALT"
        plan["allow_bind"] = False
        if "bind_allowed" in plan:
            plan["bind_allowed"] = False
        plan["halt"] = True
        plan["reason"] = plan.get("reason") or "job_id_required_for_ticket"
    if acted and not fp:
        acted = False
        decision = "HALT"
        plan["allow_bind"] = False
        if "bind_allowed" in plan:
            plan["bind_allowed"] = False
        plan["halt"] = True
        plan["reason"] = plan.get("reason") or spend_protocol_mod.REASON_NOT_IN_PROTOCOL
    cp = counterpart if isinstance(counterpart, dict) else counterpart_mod.parse({})
    if acted and not cp.get("ok"):
        acted = False
        decision = "HALT"
        plan["allow_bind"] = False
        if "bind_allowed" in plan:
            plan["bind_allowed"] = False
        plan["halt"] = True
        plan["reason"] = cp.get("reason") or counterpart_mod.REASON_REQUIRED
    parent = license_fuse_mod.presented(license_id)
    plan["license_fuse"] = license_fuse_mod.snapshot(parent.get("license_id"))
    # License parent halt always wins as the named reason when fused+not LIVE,
    # even if epoch already halted — otherwise reason goes missing on polluted jobs.
    if parent.get("fused") and not parent.get("ok"):
        acted = False
        decision = "HALT"
        plan["allow_bind"] = False
        if "bind_allowed" in plan:
            plan["bind_allowed"] = False
        plan["halt"] = True
        plan["reason"] = parent.get("reason") or license_fuse_mod.REASON_NOT_LIVE
    elif epoch_meta and epoch_meta.get("locked"):
        acted = False
        decision = "HALT"
        plan["allow_bind"] = False
        if "bind_allowed" in plan:
            plan["bind_allowed"] = False
        plan["halt"] = True
        plan["reason"] = plan.get("reason") or epoch_meta.get("reason") or "prior_halt_requires_charge"
    if plan.get("halt") and plan.get("reason") and isinstance(hop_d, dict):
        hop_d.setdefault("reason", plan["reason"])
    cid = epoch_mod.normalize_charge_id(charge_id)
    event_id = db.record_bind_event(
        fuse_id=fuse_id,
        job_id=jid,
        account_id=account_id,
        decision=decision,
        acted=acted,
        verify_url=_verify_from(hop_d),
        hop=hop_d or None,
        charge_id=cid,
    )
    row = db.get_bind_event(event_id) or {}
    ticket_pack = None
    if acted:
        ticket_pack = ticket_mod.issue(
            job_id=jid,
            fuse_id=fuse_id,
            event_id=event_id,
            receipt_hash=row.get("receipt_hash"),
            redeem_url=_redeem_url(),
            spend_write=spend_write,
            license_id=parent.get("license_id"),
            counterpart=cp,
        )
        if ticket_pack:
            plan["bind_ticket"] = ticket_pack["bearer"]
    ticket_mod.stamp(
        plan,
        ticket_public=(ticket_pack or {}).get("public") if ticket_pack else None,
        epoch=epoch_meta,
        redeem_url=_redeem_url(),
    )
    plan["spend_protocol"] = {
        "spec": spend_protocol_mod.SPEC,
        "write": spend_write,
        "fingerprint": fp,
        "spec_url": f"{advertised_url()}/.well-known/spend-protocol.json",
    }
    plan["event_id"] = event_id
    if (decision or "").upper() in ("BLOCK", "HALT", "HOLD"):
        plan["evidence_packet"] = f"{advertised_url()}/.well-known/evidence-packet/{event_id}.json"
    letter = inhabitant_mod.for_event(row, advertised_url())
    plan["inhabitant"] = letter
    plan["inhabitant_url"] = letter["page"]
    extra["X-Gate-Allow-Bind"] = "1" if (plan.get("allow_bind") or plan.get("bind_allowed")) else "0"
    extra["X-Gate-Ticket-TTL"] = str(ticket_mod.ttl_seconds())
    extra["X-Gate-Event-Id"] = event_id
    extra["X-Gate-Inhabitant"] = letter["page"]
    out_status = status if status >= 500 else 200
    bound.attach(plan, out_status)
    breaker = circuit_breaker_mod.evaluate(
        db.list_bind_events(account_id, limit=200),
        fuse_id,
    )
    plan["circuit_breaker"] = breaker
    if breaker.get("open"):
        plan["safe_mode"] = safe_mode_mod.snapshot(reason="circuit_open")
        plan["halt"] = True
        if plan.get("result") == "ALLOW":
            plan["result"] = "HOLD"
    elif (decision or "").upper() in ("HOLD", "HALT"):
        plan["safe_mode"] = safe_mode_mod.snapshot(reason=decision)
    vote = triple_vote_mod.grade(
        hop=hop_d if isinstance(hop_d, dict) else {},
        plan=plan,
        breaker=breaker,
    )
    plan["triple_vote"] = vote
    if high_stakes and not vote.get("agreed"):
        votes = set((vote.get("votes") or {}).values())
        plan["bind_allowed"] = False
        if "allow_bind" in plan:
            plan["allow_bind"] = False
        if "BLOCK" in votes:
            plan["result"] = "BLOCK"
            plan["halt"] = True
        else:
            plan["result"] = "HOLD"
    return plan, out_status, extra


def _num(value):
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def run_policycenter_pre_bind(body: dict, account_id=None):
    fuse_id = (body.get("fuse_id") or "fuse_velaru_drill").strip()
    job_id = (str(body.get("job_id") or "")).strip()
    hop, status, extra = velaru_fuse(
        "POST", "/api/v1/fuse/hop", fuse_id=fuse_id or None, json={"fuse_id": fuse_id}
    )
    extra = dict(extra or {})
    hop_d = hop if isinstance(hop, dict) else {}
    hop_d, epoch_meta = epoch_mod.apply(
        job_id=job_id, hop=hop_d, charge_id=body.get("charge_id")
    )
    plan = weld.policycenter_plan(job_id, hop_d, status, body.get("issue_type"))
    plan["fuse_id"] = fuse_id
    spend_write = spend_protocol_mod.intended_policycenter(
        job_id=job_id,
        action=body.get("action"),
        method=body.get("method"),
        path=body.get("path") or body.get("bind_path"),
        bind_path=body.get("bind_path"),
    )
    if plan.get("allow_bind") and spend_write is None:
        plan["allow_bind"] = False
        plan["halt"] = True
        plan["next"] = None
        plan["reason"] = spend_protocol_mod.REASON_NOT_IN_PROTOCOL
    decision = "ALLOW" if plan.get("allow_bind") else ("HALT" if hop_d.get("halt") else "BLOCK")
    return _finalize_spend_plan(
        plan,
        fuse_id=fuse_id,
        job_id=job_id,
        hop_d=hop_d,
        status=status,
        extra=extra,
        account_id=account_id,
        charge_id=body.get("charge_id"),
        epoch_meta=epoch_meta,
        decision=decision,
        acted=bool(plan.get("allow_bind")),
        spend_write=spend_write,
        license_id=body.get("license_id"),
        counterpart=counterpart_mod.parse(body),
    )


def run_mga_authority(body: dict, account_id=None):
    fuse_id = (body.get("fuse_id") or "fuse_velaru_drill").strip()
    hop, status, extra = velaru_fuse(
        "POST", "/api/v1/fuse/hop", fuse_id=fuse_id or None, json={"fuse_id": fuse_id}
    )
    extra = dict(extra or {})
    hop_d = hop if isinstance(hop, dict) else {}
    job_id = (str(body.get("job_id") or "")).strip()
    hop_d, epoch_meta = epoch_mod.apply(
        job_id=job_id, hop=hop_d, charge_id=body.get("charge_id")
    )
    plan = weld.mga_authority(
        hop_d,
        status,
        premium=_num(body.get("premium")),
        authority_limit=_num(body.get("authority_limit")),
        line=body.get("line"),
        state=body.get("state"),
        allowed_lines=body.get("allowed_lines") if isinstance(body.get("allowed_lines"), list) else None,
        allowed_states=body.get("allowed_states") if isinstance(body.get("allowed_states"), list) else None,
        mga_contract_terminated=body.get("mga_contract_terminated"),
        commissioner_notice_within_30_days=body.get("commissioner_notice_within_30_days"),
    )
    plan["fuse_id"] = fuse_id
    plan["job_id"] = job_id or None
    if plan.get("reasons"):
        hop_d["constraint_reasons"] = plan["reasons"]
    spend_write = spend_protocol_mod.intended_mga(job_id=job_id)
    return _finalize_spend_plan(
        plan,
        fuse_id=fuse_id,
        job_id=job_id,
        hop_d=hop_d,
        status=status,
        extra=extra,
        account_id=account_id,
        charge_id=body.get("charge_id"),
        epoch_meta=epoch_meta,
        decision=plan.get("result") or "BLOCK",
        acted=bool(plan.get("bind_allowed")),
        spend_write=spend_write,
        license_id=body.get("license_id"),
        counterpart=counterpart_mod.parse(body),
        high_stakes=bool(body.get("high_stakes")),
    )


def run_duckcreek_pre_bind(body: dict, account_id=None):
    fuse_id = (body.get("fuse_id") or "fuse_velaru_drill").strip()
    job_id = (str(body.get("job_id") or "")).strip()
    hop, status, extra = velaru_fuse(
        "POST", "/api/v1/fuse/hop", fuse_id=fuse_id or None, json={"fuse_id": fuse_id}
    )
    extra = dict(extra or {})
    hop_d = hop if isinstance(hop, dict) else {}
    hop_d, epoch_meta = epoch_mod.apply(
        job_id=job_id, hop=hop_d, charge_id=body.get("charge_id")
    )
    plan = weld.duckcreek_plan(job_id, hop_d, status)
    plan["fuse_id"] = fuse_id
    spend_write = spend_protocol_mod.intended_duckcreek(job_id=job_id)
    decision = "ALLOW" if plan.get("allow_bind") else ("HALT" if hop_d.get("halt") else "BLOCK")
    return _finalize_spend_plan(
        plan,
        fuse_id=fuse_id,
        job_id=job_id,
        hop_d=hop_d,
        status=status,
        extra=extra,
        account_id=account_id,
        charge_id=body.get("charge_id"),
        epoch_meta=epoch_meta,
        decision=decision,
        acted=bool(plan.get("allow_bind")),
        spend_write=spend_write,
        license_id=body.get("license_id"),
        counterpart=counterpart_mod.parse(body),
    )


@app.route("/demo/pas/bind-check", methods=["POST"])
def demo_pas_bind_check():
    _, err = _demo_gate()
    if err:
        return err
    body, blocked, code = _pas_incoming()
    if blocked:
        return blocked, code
    data, status, extra = velaru_fuse("POST", "/pas/v1/bind-check/demo", json=body)
    if isinstance(data, dict):
        data["demo"] = True
        data["signup_url"] = f"{advertised_url()}/signup"
        data["listing"] = f"{advertised_url()}/.well-known/listings.json"
        data["bind_room"] = f"{advertised_url()}/bind-room"
        bound.attach(data, status, demo=True)
    return data, status, extra


@app.route("/demo/pas/policycenter/pre-bind", methods=["POST"])
def demo_pc_pre_bind():
    _, err = _demo_gate()
    if err:
        return err
    body, blocked, code = _pas_incoming()
    if blocked:
        return blocked, code
    fuse_id = (body.get("fuse_id") or "fuse_velaru_drill").strip()
    if not demo_limit.validate_demo_fuse(fuse_id):
        return {"error": {"code": "demo_fuse_only"}}, 400
    body["fuse_id"] = fuse_id
    data, status, extra = run_policycenter_pre_bind(body)
    if isinstance(data, dict):
        data["demo"] = True
        bound.attach(data, status, demo=True)
    return data, status, extra


def _redeem_ticket_view(*, demo: bool = False):
    raw = request.get_json(silent=True) or {}
    blocked = fields.pii_error(raw)
    if blocked:
        return blocked, 400
    body = fields.allowlist_pas(raw)
    result = ticket_mod.redeem(
        ticket_id=str(body.get("ticket_id") or ""),
        token=str(body.get("token") or ""),
        job_id=str(body.get("job_id") or ""),
        method=str(body.get("method") or ""),
        path=str(body.get("path") or ""),
        spend_fingerprint=str(body.get("spend_fingerprint") or ""),
        spend_kind=str(body.get("spend_kind") or "") or None,
        now=str(body.get("now") or ""),
        license_id=str(body.get("license_id") or "") or None,
        counterpart=counterpart_mod.parse(body),
    )
    if isinstance(result, dict):
        result["demo"] = demo
        bound.attach(result, 200 if result.get("ok") else 403, demo=demo)
    return result, 200 if result.get("ok") else 403


def _license_body():
    raw = request.get_json(silent=True) or {}
    blocked = fields.pii_error(raw)
    if blocked:
        return None, blocked, 400
    return fields.allowlist_pas(raw), None, 200


def _license_caller_account(demo: bool) -> str | None:
    """Owner principal for license ops: the authenticated account, never for demo."""
    if demo:
        return None
    return getattr(g, "account_id", None)


def _license_charge_view(license_id: str, *, demo: bool = False):
    body, blocked, code = _license_body()
    if blocked:
        return blocked, code
    result = license_fuse_mod.charge(
        license_id=license_id,
        charge_id=(body or {}).get("charge_id"),
        account_id=_license_caller_account(demo),
    )
    if isinstance(result, dict):
        result["demo"] = demo
        bound.attach(result, 200 if result.get("ok") else 403, demo=demo)
    return result, 200 if result.get("ok") else 403


def _license_dead_view(license_id: str, *, demo: bool = False):
    raw = request.get_json(silent=True) or {}
    if raw:
        blocked = fields.pii_error(raw)
        if blocked:
            return blocked, 400
    result = license_fuse_mod.dead(
        license_id=license_id,
        account_id=_license_caller_account(demo),
    )
    if isinstance(result, dict):
        result["demo"] = demo
        bound.attach(result, 200 if result.get("ok") else 403, demo=demo)
    return result, 200 if result.get("ok") else 403


def _license_snapshot_view(license_id: str, *, demo: bool = False):
    lid = license_fuse_mod.normalize_id(license_id)
    if not lid:
        payload = {"ok": False, "halt": True, "reason": license_fuse_mod.REASON_INVALID, "demo": demo}
        bound.attach(payload, 400, demo=demo)
        return payload, 400
    snap = license_fuse_mod.snapshot(lid)
    snap["ok"] = True
    snap["demo"] = demo
    bound.attach(snap, 200, demo=demo)
    return snap, 200


@app.route("/demo/pas/licenses/<license_id>/charge", methods=["POST"])
def demo_license_charge(license_id):
    _, err = _demo_gate()
    if err:
        return err
    return _license_charge_view(license_id, demo=True)


@app.route("/demo/pas/licenses/<license_id>/dead", methods=["POST"])
def demo_license_dead(license_id):
    _, err = _demo_gate()
    if err:
        return err
    return _license_dead_view(license_id, demo=True)


@app.route("/demo/pas/licenses/<license_id>", methods=["GET"])
def demo_license_snapshot(license_id):
    _, err = _demo_gate()
    if err:
        return err
    return _license_snapshot_view(license_id, demo=True)


@app.route("/demo/pas/bind-ticket/redeem", methods=["POST"])
def demo_bind_ticket_redeem():
    _, err = _demo_gate()
    if err:
        return err
    return _redeem_ticket_view(demo=True)


@app.route("/demo/pas/mga-authority", methods=["POST"])
def demo_mga_authority():
    _, err = _demo_gate()
    if err:
        return err
    body, blocked, code = _pas_incoming()
    if blocked:
        return blocked, code
    fuse_id = (body.get("fuse_id") or "fuse_velaru_drill").strip()
    if not demo_limit.validate_demo_fuse(fuse_id):
        return {"error": {"code": "demo_fuse_only"}}, 400
    body["fuse_id"] = fuse_id
    data, status, extra = run_mga_authority(body)
    if isinstance(data, dict):
        data["demo"] = True
        bound.attach(data, status, demo=True)
    return data, status, extra


@app.route("/demo/pas/duckcreek/pre-bind", methods=["POST"])
def demo_dc_pre_bind():
    _, err = _demo_gate()
    if err:
        return err
    body, blocked, code = _pas_incoming()
    if blocked:
        return blocked, code
    fuse_id = (body.get("fuse_id") or "fuse_velaru_drill").strip()
    if not demo_limit.validate_demo_fuse(fuse_id):
        return {"error": {"code": "demo_fuse_only"}}, 400
    body["fuse_id"] = fuse_id
    data, status, extra = run_duckcreek_pre_bind(body)
    if isinstance(data, dict):
        data["demo"] = True
        bound.attach(data, status, demo=True)
    return data, status, extra


@app.route("/.well-known/gate.json")
def well_known_gate():
    return jsonify(
        {
            "name": "Gate API",
            "description": (
                "Clearance before irreversible withdraw, payout, and bind. "
                "Fail closed under uncertainty. Weld + management + bps. "
                "Licensed operators. Metered fuse hop. Independent verify."
            ),
            "formula": (
                "Own permission on irreversible acts for any power that needs it — "
                "clearance fails closed; the DENY is the product, not narrative."
            ),
            "version": "1.0.0",
            "openapi": f"{advertised_url()}/openapi.json",
            "already_built": f"{advertised_url()}/.well-known/already-built.json",
            "signup": f"{advertised_url()}/signup",
            "install": f"{advertised_url()}/install",
            "bind_room": f"{advertised_url()}/bind-room",
            "bind_room_job": f"{advertised_url()}/bind-room/job.json",
            "operator": f"{advertised_url()}/operator",
            "register": f"{advertised_url()}/register",
            "register_manifest": f"{advertised_url()}/.well-known/register.json",
            "operator_invoice": f"{advertised_url()}/.well-known/operator.json",
            "bound": f"{advertised_url()}/bound",
            "only": f"{advertised_url()}/only",
            "floor": f"{advertised_url()}/floor",
            "this": f"{advertised_url()}/this",
            "capture": f"{advertised_url()}/capture",
            "scanner": f"{advertised_url()}/scanner",
            "uplink": f"{advertised_url()}/uplink",
            "inhabitant": f"{advertised_url()}/inhabitant",
            "afterward": f"{advertised_url()}/afterward",
            "bound_answer": f"{advertised_url()}/.well-known/bound-answer.json",
            "exclusive_timing": f"{advertised_url()}/.well-known/exclusive-timing.json",
            "stakes": f"{advertised_url()}/.well-known/floor.json",
            "particular": f"{advertised_url()}/.well-known/particular.json",
            "inhabitant_manifest": f"{advertised_url()}/.well-known/inhabitant.json",
            "afterward_manifest": f"{advertised_url()}/.well-known/afterward.json",
            "verify_engine": "https://velaru.xyz/verify",
            "verify": f"{advertised_url()}/verify",
            "build": f"{advertised_url()}/.well-known/build.json",
            "receipt_keys": f"{advertised_url()}/.well-known/receipt-keys.json",
            "demo_hop": f"{advertised_url()}/demo/hop",
            "demo_act": f"{advertised_url()}/demo/act",
            "demo_pas": f"{advertised_url()}/demo/pas/bind-check",
            "ocsp": f"{advertised_url()}/v1/fuse/lookup",
            "act": f"{advertised_url()}/v1/act",
            "pas_bind": f"{advertised_url()}/v1/pas/bind-check",
            "policycenter_pre_bind": f"{advertised_url()}/v1/pas/policycenter/pre-bind",
            "mga_authority": f"{advertised_url()}/v1/pas/mga-authority",
            "mcp": f"{advertised_url()}/mcp",
            "mcp_discovery": f"{advertised_url()}/.well-known/mcp.json",
            "ard": f"{advertised_url()}/.well-known/ard.json",
            "ai_catalog": f"{advertised_url()}/.well-known/ai-catalog.json",
            "x402": f"{advertised_url()}/.well-known/x402.json",
            "listings": f"{advertised_url()}/.well-known/listings.json",
            "counterfactual_spend": f"{advertised_url()}/.well-known/counterfactual-spend.json",
            "kappa_register": f"{advertised_url()}/.well-known/kappa.json",
            "schism": f"{advertised_url()}/.well-known/schism.json",
            "positioning": f"{advertised_url()}/.well-known/positioning.json",
            "action_os": f"{advertised_url()}/.well-known/action-os.json",
            "action_os_page": f"{advertised_url()}/action-os",
            "scorecard": f"{advertised_url()}/.well-known/scorecard.json",
            "scorecard_page": f"{advertised_url()}/scorecard",
            "family": f"{advertised_url()}/.well-known/family.json",
            "family_page": f"{advertised_url()}/family",
            "production_skin": f"{advertised_url()}/.well-known/production-skin.json",
            "proof_suite": f"{advertised_url()}/.well-known/proof-suite.json",
            "science_pri": f"{advertised_url()}/.well-known/science-pri.json",
            "science_page": f"{advertised_url()}/science",
            "legal": f"{advertised_url()}/.well-known/legal.json",
            "privacy": f"{advertised_url()}/privacy",
            "terms": f"{advertised_url()}/terms",
            "runbook": f"{advertised_url()}/.well-known/runbook.json",
            "runbook_page": f"{advertised_url()}/runbook",
            "dogfood": f"{advertised_url()}/dogfood",
            "production_weld": f"{advertised_url()}/production-weld",
            "live": f"{advertised_url()}/live",
            "live_json": f"{advertised_url()}/.well-known/live.json",
            "record": f"{advertised_url()}/record",
            "record_json": f"{advertised_url()}/.well-known/record.json",
            "incidents_json": f"{advertised_url()}/.well-known/incidents.json",
            "uptime_json": f"{advertised_url()}/.well-known/uptime.json",
            "red_team_json": f"{advertised_url()}/.well-known/red-team.json",
            "evidence_watch": f"{advertised_url()}/.well-known/evidence-watch.json",
            "canary": f"{advertised_url()}/.well-known/canary.json",
            "canary_report": f"{advertised_url()}/v1/canary/bypass",
            "rail_truth": f"{advertised_url()}/.well-known/rail-truth.json",
            "qusfi": f"{advertised_url()}/.well-known/qusfi.json",
            "crin": f"{advertised_url()}/.well-known/crin.json",
            "jdx": f"{advertised_url()}/.well-known/jdx.json",
            "iid": f"{advertised_url()}/.well-known/iid.json",
            "gsib": f"{advertised_url()}/.well-known/gsib.json",
            "ires": f"{advertised_url()}/.well-known/ires.json",
            "pdeal": f"{advertised_url()}/.well-known/pdeal.json",
            "fail": f"{advertised_url()}/.well-known/fail.json",
            "far405": f"{advertised_url()}/.well-known/far405.json",
            "chips": f"{advertised_url()}/.well-known/chips.json",
            "chaps": f"{advertised_url()}/.well-known/chaps.json",
            "mdb": f"{advertised_url()}/.well-known/mdb.json",
            "tree": f"{advertised_url()}/.well-known/tree.json",
            "parent": f"{advertised_url()}/.well-known/parent.json",
            "mismatch": f"{advertised_url()}/.well-known/mismatch.json",
            "conflict": f"{advertised_url()}/.well-known/conflict.json",
            "stale": f"{advertised_url()}/.well-known/stale.json",
            "open": f"{advertised_url()}/.well-known/open.json",
            "lei": f"{advertised_url()}/.well-known/lei.json",
            "exception": f"{advertised_url()}/.well-known/exception.json",
            "uk": f"{advertised_url()}/.well-known/uk.json",
            "inc": f"{advertised_url()}/.well-known/inc.json",
            "began": f"{advertised_url()}/.well-known/began.json",
            "theraplay": f"{advertised_url()}/.well-known/theraplay.json",
            "house": f"{advertised_url()}/.well-known/house.json",
            "ceded": f"{advertised_url()}/.well-known/ceded.json",
            "object": f"{advertised_url()}/.well-known/object.json",
            "file": f"{advertised_url()}/.well-known/file.json",
            "keep": f"{advertised_url()}/.well-known/keep.json",
            "qusfi_lookup": f"{advertised_url()}/v1/qusfi",
            "crin_lookup": f"{advertised_url()}/v1/crin",
            "jdx_lookup": f"{advertised_url()}/v1/jdx",
            "iid_lookup": f"{advertised_url()}/v1/iid",
            "gsib_lookup": f"{advertised_url()}/v1/gsib",
            "ires_lookup": f"{advertised_url()}/v1/ires",
            "pdeal_lookup": f"{advertised_url()}/v1/pdeal",
            "fail_lookup": f"{advertised_url()}/v1/fail",
            "far405_lookup": f"{advertised_url()}/v1/far405",
            "chips_lookup": f"{advertised_url()}/v1/chips",
            "chaps_lookup": f"{advertised_url()}/v1/chaps",
            "mdb_lookup": f"{advertised_url()}/v1/mdb",
            "tree_lookup": f"{advertised_url()}/v1/tree",
            "parent_lookup": f"{advertised_url()}/v1/parent",
            "mismatch_lookup": f"{advertised_url()}/v1/mismatch",
            "conflict_lookup": f"{advertised_url()}/v1/conflict",
            "stale_lookup": f"{advertised_url()}/v1/stale",
            "open_lookup": f"{advertised_url()}/v1/open",
            "lei_lookup": f"{advertised_url()}/v1/lei",
            "exception_lookup": f"{advertised_url()}/v1/exception",
            "uk_lookup": f"{advertised_url()}/v1/uk",
            "inc_lookup": f"{advertised_url()}/v1/inc",
            "began_lookup": f"{advertised_url()}/v1/began",
            "theraplay_lookup": f"{advertised_url()}/v1/theraplay",
            "house_lookup": f"{advertised_url()}/v1/house",
            "ceded_lookup": f"{advertised_url()}/v1/ceded",
            "object_lookup": f"{advertised_url()}/v1/object",
            "file_lookup": f"{advertised_url()}/v1/file",
            "deny_registry": f"{advertised_url()}/.well-known/deny-registry.json",
            "clear": f"{advertised_url()}/clear",
            "clear_json": f"{advertised_url()}/.well-known/clear.json",
            "clear_api": f"{advertised_url()}/v1/clear",
            "evidence_head": f"{advertised_url()}/.well-known/evidence-head.json",
            "evidence_witness": f"{advertised_url()}/.well-known/evidence-witness.json",
            "receipt": f"{advertised_url()}/.well-known/receipt/{{event_id}}.json",
            "receipt_inclusion_proof": f"{advertised_url()}/.well-known/receipt/{{event_id}}/proof.json",
            "seal": f"{advertised_url()}/seal",
            "seal_json": f"{advertised_url()}/.well-known/seal.json",
            "seal_api": f"{advertised_url()}/v1/seal",
            "seal_job": f"{advertised_url()}/v1/seal/job",
            "seal_anchor": f"{advertised_url()}/.well-known/seal-anchor.json",
            "blotter": f"{advertised_url()}/blotter",
            "blotter_api": f"{advertised_url()}/v1/blotter",
            "commit_auth": f"{advertised_url()}/.well-known/commit-auth.json",
            "spend_protocol": f"{advertised_url()}/.well-known/spend-protocol.json",
            "command_radiation": f"{advertised_url()}/.well-known/command-radiation.json",
            "license_fuse": f"{advertised_url()}/.well-known/license-fuse.json",
            "restraint": f"{advertised_url()}/.well-known/restraint.json",
            "officer_attest": f"{advertised_url()}/.well-known/officer-attest.json",
            "prefinality": f"{advertised_url()}/.well-known/prefinality.json",
            "prefinality_evaluate": f"{advertised_url()}/v1/prefinality/evaluate",
            "prefinality_demo": f"{advertised_url()}/demo/prefinality/evaluate",
            "go": f"{advertised_url()}/go",
            "go_json": f"{advertised_url()}/.well-known/go.json",
            "go_api": f"{advertised_url()}/v1/go",
            "never": f"{advertised_url()}/never",
            "never_json": f"{advertised_url()}/.well-known/never.json",
            "never_api": f"{advertised_url()}/v1/never",
            "issuing_mouth": f"{advertised_url()}/issuing-mouth",
            "issuing_mouth_json": f"{advertised_url()}/.well-known/issuing-mouth.json",
            "issuing_dogfood": f"{advertised_url()}/demo/issuing/mouth",
            "issuing_webhook": f"{advertised_url()}/v1/issuing/authorization",
            "issuing_worker": f"{advertised_url()}/sdk/issuing/worker.mjs",
            "audit_pack": f"{advertised_url()}/v1/export/audit-pack",
            "stripe_dispute_bundle": f"{advertised_url()}/v1/export/stripe-dispute",
            "snapshot_lint": f"{advertised_url()}/.well-known/snapshot-lint.json",
            "external_sth": f"{advertised_url()}/.well-known/external-sth.json",
            "encrypted_backup": f"{advertised_url()}/.well-known/backup.json",
            "policies": f"{advertised_url()}/policies/{{hash}}",
            "spend_mandate": f"{advertised_url()}/.well-known/spend-mandate.json",
            "spend_mandate_demo_bind": f"{advertised_url()}/demo/mandate/bind",
            "regulator": f"{advertised_url()}/regulator",
            "regulator_json": f"{advertised_url()}/.well-known/regulator.json",
            "regulator_mint": f"{advertised_url()}/demo/regulator/mint",
            "regulator_verify": f"{advertised_url()}/v1/regulator/verify",
            "sink_mouth": f"{advertised_url()}/sink-mouth",
            "sink_mouth_json": f"{advertised_url()}/.well-known/sink-mouth.json",
            "sink_dogfood": f"{advertised_url()}/demo/sink/mouth",
            "sink_webhook": f"{advertised_url()}/v1/sink/oct",
            "x402_mouth": f"{advertised_url()}/x402-mouth",
            "x402_mouth_json": f"{advertised_url()}/.well-known/x402-mouth.json",
            "x402_dogfood": f"{advertised_url()}/demo/x402/agent",
            "positive_clear": f"{advertised_url()}/positive-clear",
            "scenario_3": f"{advertised_url()}/scenario-3",
            "uapa_seal": f"{advertised_url()}/uapa-seal",
            "admt": f"{advertised_url()}/admt",
            "trusted_contact": f"{advertised_url()}/trusted-contact",
            "fednow_prepush": f"{advertised_url()}/fednow-prepush",
            "nacha_false_pretenses": f"{advertised_url()}/nacha-false-pretenses",
            "cl7_handoff": f"{advertised_url()}/cl7-handoff",
            "stair": f"{advertised_url()}/stair",
            "dsp_reject": f"{advertised_url()}/dsp-reject",
            "exclusion": f"{advertised_url()}/.well-known/exclusion.json?job_id={{job_id}}",
            "evidence_consistency": f"{advertised_url()}/.well-known/evidence-consistency.json?old_size={{n}}",
            "bind_ticket_redeem": f"{advertised_url()}/v1/pas/bind-ticket/redeem",
            "fail_closed": "Timeout or 5xx → HTTP 503 halt. Never treat UNREACHABLE as LIVE.",
            "charge": "DEAD→LIVE only via Velaru CHARGE webhook.",
            "sdk": {
                "python": "from gate.sdk import GateClient",
                "pip": "pip install -r requirements.txt  # sdk in-repo",
            },
            "patent": "64/124,027",
            "operator": "Nisaba LLC",
        }
    )


@app.route("/.well-known/already-built.json")
def well_known_already_built():
    """MCP + OpenAPI + x402 + CLI. Already built. Not a weld. Not a chatbot."""
    return jsonify(protocol_surface_mod.manifest(advertised_url()))


@app.route("/.well-known/mcp.json")
def well_known_mcp():
    body = listings_mod.mcp_discovery(advertised_url())
    return jsonify(body), 200, {"Content-Type": "application/mcp-server-card+json"}


@app.route("/mcp/server-card")
def mcp_server_card():
    body = listings_mod.mcp_discovery(advertised_url())
    return jsonify(body), 200, {"Content-Type": "application/mcp-server-card+json"}


@app.route("/.well-known/ard.json")
def well_known_ard():
    """ARD v0.91 normative path — see listings.ard_manifest docstring."""
    return jsonify(listings_mod.ard_manifest(advertised_url()))


@app.route("/.well-known/ai-catalog.json")
def well_known_ai_catalog():
    """Predecessor / Google-announcement path — same body as ard.json."""
    return jsonify(listings_mod.ard_manifest(advertised_url()))


@app.route("/.well-known/x402.json")
def well_known_x402():
    return jsonify(listings_mod.x402_catalog(advertised_url()))


@app.route("/.well-known/x402")
def well_known_x402_fanout():
    return jsonify(x402_challenge_mod.well_known_fanout(advertised_url()))


@app.route("/.well-known/listings.json")
def well_known_listings():
    return jsonify(listings_mod.listings_manifest(advertised_url(), CONTACT_EMAIL))


@app.route("/.well-known/operator.json")
def well_known_operator():
    return jsonify(operator_mod.manifest(advertised_url(), CONTACT_EMAIL))


@app.route("/.well-known/register.json")
def well_known_register():
    return jsonify(register_mod.manifest(advertised_url(), CONTACT_EMAIL))


@app.route("/.well-known/charge-authority.json")
def well_known_charge_authority():
    try:
        from gate import charge_authority as charge_mod
    except ImportError:
        import charge_authority as charge_mod

    return jsonify(
        {
            "spec": charge_mod.SPEC,
            "name": "CHARGE authority",
            "accepted": [
                "GATE_DEV_MODE chg_* drill tokens",
                "sig:{nonce}:{hmac} bound to purpose|subject|nonce",
                "paid install/operator checkout session id",
                "Stripe PaymentIntent pi_* with status=succeeded",
            ],
            "replay": "each charge_id consumed at most once",
            "license_charge": f"{advertised_url()}/v1/pas/licenses/{{license_id}}/charge",
            "their_production": False,
        }
    )


@app.route("/v1/register/cleared", methods=["POST"])
def register_cleared_flow():
    """Ops-only: record cleared cents against a paid weld/checkout (fee ledger)."""
    if not _ops_authorized():
        return jsonify({"ok": False, "error": {"code": "ops_token_required"}}), 401
    body = request.get_json(silent=True) or {}
    try:
        entry = db.record_cleared_flow(
            cleared_cents=int(body.get("cleared_cents") or 0),
            hop_count=int(body.get("hop_count") or 0),
            weld_order_id=(body.get("weld_order_id") or "").strip() or None,
            install_session_id=(body.get("install_session_id") or body.get("session_id") or "").strip()
            or None,
            note=(body.get("note") or "").strip(),
        )
    except ValueError as exc:
        return jsonify({"ok": False, "error": {"code": "invalid", "message": str(exc)}}), 400
    totals = db.cleared_flow_totals()
    return jsonify({"ok": True, "entry": entry, "totals": totals, "their_production": False})


@app.route("/.well-known/cleared-flow.json")
def well_known_cleared_flow():
    totals = db.cleared_flow_totals()
    return jsonify(
        {
            "spec": "gate-cleared-flow-v1",
            "totals": totals,
            "post": f"{advertised_url()}/v1/register/cleared",
            "note": "Ledger of cleared flow for fee register — not a production claim.",
            "their_production": False,
        }
    )


@app.route("/.well-known/settlement.json")
def well_known_settlement():
    try:
        from gate import settlement as settlement_mod
    except ImportError:
        import settlement as settlement_mod
    return jsonify(settlement_mod.spec(advertised_url()))


@app.route("/.well-known/rail-truth.json")
def well_known_rail_truth():
    try:
        from gate import rail_truth as rail_truth_mod
    except ImportError:
        import rail_truth as rail_truth_mod
    return jsonify(rail_truth_mod.manifest(advertised_url()))


def _qusfi():
    try:
        from gate import qusfi as qusfi_mod
    except ImportError:
        import qusfi as qusfi_mod
    return qusfi_mod


def _crin():
    try:
        from gate import crin as crin_mod
    except ImportError:
        import crin as crin_mod
    return crin_mod


def _jdx():
    try:
        from gate import jdx as jdx_mod
    except ImportError:
        import jdx as jdx_mod
    return jdx_mod


def _iid():
    try:
        from gate import iid as iid_mod
    except ImportError:
        import iid as iid_mod
    return iid_mod


def _gsib():
    try:
        from gate import gsib as gsib_mod
    except ImportError:
        import gsib as gsib_mod
    return gsib_mod


def _ires():
    try:
        from gate import ires as ires_mod
    except ImportError:
        import ires as ires_mod
    return ires_mod


def _pdeal():
    try:
        from gate import pdeal as pdeal_mod
    except ImportError:
        import pdeal as pdeal_mod
    return pdeal_mod


def _fail():
    try:
        from gate import fail as fail_mod
    except ImportError:
        import fail as fail_mod
    return fail_mod


def _far405():
    try:
        from gate import far405 as far405_mod
    except ImportError:
        import far405 as far405_mod
    return far405_mod


def _chips():
    try:
        from gate import chips as chips_mod
    except ImportError:
        import chips as chips_mod
    return chips_mod


def _chaps():
    try:
        from gate import chaps as chaps_mod
    except ImportError:
        import chaps as chaps_mod
    return chaps_mod


def _mdb():
    try:
        from gate import mdb as mdb_mod
    except ImportError:
        import mdb as mdb_mod
    return mdb_mod


def _tree():
    try:
        from gate import tree as tree_mod
    except ImportError:
        import tree as tree_mod
    return tree_mod


def _parent():
    try:
        from gate import parent as parent_mod
    except ImportError:
        import parent as parent_mod
    return parent_mod


def _mismatch():
    try:
        from gate import mismatch as mismatch_mod
    except ImportError:
        import mismatch as mismatch_mod
    return mismatch_mod


def _conflict():
    try:
        from gate import conflict as conflict_mod
    except ImportError:
        import conflict as conflict_mod
    return conflict_mod


def _stale():
    try:
        from gate import stale as stale_mod
    except ImportError:
        import stale as stale_mod
    return stale_mod


def _open():
    try:
        from gate import open as open_mod
    except ImportError:
        import open as open_mod
    return open_mod


def _lei():
    try:
        from gate import lei as lei_mod
    except ImportError:
        import lei as lei_mod
    return lei_mod


def _exception():
    try:
        from gate import exception as exception_mod
    except ImportError:
        import exception as exception_mod
    return exception_mod


def _uk():
    try:
        from gate import uk as uk_mod
    except ImportError:
        import uk as uk_mod
    return uk_mod


def _inc():
    try:
        from gate import inc as inc_mod
    except ImportError:
        import inc as inc_mod
    return inc_mod


def _began():
    try:
        from gate import began as began_mod
    except ImportError:
        import began as began_mod
    return began_mod


def _theraplay():
    try:
        from gate import theraplay as theraplay_mod
    except ImportError:
        import theraplay as theraplay_mod
    return theraplay_mod


def _desk():
    try:
        from gate import desk as desk_mod
    except ImportError:
        import desk as desk_mod
    return desk_mod


def _house():
    try:
        from gate import house as house_mod
    except ImportError:
        import house as house_mod
    return house_mod


def _ceded():
    try:
        from gate import ceded as ceded_mod
    except ImportError:
        import ceded as ceded_mod
    return ceded_mod


def _object():
    try:
        from gate import obj as object_mod
    except ImportError:
        import obj as object_mod
    return object_mod


@app.route("/.well-known/qusfi.json")
def well_known_qusfi():
    return jsonify(_qusfi().head(advertised_url()))


@app.route("/.well-known/keep.json")
def well_known_keep():
    return jsonify(_keep().catalog()), 200, {"Cache-Control": "no-store"}


def _finding_ccb():
    try:
        from gate import finding_ccb as finding_mod
    except ImportError:
        import finding_ccb as finding_mod
    return finding_mod


@app.route("/.well-known/finding/ccb-svo.json")
def well_known_finding_ccb():
    body = _finding_ccb().publish()
    return jsonify(body), 200, {"Cache-Control": "no-store"}


@app.route("/finding/ccb")
def finding_ccb_page():
    return render_template("finding_ccb.html", finding=_finding_ccb().publish())


@app.route("/qusfi", methods=["GET", "POST"])
def qusfi_page():
    qusfi_mod = _qusfi()
    if request.method == "POST" and (request.form.get("part4") or "").strip():
        box = qusfi_mod.part4_book(
            request.form.get("part4") or "",
            channel=request.form.get("channel") or "",
            evergreen=request.form.get("evergreen") or "",
        )
        if box.get("ran") and box.get("word"):
            box = qusfi_mod.stamp_receipt(box, public_url=advertised_url())
        return render_template("qusfi.html", box=box)
    box = qusfi_mod.public_box(
        request.args.get("q") or "",
        request.args.get("confirmer") or "",
        request.args.get("channel") or "",
        request.args.get("evergreen") or "",
    )
    if box.get("ran") and box.get("word"):
        box = qusfi_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("qusfi.html", box=box)


@app.route("/v1/qusfi")
def qusfi_lookup():
    ident = (request.args.get("aba") or request.args.get("id") or "").strip()
    confirmer = (
        request.args.get("confirmer_aba") or request.args.get("confirmer") or ""
    ).strip()
    name = (request.args.get("name") or request.args.get("issuer_name") or "").strip()
    body = _qusfi().lookup(ident, confirmer=confirmer or None, name=name or None)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/qusfi/diff")
def qusfi_diff():
    body = _qusfi().diff(request.args.get("from"), request.args.get("to"))
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/qusfi/check", methods=["POST"])
def qusfi_check():
    payload = request.get_json(silent=True) or {}
    body = _qusfi().check(payload)
    if body.get("word"):
        body = _qusfi().stamp_receipt(body, public_url=advertised_url())
    return jsonify(body)


@app.route("/v1/qusfi/part4", methods=["POST"])
def qusfi_part4():
    payload = request.get_json(silent=True) or {}
    raw = payload.get("text") or payload.get("part4") or ""
    body = _qusfi().part4_book(
        str(raw),
        channel=str(payload.get("confirmation_channel") or payload.get("channel") or ""),
        evergreen=str(payload.get("evergreen") or ""),
    )
    if body.get("ran") and body.get("word"):
        body = _qusfi().stamp_receipt(body, public_url=advertised_url())
    return jsonify(body)


@app.route("/v1/qusfi/receipt.json")
def qusfi_receipt_json():
    event_id = (request.args.get("event_id") or "").strip()
    if not event_id:
        return jsonify({"error": "event_id_required"}), 400
    row = db.get_bind_event(event_id)
    if not row:
        return jsonify({"error": "not_found"}), 404
    try:
        from gate import receipt as receipt_mod
    except ImportError:
        import receipt as receipt_mod
    payload = receipt_mod.receipt_to_public_payload(
        receipt_row=row, public_url=advertised_url()
    )
    return jsonify(payload)


@app.route("/.well-known/crin.json")
def well_known_crin():
    return jsonify(_crin().head(advertised_url()))


@app.route("/crin")
def crin_page():
    crin_mod = _crin()
    box = crin_mod.public_box(
        request.args.get("q") or "",
        request.args.get("state") or "",
    )
    if box.get("ran") and box.get("word"):
        box = crin_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("crin.html", box=box)


@app.route("/v1/crin")
def crin_lookup():
    ident = (
        request.args.get("id")
        or request.args.get("rj")
        or request.args.get("cr")
        or request.args.get("alien")
        or ""
    ).strip()
    name = (request.args.get("name") or "").strip()
    state = (request.args.get("state") or "").strip()
    as_of = (request.args.get("as_of") or "").strip() or None
    body = _crin().lookup(ident, state=state or None, name=name or None, as_of=as_of)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/crin/check", methods=["POST"])
def crin_check():
    payload = request.get_json(silent=True) or {}
    ident = str(
        payload.get("id")
        or payload.get("rj")
        or payload.get("cr")
        or payload.get("alien")
        or ""
    ).strip()
    body = _crin().lookup(
        ident,
        state=str(payload.get("state") or "") or None,
        name=str(payload.get("name") or "") or None,
        as_of=str(payload.get("as_of") or "") or None,
    )
    if body.get("word"):
        body = _crin().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/jdx.json")
def well_known_jdx():
    return jsonify(_jdx().head(advertised_url()))


@app.route("/jdx")
def jdx_page():
    jdx_mod = _jdx()
    box = jdx_mod.public_box(
        request.args.get("q") or "",
        request.args.get("cls") or "",
        request.args.get("collateral") or "",
    )
    if box.get("ran") and box.get("word"):
        box = jdx_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("jdx.html", box=box)


@app.route("/v1/jdx")
def jdx_lookup():
    ident = (
        request.args.get("q")
        or request.args.get("id")
        or request.args.get("jurisdiction")
        or ""
    ).strip()
    body = _jdx().lookup(
        ident,
        cls=request.args.get("cls") or None,
        collateral=request.args.get("collateral") or None,
    )
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/jdx/check", methods=["POST"])
def jdx_check():
    payload = request.get_json(silent=True) or {}
    ident = str(
        payload.get("q")
        or payload.get("id")
        or payload.get("jurisdiction")
        or ""
    ).strip()
    body = _jdx().lookup(
        ident,
        cls=str(payload.get("cls") or payload.get("class") or "") or None,
        collateral=str(payload.get("collateral") or "") or None,
    )
    if body.get("word"):
        body = _jdx().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/iid.json")
def well_known_iid():
    return jsonify(_iid().head(advertised_url()))


@app.route("/iid")
def iid_page():
    iid_mod = _iid()
    box = iid_mod.public_box(request.args.get("q") or "")
    if box.get("ran") and box.get("word"):
        box = iid_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("iid.html", box=box)


@app.route("/v1/iid")
def iid_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _iid().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/iid/check", methods=["POST"])
def iid_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _iid().lookup(ident)
    if body.get("word"):
        body = _iid().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/gsib.json")
def well_known_gsib():
    return jsonify(_gsib().head(advertised_url()))


@app.route("/gsib")
def gsib_page():
    gsib_mod = _gsib()
    box = gsib_mod.public_box(request.args.get("q") or "")
    if box.get("ran") and box.get("word"):
        box = gsib_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("gsib.html", box=box)


@app.route("/v1/gsib")
def gsib_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _gsib().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/gsib/check", methods=["POST"])
def gsib_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _gsib().lookup(ident)
    if body.get("word"):
        body = _gsib().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/ires.json")
def well_known_ires():
    return jsonify(_ires().head(advertised_url()))


@app.route("/ires")
def ires_page():
    ires_mod = _ires()
    box = ires_mod.public_box(request.args.get("q") or "")
    if box.get("ran") and box.get("word"):
        box = ires_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("ires.html", box=box)


@app.route("/v1/ires")
def ires_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _ires().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/ires/check", methods=["POST"])
def ires_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _ires().lookup(ident)
    if body.get("word"):
        body = _ires().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/pdeal.json")
def well_known_pdeal():
    return jsonify(_pdeal().head(advertised_url()))


@app.route("/pdeal")
def pdeal_page():
    pdeal_mod = _pdeal()
    box = pdeal_mod.public_box(request.args.get("q") or "")
    if box.get("ran") and box.get("word"):
        box = pdeal_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("pdeal.html", box=box)


@app.route("/v1/pdeal")
def pdeal_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _pdeal().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/pdeal/check", methods=["POST"])
def pdeal_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _pdeal().lookup(ident)
    if body.get("word"):
        body = _pdeal().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/fail.json")
def well_known_fail():
    return jsonify(_fail().head(advertised_url()))


@app.route("/fail")
def fail_page():
    fail_mod = _fail()
    box = fail_mod.public_box(request.args.get("q") or "")
    if box.get("ran") and box.get("word"):
        box = fail_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("fail.html", box=box)


@app.route("/v1/fail")
def fail_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _fail().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/fail/check", methods=["POST"])
def fail_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _fail().lookup(ident)
    if body.get("word"):
        body = _fail().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/far405.json")
def well_known_far405():
    return jsonify(_far405().head(advertised_url()))


@app.route("/far405")
def far405_page():
    far405_mod = _far405()
    box = far405_mod.public_box(request.args.get("q") or "")
    if box.get("ran") and box.get("word"):
        box = far405_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("far405.html", box=box)


@app.route("/v1/far405")
def far405_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _far405().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/far405/check", methods=["POST"])
def far405_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _far405().lookup(ident)
    if body.get("word"):
        body = _far405().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/chips.json")
def well_known_chips():
    return jsonify(_chips().head(advertised_url()))


@app.route("/chips")
def chips_page():
    chips_mod = _chips()
    box = chips_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = chips_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("chips.html", box=box)


@app.route("/v1/chips")
def chips_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _chips().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/chips/check", methods=["POST"])
def chips_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _chips().lookup(ident)
    if body.get("word"):
        body = _chips().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/chaps.json")
def well_known_chaps():
    return jsonify(_chaps().head(advertised_url()))


@app.route("/chaps")
def chaps_page():
    chaps_mod = _chaps()
    box = chaps_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = chaps_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("chaps.html", box=box)


@app.route("/v1/chaps")
def chaps_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _chaps().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/chaps/check", methods=["POST"])
def chaps_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _chaps().lookup(ident)
    if body.get("word"):
        body = _chaps().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/mdb.json")
def well_known_mdb():
    return jsonify(_mdb().head(advertised_url()))


@app.route("/mdb")
def mdb_page():
    mdb_mod = _mdb()
    box = mdb_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = mdb_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("mdb.html", box=box)


@app.route("/v1/mdb")
def mdb_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _mdb().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/mdb/check", methods=["POST"])
def mdb_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _mdb().lookup(ident)
    if body.get("word"):
        body = _mdb().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/tree.json")
def well_known_tree():
    return jsonify(_tree().head(advertised_url()))


@app.route("/tree")
def tree_page():
    tree_mod = _tree()
    box = tree_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = tree_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("tree.html", box=box)


@app.route("/v1/tree")
def tree_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _tree().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/tree/check", methods=["POST"])
def tree_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _tree().lookup(ident)
    if body.get("word"):
        body = _tree().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/parent.json")
def well_known_parent():
    return jsonify(_parent().head(advertised_url()))


@app.route("/parent")
def parent_page():
    parent_mod = _parent()
    box = parent_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = parent_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("parent.html", box=box)


@app.route("/v1/parent")
def parent_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _parent().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/parent/check", methods=["POST"])
def parent_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _parent().lookup(ident)
    if body.get("word"):
        body = _parent().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/mismatch.json")
def well_known_mismatch():
    return jsonify(_mismatch().head(advertised_url()))


@app.route("/mismatch")
def mismatch_page():
    mismatch_mod = _mismatch()
    box = mismatch_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = mismatch_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("mismatch.html", box=box)


@app.route("/v1/mismatch")
def mismatch_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _mismatch().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/mismatch/check", methods=["POST"])
def mismatch_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _mismatch().lookup(ident)
    if body.get("word"):
        body = _mismatch().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/conflict.json")
def well_known_conflict():
    return jsonify(_conflict().head(advertised_url()))


@app.route("/conflict")
def conflict_page():
    conflict_mod = _conflict()
    box = conflict_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = conflict_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("conflict.html", box=box)


@app.route("/v1/conflict")
def conflict_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _conflict().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/conflict/check", methods=["POST"])
def conflict_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _conflict().lookup(ident)
    if body.get("word"):
        body = _conflict().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/stale.json")
def well_known_stale():
    return jsonify(_stale().head(advertised_url()))


@app.route("/stale")
def stale_page():
    stale_mod = _stale()
    box = stale_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = stale_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("stale.html", box=box)


@app.route("/v1/stale")
def stale_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _stale().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/stale/check", methods=["POST"])
def stale_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _stale().lookup(ident)
    if body.get("word"):
        body = _stale().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/open.json")
def well_known_open():
    return jsonify(_open().head(advertised_url()))


@app.route("/open")
def open_page():
    open_mod = _open()
    box = open_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = open_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("open.html", box=box)


@app.route("/v1/open")
def open_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _open().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/open/check", methods=["POST"])
def open_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _open().lookup(ident)
    if body.get("word"):
        body = _open().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/lei.json")
def well_known_lei():
    return jsonify(_lei().head(advertised_url()))


@app.route("/lei")
def lei_page():
    lei_mod = _lei()
    box = lei_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = lei_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("lei.html", box=box)


@app.route("/v1/lei")
def lei_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _lei().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/lei/check", methods=["POST"])
def lei_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _lei().lookup(ident)
    if body.get("word"):
        body = _lei().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/exception.json")
def well_known_exception():
    return jsonify(_exception().head(advertised_url()))


@app.route("/exception")
def exception_page():
    exception_mod = _exception()
    box = exception_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = exception_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("exception.html", box=box)


@app.route("/v1/exception")
def exception_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _exception().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/exception/check", methods=["POST"])
def exception_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _exception().lookup(ident)
    if body.get("word"):
        body = _exception().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/uk.json")
def well_known_uk():
    return jsonify(_uk().head(advertised_url()))


@app.route("/uk")
def uk_page():
    uk_mod = _uk()
    box = uk_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = uk_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("uk.html", box=box)


@app.route("/v1/uk")
def uk_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _uk().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/uk/check", methods=["POST"])
def uk_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _uk().lookup(ident)
    if body.get("word"):
        body = _uk().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/inc.json")
def well_known_inc():
    return jsonify(_inc().head(advertised_url()))


@app.route("/inc")
def inc_page():
    inc_mod = _inc()
    box = inc_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = inc_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("inc.html", box=box)


@app.route("/v1/inc")
def inc_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _inc().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/inc/check", methods=["POST"])
def inc_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _inc().lookup(ident)
    if body.get("word"):
        body = _inc().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/began.json")
def well_known_began():
    return jsonify(_began().head(advertised_url()))


@app.route("/began")
def began_page():
    began_mod = _began()
    box = began_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = began_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("began.html", box=box)


@app.route("/v1/began")
def began_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _began().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/began/check", methods=["POST"])
def began_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _began().lookup(ident)
    if body.get("word"):
        body = _began().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/theraplay.json")
def well_known_theraplay():
    return jsonify(_theraplay().head(advertised_url()))


@app.route("/theraplay")
def theraplay_page():
    theraplay_mod = _theraplay()
    box = theraplay_mod.public_box(request.args.get("q") or "")
    if box.get("q") and box.get("word"):
        box = theraplay_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("theraplay.html", box=box)


@app.route("/v1/theraplay")
def theraplay_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _theraplay().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/theraplay/check", methods=["POST"])
def theraplay_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _theraplay().lookup(ident)
    if body.get("word"):
        body = _theraplay().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/house.json")
def well_known_house():
    return jsonify(_house().head(advertised_url()))


@app.route("/house")
def house_page():
    house_mod = _house()
    seat = (request.args.get("seat") or "").strip()
    if not seat:
        seat = house_mod.mint_seat()
        return redirect(url_for("house_page", seat=seat))
    action = (request.args.get("action") or "check").strip().lower()
    q = request.args.get("q") or ""
    box = house_mod.public_box(seat, q, action)
    if box.get("word"):
        box = house_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("house.html", box=box)


@app.route("/v1/house")
def house_lookup():
    house_mod = _house()
    seat = (request.args.get("seat") or "").strip()
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = house_mod.lookup(seat, ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/house/put", methods=["POST"])
def house_put():
    house_mod = _house()
    payload = request.get_json(silent=True) or {}
    seat = str(payload.get("seat") or "").strip()
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = house_mod.put(seat, ident)
    if body.get("word"):
        body = house_mod.stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/house/check", methods=["POST"])
def house_check():
    house_mod = _house()
    payload = request.get_json(silent=True) or {}
    seat = str(payload.get("seat") or "").strip()
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = house_mod.lookup(seat, ident)
    if body.get("word"):
        body = house_mod.stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/ceded.json")
def well_known_ceded():
    return jsonify(_ceded().head(advertised_url()))


@app.route("/ceded")
def ceded_page():
    ceded_mod = _ceded()
    seat = (request.args.get("seat") or "").strip()
    if not seat:
        seat = ceded_mod.mint_seat()
        return redirect(url_for("ceded_page", seat=seat))
    action = (request.args.get("action") or "check").strip().lower()
    q = request.args.get("q") or ""
    box = ceded_mod.public_box(seat, q, action)
    if box.get("word"):
        box = ceded_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("ceded.html", box=box)


@app.route("/v1/ceded")
def ceded_lookup():
    ceded_mod = _ceded()
    seat = (request.args.get("seat") or "").strip()
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = ceded_mod.lookup(seat, ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/ceded/put", methods=["POST"])
def ceded_put():
    ceded_mod = _ceded()
    payload = request.get_json(silent=True) or {}
    seat = str(payload.get("seat") or "").strip()
    ident = str(payload.get("q") or payload.get("id") or payload.get("state") or "").strip()
    body = ceded_mod.put(seat, ident)
    if body.get("word"):
        body = ceded_mod.stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/ceded/check", methods=["POST"])
def ceded_check():
    ceded_mod = _ceded()
    payload = request.get_json(silent=True) or {}
    seat = str(payload.get("seat") or "").strip()
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = ceded_mod.lookup(seat, ident)
    if body.get("word"):
        body = ceded_mod.stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/object.json")
def well_known_object():
    return jsonify(_object().head(advertised_url()))


@app.route("/object")
def object_page():
    object_mod = _object()
    box = object_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = object_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("object.html", box=box)


@app.route("/v1/object")
def object_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _object().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/object/check", methods=["POST"])
def object_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _object().lookup(ident)
    if body.get("word"):
        body = _object().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/.well-known/file.json")
def well_known_file():
    return jsonify(_desk().head(advertised_url()))


@app.route("/file")
def file_page():
    desk_mod = _desk()
    box = desk_mod.public_box(request.args.get("q") or "")
    if box.get("word"):
        box = desk_mod.stamp_receipt(box, public_url=advertised_url())
    return render_template("file.html", box=box)


@app.route("/v1/file")
def file_lookup():
    ident = (request.args.get("q") or request.args.get("id") or "").strip()
    body = _desk().lookup(ident)
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/file/check", methods=["POST"])
def file_check():
    payload = request.get_json(silent=True) or {}
    ident = str(payload.get("q") or payload.get("id") or "").strip()
    body = _desk().lookup(ident)
    if body.get("word"):
        body = _desk().stamp_receipt(body, public_url=advertised_url())
    if body.get("error"):
        return jsonify(body), 400
    return jsonify(body)


@app.route("/v1/rail-truth")
def rail_truth_list():
    try:
        from gate import rail_truth as rail_truth_mod
    except ImportError:
        import rail_truth as rail_truth_mod
    return jsonify(rail_truth_mod.list_rails())


@app.route("/v1/rail-truth/<rail>")
def rail_truth_lookup(rail: str):
    try:
        from gate import rail_truth as rail_truth_mod
    except ImportError:
        import rail_truth as rail_truth_mod
    body = rail_truth_mod.lookup(rail)
    if not body:
        return jsonify({"error": "unknown_rail", "rail": rail}), 404
    return jsonify(body)


@app.route("/v1/rail-truth/<rail>/finality")
def rail_truth_finality(rail: str):
    try:
        from gate import rail_truth as rail_truth_mod
    except ImportError:
        import rail_truth as rail_truth_mod
    body = rail_truth_mod.finality(rail)
    if not body:
        return jsonify({"error": "unknown_rail", "rail": rail}), 404
    return jsonify(body)


@app.route("/v1/rail-truth/<rail>/loss")
def rail_truth_loss(rail: str):
    try:
        from gate import rail_truth as rail_truth_mod
    except ImportError:
        import rail_truth as rail_truth_mod
    body = rail_truth_mod.loss_allocation(rail)
    if not body:
        return jsonify({"error": "unknown_rail", "rail": rail}), 404
    return jsonify(body)


@app.route("/.well-known/deny-registry.json")
def well_known_deny_registry():
    try:
        from gate import deny_registry as deny_mod
    except ImportError:
        import deny_registry as deny_mod
    return jsonify(deny_mod.manifest(advertised_url()))


@app.route("/.well-known/clear.json")
def well_known_clear():
    try:
        from gate import clear_ui as clear_mod
    except ImportError:
        import clear_ui as clear_mod
    return jsonify(clear_mod.manifest(advertised_url()))


@app.route("/clear")
def clear_page():
    try:
        from gate import clear_ui as clear_mod
    except ImportError:
        import clear_ui as clear_mod
    return render_template(
        "clear.html",
        rails=clear_mod.rails_for_ui(),
        public_url=advertised_url(),
    )


@app.route("/v1/clear")
def clear_api():
    """One-word clearance over rail truth + deny registry."""
    try:
        from gate import clear_ui as clear_mod
    except ImportError:
        import clear_ui as clear_mod
    rail = (request.args.get("rail") or "").strip()
    payout_hash = (request.args.get("payout_hash") or "").strip().lower()
    if rail:
        body = clear_mod.clear_rail(rail)
        if not body:
            return jsonify({"error": "unknown_rail", "rail": rail}), 404
        return jsonify(body)
    if payout_hash:
        if len(payout_hash) != 64:
            return jsonify({"error": "payout_hash_must_be_sha256_hex"}), 400
        return jsonify(clear_mod.clear_deny(payout_hash))
    return jsonify(clear_mod.manifest(advertised_url()))


@app.route("/v1/deny-registry/fingerprint", methods=["POST"])
def deny_registry_fingerprint():
    try:
        from gate import deny_registry as deny_mod
    except ImportError:
        import deny_registry as deny_mod
    body = request.get_json(silent=True) or {}
    try:
        h = deny_mod.payout_fingerprint(
            rail=str(body.get("rail") or ""),
            amount=str(body.get("amount") or ""),
            currency=str(body.get("currency") or ""),
            destination=str(body.get("destination") or ""),
            agent_id=(str(body.get("agent_id")) if body.get("agent_id") else None),
            memo=(str(body.get("memo")) if body.get("memo") else None),
        )
    except TypeError:
        return jsonify({"error": "invalid_fingerprint_parts"}), 400
    return jsonify({"spec": deny_mod.SPEC, "payout_hash": h, "their_production": False})


@app.route("/v1/deny-registry", methods=["POST"])
def deny_registry_register():
    # Writing to the shared deny registry is privileged — require ops token or a
    # valid API key so anonymous callers cannot poison it. Lookups stay public.
    if not _write_authorized():
        return jsonify({"error": {"code": "auth_required"}}), 401
    try:
        from gate import deny_registry as deny_mod
    except ImportError:
        import deny_registry as deny_mod
    body = request.get_json(silent=True) or {}
    try:
        out = deny_mod.register_deny(
            payout_hash=(str(body["payout_hash"]) if body.get("payout_hash") else None),
            reason_code=str(body.get("reason_code") or "denied"),
            rail=(str(body.get("rail")) if body.get("rail") else None),
            fingerprint_parts=body.get("fingerprint")
            if isinstance(body.get("fingerprint"), dict)
            else None,
            meta=body.get("meta") if isinstance(body.get("meta"), dict) else None,
        )
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(out), 201


@app.route("/v1/deny-registry/<payout_hash>")
def deny_registry_lookup(payout_hash: str):
    try:
        from gate import deny_registry as deny_mod
    except ImportError:
        import deny_registry as deny_mod
    if len((payout_hash or "").strip()) != 64:
        return jsonify({"error": "payout_hash_must_be_sha256_hex"}), 400
    return jsonify(deny_mod.lookup(payout_hash))


@app.route("/.well-known/settlement-members.json")
def well_known_settlement_members():
    import db as gate_db

    return jsonify(
        {
            "spec": "gate-settlement-members-v1",
            "their_production": False,
            "members": gate_db.list_settlement_members(limit=50),
        }
    )


@app.route("/.well-known/settlement-windows.json")
def well_known_settlement_windows():
    import db as gate_db

    return jsonify(
        {
            "spec": "gate-settlement-windows-v1",
            "their_production": False,
            "windows": gate_db.list_settlement_windows(limit=20),
        }
    )


@app.route("/.well-known/kappa.json")
def well_known_kappa():
    import db as gate_db

    try:
        from gate import kappa as kappa_mod
    except ImportError:
        import kappa as kappa_mod
    events = gate_db.list_bind_events_chronological(limit=10000)
    return jsonify(kappa_mod.register_from_events(events, public_url=advertised_url()))


@app.route("/.well-known/schism.json")
def well_known_schism():
    try:
        from gate import kappa as kappa_mod
    except ImportError:
        import kappa as kappa_mod
    return jsonify(kappa_mod.schism_manifest(advertised_url()))


@app.route("/.well-known/positioning.json")
def well_known_positioning():
    return jsonify(positioning_mod.manifest(advertised_url()))


@app.route("/.well-known/action-os.json")
def well_known_action_os():
    return jsonify(action_os_mod.manifest(advertised_url()))


@app.route("/.well-known/scorecard.json")
def well_known_scorecard():
    return jsonify(scorecard_mod.manifest(advertised_url()))


@app.route("/.well-known/live.json")
def well_known_live():
    desk = live_mod.desk(advertised_url())
    clock = public_surface_mod.surface_clock()
    desk["surface_updated_at"] = clock["updated_at"]
    desk["surface_updated_label"] = clock["updated_label"]
    return jsonify(desk)


@app.route("/.well-known/canary.json")
def well_known_canary():
    return jsonify(canary_mod.manifest(advertised_url()))


@app.route("/live")
def live_page():
    desk = live_mod.desk(advertised_url())
    return render_template(
        "live.html",
        desk=desk,
        public_url=advertised_url(),
        surface=public_surface_mod.surface_clock(),
    )


@app.route("/v1/canary/bypass", methods=["POST"])
def canary_bypass_report():
    if not _ops_authorized():
        return jsonify({"ok": False, "error": {"code": "ops_token_required"}}), 401
    body = request.get_json(silent=True) or {}
    result = canary_mod.report(
        write_path=(body.get("write_path") or "").strip(),
        job_id=(body.get("job_id") or "").strip() or None,
        reporter=(body.get("reporter") or "").strip(),
        note=(body.get("note") or "").strip(),
        license_id=(body.get("license_id") or "").strip() or None,
        kill_parent=bool(body.get("kill_parent")),
        confirm=bool(body.get("confirm")),
    )
    code = 200 if result.get("ok") else 400
    return jsonify(result), code


@app.route("/.well-known/production-skin.json")
def well_known_production_skin():
    return jsonify(production_skin_mod.manifest(advertised_url()))


@app.route("/.well-known/proof-suite.json")
def well_known_proof_suite():
    return jsonify(proof_suite_mod.manifest(advertised_url()))


@app.route("/.well-known/science-pri.json")
def well_known_science_pri():
    return jsonify(science_pri_mod.manifest(advertised_url()))


@app.route("/science")
def science_page():
    m = science_pri_mod.manifest(advertised_url())
    return render_template(
        "science.html",
        manifest=m,
        blocks=science_pri_mod.page_blocks(),
        public_url=advertised_url(),
    )


@app.route("/.well-known/legal.json")
def well_known_legal():
    return jsonify(
        legal_mod.manifest(
            advertised_url(),
            CONTACT_EMAIL,
            meta_pixel_id=META_PIXEL_ID,
            ga_id=GA_ID,
        )
    )


@app.route("/privacy")
def privacy_page():
    return render_template(
        "legal.html",
        kind="privacy",
        doc=legal_mod.PRIVACY,
        contact_email=CONTACT_EMAIL,
        public_url=advertised_url(),
    )


@app.route("/terms")
def terms_page():
    return render_template(
        "legal.html",
        kind="terms",
        doc=legal_mod.TERMS,
        contact_email=CONTACT_EMAIL,
        public_url=advertised_url(),
    )


@app.route("/.well-known/family.json")
def well_known_family_voices():
    return jsonify(family_voices_mod.manifest(advertised_url()))


@app.route("/.well-known/family/<slug>.json")
def well_known_family_voice(slug: str):
    if slug not in family_voices_mod.VOICES:
        abort(404)
    return jsonify(family_voices_mod.voice(slug, advertised_url()))


@app.route("/family")
def family_hub():
    m = family_voices_mod.manifest(advertised_url())
    return render_template("family.html", manifest=m, public_url=advertised_url())


@app.route("/family/<slug>")
def family_voice_page(slug: str):
    if slug not in family_voices_mod.VOICES:
        abort(404)
    return render_template(
        "family_voice.html",
        voice=family_voices_mod.voice(slug, advertised_url()),
        public_url=advertised_url(),
    )


@app.route("/family/<slug>/paste.txt")
def family_paste(slug: str):
    if slug not in family_voices_mod.VOICES:
        abort(404)
    body = family_voices_mod.paste_pack(slug)
    return Response(
        body,
        mimetype="text/plain; charset=utf-8",
        headers={"Cache-Control": "public, max-age=300"},
    )


@app.route("/scorecard")
def scorecard_page():
    m = scorecard_mod.manifest(advertised_url())
    return render_template("scorecard.html", manifest=m, public_url=advertised_url())


@app.route("/production-skin")
def production_skin_page():
    m = production_skin_mod.manifest(advertised_url())
    return render_template("production_skin.html", manifest=m, public_url=advertised_url())


@app.route("/proof")
def proof_page():
    m = proof_suite_mod.manifest(advertised_url())
    return render_template("proof.html", manifest=m, public_url=advertised_url())


@app.route("/runbook")
def runbook_page():
    m = runbook_mod.manifest(advertised_url())
    return render_template("runbook.html", manifest=m, public_url=advertised_url())


@app.route("/dogfood", methods=["GET", "POST"])
def dogfood_page():
    """First-party dogfood weld record. Does not flip their_production."""
    error = None
    recorded = None
    if request.method == "POST":
        if not _ops_authorized():
            error = "Ops token required. Dogfood attestation is not a public form."
        write_path = (request.form.get("write_path") or "").strip()
        operator = (request.form.get("operator") or "").strip()
        note = (request.form.get("note") or "").strip()
        try:
            if error:
                raise ValueError(error)
            result = production_skin_mod.record_dogfood_weld(
                write_path=write_path,
                operator=operator,
                note=note,
            )
            if not result.get("ok"):
                error = result.get("error") or "Could not record dogfood weld"
            else:
                recorded = result.get("weld")
                flash(
                    "Dogfood weld recorded. their_production stays false until a third-party weld.",
                    "success",
                )
        except ValueError as exc:
            error = str(exc)
        except Exception as exc:  # noqa: BLE001 — surface honestly
            error = str(exc)
    m = production_skin_mod.manifest(advertised_url())
    latest = None
    try:
        import db as gate_db

        latest = gate_db.latest_dogfood_weld()
    except Exception:  # noqa: BLE001
        latest = None
    return render_template(
        "dogfood.html",
        manifest=m,
        latest=latest or recorded,
        error=error,
        public_url=advertised_url(),
    )


@app.route("/production-weld", methods=["GET", "POST"])
def production_weld_page():
    """Explicit third-party production weld. Never auto from demo/dev checkout."""
    error = None
    recorded = None
    if request.method == "POST":
        if not _ops_authorized():
            error = "Ops token required. Production attestation is not a public form."
        write_path = (request.form.get("write_path") or "").strip()
        counterparty = (request.form.get("counterparty") or "").strip()
        note = (request.form.get("note") or "").strip()
        exclusive_door_url = (request.form.get("exclusive_door_url") or "").strip()
        door_kind = (request.form.get("door_kind") or "").strip()
        worker_fingerprint = (request.form.get("worker_fingerprint") or "").strip()
        confirm = (request.form.get("confirm") or "").strip().lower() in (
            "1",
            "true",
            "yes",
            "on",
        )
        exclusivity_confirm = (request.form.get("exclusivity_confirm") or "").strip().lower() in (
            "1",
            "true",
            "yes",
            "on",
        )
        release_credential_in_door = (request.form.get("release_credential_in_door") or "").strip().lower() in (
            "1",
            "true",
            "yes",
            "on",
        )
        # Refuse recording a first-party email as "third-party" theater
        first_party = {
            CONTACT_EMAIL.lower(),
            "hello@velaru.xyz",
            "hello@nisaba.io",
            "nisaba",
        }
        if not error and (counterparty.lower() in first_party or counterparty.lower().endswith("@nisaba.io")):
            # Allow nisaba only if they confirm it's on a customer write path
            if "their" not in note.lower() and "customer" not in note.lower() and "third" not in note.lower():
                error = (
                    "First-party counterparty needs note naming the customer write "
                    "(their/customer/third). Prefer dogfood for Nisaba-only welds."
                )
        if not error and not exclusivity_confirm:
            error = "Exclusivity confirm required — attest the exclusive door is the only mouth."
        if not error and not release_credential_in_door:
            error = "The payout or bind secret has to live only in that door."
        if not error:
            try:
                result = production_skin_mod.record_production_weld(
                    write_path=write_path,
                    counterparty=counterparty,
                    note=note,
                    confirm=confirm,
                    exclusive_door_url=exclusive_door_url,
                    door_kind=door_kind,
                    worker_fingerprint=worker_fingerprint or None,
                    release_credential_in_door=release_credential_in_door,
                )
                if not result.get("ok"):
                    error = result.get("error") or "Could not record production weld"
                else:
                    recorded = result.get("weld")
                    flash(
                        "Third-party production weld recorded with exclusivity attestation. their_production is now true.",
                        "success",
                    )
            except ValueError as exc:
                error = str(exc)
            except Exception as exc:  # noqa: BLE001
                error = str(exc)
    m = production_skin_mod.manifest(advertised_url())
    latest = None
    try:
        import db as gate_db

        latest = gate_db.latest_production_weld()
    except Exception:  # noqa: BLE001
        latest = None
    return render_template(
        "production_weld.html",
        manifest=m,
        latest=latest or recorded,
        error=error,
        public_url=advertised_url(),
    )


@app.route("/.well-known/runbook.json")
def well_known_runbook():
    return jsonify(runbook_mod.manifest(advertised_url()))


@app.route("/action-os")
def action_os_page():
    m = action_os_mod.manifest(advertised_url())
    return render_template(
        "action_os.html",
        manifest=m,
        blocks=action_os_mod.page_blocks(),
        public_url=advertised_url(),
    )


@app.route("/positioning")
def positioning_page():
    m = positioning_mod.manifest(advertised_url())
    return render_template(
        "positioning.html",
        headline=m["one_line"],
        focus_plain=m.get("focus_plain"),
        focus_for=m.get("focus_for") or [],
        next_steps=m.get("next_steps") or [],
        cards=positioning_mod.page_cards(),
    )


@app.route("/register")
def register_page():
    return render_template(
        "register.html",
        public_url=advertised_url(),
        weld_price=WELD_PRICE_LABEL,
        floor_price=FLOOR_PRICE_LABEL,
    )


@app.route("/stack")
def stack_page():
    return render_template(
        "stack.html",
        public_url=advertised_url(),
        weld_price=WELD_PRICE_LABEL,
        floor_price=FLOOR_PRICE_LABEL,
    )


@app.route("/export/operator-one-pager.txt")
def export_operator_one_pager():
    body = operator_mod.render_one_pager(advertised_url(), CONTACT_EMAIL)
    return Response(body, mimetype="text/plain; charset=utf-8", headers={"Cache-Control": "public, max-age=300"})


@app.route("/.well-known/bound-answer.json")
def well_known_bound_answer():
    return jsonify(bound.manifesto(advertised_url()))


@app.route("/bound")
def bound_page():
    return render_template("bound.html", public_url=advertised_url())


@app.route("/.well-known/exclusive-timing.json")
def well_known_exclusive():
    return jsonify(exclusive.manifesto(advertised_url()))


@app.route("/only")
def only_page():
    return render_template("only.html", public_url=advertised_url())


@app.route("/.well-known/floor.json")
def well_known_floor():
    return jsonify(floor.manifesto(advertised_url()))


@app.route("/floor")
def floor_page():
    return render_template("floor.html", public_url=advertised_url())


_FLOOR_VERIFY_MAX_BYTES = 48_000


@app.route("/floor/verify", methods=["POST"])
def floor_verify():
    """Dead-hand check. The posted key is not stored, logged, or returned."""
    try:
        from gate import offline_verify as offline_verify_mod
    except ImportError:
        import offline_verify as offline_verify_mod

    def _invalid(reason: str, status: int = 400):
        return jsonify(
            {
                "verdict": "invalid",
                "spec": offline_verify_mod.SPEC,
                "receipt_hash": None,
                "reasons": [reason],
            }
        ), status

    if request.content_length and request.content_length > _FLOOR_VERIFY_MAX_BYTES:
        return _invalid("body_too_large")
    raw = request.get_data(cache=False, as_text=False) or b""
    if len(raw) > _FLOOR_VERIFY_MAX_BYTES:
        return _invalid("body_too_large")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return _invalid("body_not_json")
    if not isinstance(payload, dict):
        return _invalid("body_not_object")
    receipt = payload.get("receipt")
    if isinstance(receipt, str):
        try:
            receipt = json.loads(receipt)
        except json.JSONDecodeError:
            return _invalid("receipt_not_json")
    if not isinstance(receipt, dict):
        return _invalid("receipt_not_object")
    public_key = payload.get("public_key")
    if not isinstance(public_key, str) or not public_key.strip() or len(public_key) > 512:
        return _invalid("bad_public_key")
    # Text only. A path in this field must not be opened.
    pub = offline_verify_mod.decode_public_key(public_key)
    if pub is None:
        return _invalid("bad_public_key")
    result = offline_verify_mod.verify_document(receipt, pub)
    return jsonify(
        {
            "verdict": result.get("verdict"),
            "spec": result.get("spec"),
            "receipt_hash": result.get("receipt_hash"),
            "reasons": result.get("reasons") or [],
        }
    )


@app.route("/v1/verify", methods=["GET"])
def public_verify_api():
    """Item 74 — re-derive the hash. Published key, not a key named in the receipt."""
    event_id = (request.args.get("event_id") or "").strip()
    if not event_id:
        return jsonify({"ok": False, "error": "event_id_required"}), 400
    decoy = honey_receipt_mod.get(event_id)
    if decoy:
        probed = honey_receipt_mod.probe(
            canary_id=event_id,
            accessed_by=request.headers.get("X-Forwarded-For") or request.remote_addr or "anonymous",
            access_method="verify_api",
        )
        return jsonify(
            {
                "ok": True,
                "canary": True,
                "verified": False,
                "tripped": bool(probed.get("tripped")),
                "never_counted_in_scores": True,
                "real_receipt_id": None,
                "plain": "This id is a decoy. Querying it is the trip. Not a real receipt.",
            }
        )
    row = db.get_bind_event(event_id)
    if not row:
        return jsonify({"ok": False, "error": "not_found"}), 404
    try:
        from gate import dfir as dfir_mod
    except ImportError:
        import dfir as dfir_mod
    rows = db.with_clearance_stamps(db.list_bind_events_chronological())
    return jsonify(dfir_mod.public_verify(row, public_url=advertised_url(), rows=rows))


@app.route("/.well-known/particular.json")
def well_known_particular():
    return jsonify(particular.manifesto(advertised_url()))


@app.route("/this")
def this_page():
    return render_template("this.html", public_url=advertised_url())


@app.route("/.well-known/inhabitant.json")
def well_known_inhabitant():
    return jsonify(inhabitant_mod.manifest(advertised_url()))


@app.route("/.well-known/inhabitant/<event_id>.json")
def well_known_inhabitant_letter(event_id: str):
    row = db.get_bind_event(event_id)
    if not row:
        return jsonify(inhabitant_mod.missing(advertised_url(), event_id)), 404
    return jsonify(inhabitant_mod.for_event(row, advertised_url()))


@app.route("/inhabitant")
def inhabitant_page():
    return render_template("inhabitant.html", public_url=advertised_url(), letter=None, missing=False)


@app.route("/inhabitant/<event_id>")
def inhabitant_letter_page(event_id: str):
    row = db.get_bind_event(event_id)
    if not row:
        return (
            render_template(
                "inhabitant.html",
                public_url=advertised_url(),
                letter=None,
                missing=True,
            ),
            404,
        )
    letter = inhabitant_mod.for_event(row, advertised_url())
    return render_template(
        "inhabitant.html", public_url=advertised_url(), letter=letter, missing=False
    )


@app.route("/.well-known/afterward.json")
def well_known_afterward():
    return jsonify(inhabitant_mod.afterward_manifest(advertised_url()))


@app.route("/afterward")
def afterward_page():
    return render_template("afterward.html", public_url=advertised_url())


@app.route("/.well-known/capture.json")
def well_known_capture():
    return jsonify(weld.capture_manifest(advertised_url()))


@app.route("/receipt/<event_id>/og.png")
def receipt_og_png(event_id: str):
    row = db.get_bind_event(event_id)
    if not row:
        abort(404)
    fields = receipt_card_mod.og_fields(row, public_url=advertised_url())
    png = receipt_card_mod.render_og_png(
        word=fields["word"],
        hash_short=fields["hash_short"],
        museum=receipt_card_mod.is_museum_row(row),
    )
    resp = Response(png, mimetype="image/png")
    resp.headers["Cache-Control"] = "public, max-age=300"
    return resp


@app.route("/receipt/<event_id>")
def receipt_preview(event_id: str):
    row = db.get_bind_event(event_id)
    if not row:
        abort(404)
    fields = receipt_card_mod.og_fields(row, public_url=advertised_url())
    return render_template(
        "receipt_card.html",
        event_id=event_id,
        og=fields,
        museum=receipt_card_mod.is_museum_row(row),
        public_url=advertised_url(),
        proof_url=f"{advertised_url()}/.well-known/receipt/{event_id}/proof.json",
        json_url=f"{advertised_url()}/.well-known/receipt/{event_id}.json",
    )


@app.route("/.well-known/receipt/<event_id>.json")
def well_known_receipt(event_id: str):
    row = db.get_bind_event(event_id)
    if not row:
        abort(404)
    try:
        from gate import receipt as receipt_mod
    except ImportError:
        import receipt as receipt_mod
    return jsonify(
        receipt_mod.receipt_to_public_payload(
            receipt_row=row,
            public_url=advertised_url(),
            lineage_rows=db.list_bind_events_chronological(limit=500),
        )
    )


@app.route("/.well-known/receipt/<event_id>/proof.json")
def well_known_receipt_proof(event_id: str):
    try:
        from gate import evidence_log as evidence_log_mod
    except ImportError:
        import evidence_log as evidence_log_mod

    rows = db.with_clearance_stamps(db.list_bind_events_chronological())
    bundle = evidence_log_mod.proof_bundle(rows, event_id)
    if not bundle:
        abort(404)
    return jsonify(bundle)


@app.route("/.well-known/evidence-packet/<event_id>.json")
def well_known_evidence_packet(event_id: str):
    """Operator/Risk-committee convenience: one object with receipt + inclusion proof.

    This is intentionally public (no PII) and is meant to be a single "evidence download"
    for each bind event id.
    """
    try:
        from gate import evidence_log as evidence_log_mod
    except ImportError:
        import evidence_log as evidence_log_mod

    try:
        from gate import receipt as receipt_mod
    except ImportError:
        import receipt as receipt_mod

    row = db.get_bind_event(event_id)
    if not row:
        abort(404)

    rows = db.with_clearance_stamps(db.list_bind_events_chronological())
    bundle = evidence_log_mod.proof_bundle(rows, event_id)
    if not bundle:
        abort(404)

    receipt_payload = receipt_mod.receipt_to_public_payload(
        receipt_row=row, public_url=advertised_url()
    )

    return jsonify(
        {
            "spec": "gate-evidence-packet-v1",
            "event_id": event_id,
            "their_production": False,
            "evidence_head": bundle.get("tree_head"),
            "receipt": receipt_payload,
            "receipt_inclusion_proof": bundle,
            "urls": {
                "receipt": f"{advertised_url()}/.well-known/receipt/{event_id}.json",
                "receipt_inclusion_proof": f"{advertised_url()}/.well-known/receipt/{event_id}/proof.json",
                "evidence_head": f"{advertised_url()}/.well-known/evidence-head.json",
            },
            "litigation": {
                "ready": True,
                "not_legal_advice": True,
                "decision": row.get("decision"),
                "generated_on_block": str(row.get("decision") or "").upper() in ("BLOCK", "HALT", "HOLD"),
            },
        }
    )


@app.route("/.well-known/evidence-witness.json")
def well_known_evidence_witness():
    try:
        from gate import tlog_witness as tlog_witness_mod
    except ImportError:
        import tlog_witness as tlog_witness_mod
    return jsonify(tlog_witness_mod.manifest(advertised_url()))


@app.route("/v1/evidence-witness/add-checkpoint", methods=["POST", "GET"])
def evidence_witness_add_checkpoint():
    try:
        from gate import tlog_witness as tlog_witness_mod
        from gate import evidence_log as evidence_log_mod
    except ImportError:
        import tlog_witness as tlog_witness_mod
        import evidence_log as evidence_log_mod

    if request.method == "GET":
        return jsonify(tlog_witness_mod.manifest(advertised_url()))
    payload = request.get_json(silent=True) or {}
    try:
        old_size = int(payload.get("old_size") if payload.get("old_size") is not None else 0)
    except (TypeError, ValueError):
        old_size = 0
    rows = db.with_clearance_stamps(db.list_bind_events_chronological())
    leaves = evidence_log_mod.log_from_rows(rows)
    out = tlog_witness_mod.add_checkpoint(
        leaves=leaves,
        old_size=old_size,
        old_root=(payload.get("old_root") or None),
        origin_line=(payload.get("origin") or None),
    )
    return jsonify(out), (200 if out.get("ok") else 400)


@app.route("/.well-known/evidence-head.json")
def well_known_evidence_head():
    try:
        from gate import evidence_log as evidence_log_mod
    except ImportError:
        import evidence_log as evidence_log_mod

    rows = db.with_clearance_stamps(db.list_bind_events_chronological())
    leaves = evidence_log_mod.log_from_rows(rows)
    return jsonify(evidence_log_mod.signed_tree_head(leaves))


@app.route("/.well-known/build.json")
def well_known_build():
    try:
        from gate import evidence_log as evidence_log_mod
        from gate import build_identity as build_identity_mod
    except ImportError:
        import evidence_log as evidence_log_mod
        import build_identity as build_identity_mod

    rows = db.with_clearance_stamps(db.list_bind_events_chronological())
    leaves = evidence_log_mod.log_from_rows(rows)
    head = evidence_log_mod.signed_tree_head(leaves)
    try:
        from gate import root_anchor as root_anchor_mod
    except ImportError:
        import root_anchor as root_anchor_mod
    snap = build_identity_mod.snapshot(public_url=advertised_url(), tree_head=head)
    snap["consistency"] = root_anchor_mod.consistency_glance(
        live_root=head.get("root_hash"),
        live_size=head.get("tree_size"),
        leaves=leaves,
        public_url=advertised_url(),
    )
    return jsonify(snap)


@app.route("/.well-known/receipt-keys.json")
def well_known_receipt_keys():
    try:
        from gate import key_rotation as key_rotation_mod
    except ImportError:
        import key_rotation as key_rotation_mod
    return jsonify(key_rotation_mod.catalog(public_url=advertised_url()))


@app.route("/.well-known/seal.json")
def well_known_seal():
    try:
        from gate import seal_ui as seal_mod
    except ImportError:
        import seal_ui as seal_mod
    return jsonify(seal_mod.manifest(advertised_url()))


@app.route("/.well-known/seal-anchor.json")
def well_known_seal_anchor():
    try:
        from gate import seal_anchor as seal_anchor_mod
    except ImportError:
        import seal_anchor as seal_anchor_mod
    return jsonify(seal_anchor_mod.manifest(advertised_url()))


@app.route("/seal")
def seal_page():
    return render_template(
        "seal.html",
        prefill=(request.args.get("event_id") or "").strip(),
        public_url=advertised_url(),
    )


@app.route("/v1/seal")
def seal_api():
    """One-word seal over signed receipt + Merkle inclusion."""
    try:
        from gate import seal_ui as seal_mod
    except ImportError:
        import seal_ui as seal_mod
    event_id = (request.args.get("event_id") or "").strip()
    if not event_id:
        return jsonify(seal_mod.manifest(advertised_url()))
    return jsonify(seal_mod.seal_event(event_id))


@app.route("/.well-known/blotter.json")
def well_known_blotter():
    try:
        from gate import blotter as blotter_mod
    except ImportError:
        import blotter as blotter_mod
    return jsonify(blotter_mod.manifest(advertised_url()))


@app.route("/blotter")
def blotter_page():
    return render_template("blotter.html", public_url=advertised_url())


def _liquidation_fact():
    try:
        from gate import liquidation_fact as liquidation_fact_mod
    except ImportError:
        import liquidation_fact as liquidation_fact_mod
    return liquidation_fact_mod


@app.route("/liquidations")
def liquidations_page():
    mod = _liquidation_fact()
    tx = (request.args.get("tx") or "").strip()
    one = None
    one_error = None
    if tx:
        try:
            one = mod.document_for_tx(tx)
        except mod.LiquidationFactError as exc:
            one_error = {"code": exc.code, "detail": exc.detail}
    payload, _status = mod.public_week_or_error()
    return render_template(
        "liquidations.html",
        payload=payload,
        one=one,
        one_error=one_error,
        cost_note=mod.lookup_cost_note(),
        tx=tx,
    )


@app.route("/.well-known/aave-v3-liquidations.json")
def well_known_liquidations():
    body, status = _liquidation_fact().public_week_or_error()
    return jsonify(body), status


@app.route("/v1/liquidation-fact/<tx_hash>")
def liquidation_fact_document(tx_hash):
    mod = _liquidation_fact()
    try:
        document = mod.document_for_tx(tx_hash)
    except mod.LiquidationFactError as exc:
        return jsonify({"error": exc.code, "detail": exc.detail}), 400
    response = jsonify(document)
    response.headers["Content-Disposition"] = (
        f'attachment; filename="liquidation-fact-{tx_hash.lower()}.json"'
    )
    return response


if not GATE_DEV_MODE and (os.getenv("GATE_ETH_RPC_URL") or "").strip():
    try:
        _liquidation_fact().schedule_week_refresh()
    except Exception:
        pass


@app.route("/v1/blotter")
def blotter_api():
    try:
        from gate import blotter as blotter_mod
    except ImportError:
        import blotter as blotter_mod
    return jsonify(blotter_mod.book())


@app.route("/v1/seal/job")
def seal_job_api():
    """GATE.SEAL(job_id) — composite word is the latest print on that job."""
    try:
        from gate import blotter as blotter_mod
    except ImportError:
        import blotter as blotter_mod
    return jsonify(blotter_mod.quote((request.args.get("job_id") or "").strip()))


@app.route("/v1/blotter/act", methods=["POST"])
def blotter_act():
    ok, msg = demo_limit.allow_demo(request)
    if not ok:
        return jsonify({"ok": False, "error": "rate_limited", "message": msg}), 429
    try:
        from gate import blotter as blotter_mod
    except ImportError:
        import blotter as blotter_mod
    body = request.get_json(silent=True) or {}
    result = blotter_mod.act(body.get("job_id") or "", body.get("decision") or "")
    status = 200 if result.get("ok") else 400
    return jsonify(result), status


@app.route("/.well-known/counterfactual-spend.json")
def well_known_counterfactual_spend():
    try:
        from gate import counterfactual as counterfactual_mod
    except ImportError:
        import counterfactual as counterfactual_mod
    return jsonify(counterfactual_mod.manifest(advertised_url()))


@app.route("/.well-known/commit-auth.json")
def well_known_commit_auth():
    return jsonify(
        {
            "spec": "gate-commit-auth-v1",
            "greater_than_ed25519": (
                "Signatures prove a hop occurred. Tickets, epoch lock, and exclusion "
                "prove the hop cannot spend stale, cannot resurrect without CHARGE, "
                "and that this job has no spend leaf."
            ),
            "bind_ticket": ticket_mod.manifest(advertised_url()),
            "spend_protocol": spend_protocol_mod.spec(advertised_url()),
            "command_radiation": command_radiation_mod.spec(advertised_url()),
            "epoch": {
                "spec": "gate-epoch-v1",
                "rule": "Latest HALT/BLOCK for a job_id stays HALT until charge_id is presented.",
                "not_admin_charge": True,
            },
            "license_fuse": license_fuse_mod.spec(advertised_url()),
            "counterpart": counterpart_mod.spec(advertised_url()),
            "restraint": f"{advertised_url()}/.well-known/restraint.json",
            "officer_attest": f"{advertised_url()}/.well-known/officer-attest.json",
            "exclusion": exclusion_mod.manifest(advertised_url()),
            "ttl_seconds": ticket_mod.ttl_seconds(),
            "stale_hop_cannot_spend": True,
            "their_production": False,
        }
    )


@app.route("/.well-known/spend-protocol.json")
def well_known_spend_protocol():
    return jsonify(spend_protocol_mod.spec(advertised_url()))


@app.route("/.well-known/command-radiation.json")
def well_known_command_radiation():
    return jsonify(command_radiation_mod.spec(advertised_url()))


@app.route("/.well-known/license-fuse.json")
def well_known_license_fuse():
    spec = license_fuse_mod.spec(advertised_url())
    spec["counterpart"] = counterpart_mod.spec(advertised_url())
    return jsonify(spec)


@app.route("/.well-known/restraint.json")
def well_known_restraint():
    return jsonify(restraint_mod.inventory(advertised_url()))


@app.route("/.well-known/officer-attest.json")
def well_known_officer_attest():
    return jsonify(officer_attest_mod.spec(advertised_url()))


@app.route("/v1/restraint/officer-attest", methods=["GET", "POST"])
def restraint_officer_attest():
    if request.method == "GET":
        receipt_hash = (request.args.get("receipt_hash") or "").strip().lower()
        row = officer_attest_mod.get(receipt_hash)
        if not row:
            return jsonify({"ok": False, "error": "not_found"}), 404
        return jsonify({"ok": True, "attest": row})
    body = request.get_json(silent=True) or {}
    payload, status = officer_attest_mod.accept(body if isinstance(body, dict) else {})
    return jsonify(payload), status


@app.route("/.well-known/link-graph.json")
def well_known_link_graph():
    return jsonify(
        {
            "spec": link_graph_mod.SPEC,
            "item": 132,
            "root_types": list(link_graph_mod.ENTITY_TYPES),
            "edge_types": list(link_graph_mod.EDGE_TYPES),
            "expand": f"{advertised_url()}/v1/link-graph",
            "note": "Graph over bind_events ingredient chain (prev_receipt_hash). Empty graph if this mouth has no receipts yet.",
        }
    )


@app.route("/v1/link-graph/roots")
def link_graph_roots_api():
    rows = db.list_bind_events_chronological(limit=5000)
    return jsonify(link_graph_mod.catalog_roots(rows))


@app.route("/v1/link-graph/inspect")
def link_graph_inspect_api():
    node_id = (request.args.get("node_id") or "").strip()
    rec = link_graph_mod.inspect_node(db.list_bind_events_chronological(limit=5000), node_id)
    return jsonify(rec), (200 if rec.get("ok") else 400)


@app.route("/v1/link-graph")
def link_graph_api():
    root_type = (request.args.get("root_type") or "receipt_id").strip()
    root_id = (request.args.get("root_id") or "").strip()
    if not root_id:
        return jsonify({"ok": False, "error": "root_id_required"}), 400
    try:
        max_hops = int(request.args.get("max_hops") or 3)
    except ValueError:
        return jsonify({"ok": False, "error": "max_hops_invalid"}), 400
    edge_raw = (request.args.get("edge_types") or "ingredient,co_signer").strip()
    edge_types = [p.strip() for p in edge_raw.split(",") if p.strip()]
    rows = db.list_bind_events_chronological(limit=5000)
    declared = (request.args.get("declared") or "").strip().lower() in ("1", "true", "yes")
    try:
        if declared:
            body = ontology_links_mod.expand_with_declared(
                rows,
                root_type=root_type,
                root_id=root_id,
                max_hops=max_hops,
                edge_types=edge_types,
            )
        else:
            body = link_graph_mod.graph_from_bind_events(
                rows,
                root_type=root_type,
                root_id=root_id,
                max_hops=max_hops,
                edge_types=edge_types,
            )
    except ValueError:
        return jsonify({"ok": False, "error": "unknown_root_type", "allowed": list(link_graph_mod.ENTITY_TYPES)}), 400
    body["ok"] = True
    return jsonify(body)


@app.route("/.well-known/anomaly.json")
def well_known_anomaly():
    return jsonify(
        {
            "spec": anomaly_detection_mod.SPEC,
            "item": 133,
            "min_sample_size": anomaly_detection_mod.MIN_SAMPLE_SIZE,
            "deviation_threshold_sigma": anomaly_detection_mod.DEVIATION_THRESHOLD_SIGMA,
            "metrics": list(anomaly_detection_mod.METRICS),
            "flags": f"{advertised_url()}/v1/anomaly-flags",
            "never_auto_acted": True,
        }
    )


@app.route("/v1/anomaly-flags")
def anomaly_flags_api():
    cohort = (request.args.get("cohort") or "unspecified").strip()
    metric = (request.args.get("metric") or "block_rate").strip()
    records = link_graph_mod.records_from_bind_events(db.list_bind_events_chronological(limit=5000))
    try:
        baseline = anomaly_detection_mod.compute_baseline(records, cohort_vertical=cohort, metric=metric)
    except ValueError:
        return jsonify({"ok": False, "error": "unknown_metric", "allowed": list(anomaly_detection_mod.METRICS)}), 400
    if baseline is None:
        return jsonify(
            {
                "ok": True,
                "baseline": None,
                "flags": [],
                "reason": "no_samples",
            }
        )
    flags = anomaly_detection_mod.flag_anomalies(records, baseline)
    tri = {
        t.get("source_id"): t
        for t in case_file_mod.list_triage()
        if t.get("source") == "anomaly_flag"
    }
    for flag in flags:
        item = tri.get(flag.get("flag_id"))
        if not item:
            continue
        flag["disposition"] = item.get("disposition")
        flag["reviewed"] = bool(item.get("disposition") or item.get("assigned_to"))
        flag["triage_id"] = item.get("triage_id")
        flag["severity"] = item.get("severity")
    return jsonify({"ok": True, "baseline": baseline, "flags": flags, "never_auto_acted": True})


@app.route("/.well-known/atlas.json")
def well_known_atlas():
    return jsonify(
        {
            "spec": atlas_mod.SPEC,
            "item": 136,
            "evidentiary_weight": atlas_mod.EVIDENTIARY_WEIGHT,
            "hard_binding": False,
            "lookup": f"{advertised_url()}/v1/atlas-ref",
            "techniques": list(atlas_mod.TECHNIQUES),
        }
    )


@app.route("/v1/atlas-ref", methods=["GET", "POST"])
def atlas_ref_api():
    if request.method == "POST":
        body = request.get_json(silent=True) or {}
        rec = atlas_mod.record(
            receipt_id=body.get("receipt_id") or "",
            atlas_technique_id=body.get("atlas_technique_id") or "",
            classified_by=body.get("classified_by") or "",
            classification_confidence=body.get("classification_confidence"),
            event_id=body.get("event_id"),
        )
        return jsonify(rec), (201 if rec.get("ok") else 409)
    event_id = (request.args.get("event_id") or "").strip()
    if not event_id:
        return jsonify({"ok": True, "spec": atlas_mod.SPEC, "techniques": list(atlas_mod.TECHNIQUES), "refs": atlas_mod.list_refs()})
    event = db.get_bind_event(event_id)
    status, body = atlas_mod.classify_or_404(event)
    return jsonify(body), status


@app.route("/chain")
def chain_page():
    rows = db.list_bind_events_chronological(limit=50)
    events = list(reversed(rows))
    graph = gotham_mod.view(rows)
    return render_template("chain.html", events=events, graph=graph)


@app.route("/custody-graph")
def custody_graph_page():
    event_id = (request.args.get("event_id") or "").strip() or None
    rows = db.list_bind_events_chronological(limit=500)
    payload = gotham_mod.view(rows, event_id=event_id)
    return render_template("custody_graph.html", payload=payload, event_id=event_id)


@app.route("/desk")
def desk_page():
    return render_template("desk.html")


@app.route("/graph")
def graph_page():
    rows = db.list_bind_events_chronological(limit=5000)
    return render_template(
        "graph.html",
        catalog=link_graph_mod.catalog_roots(rows),
        edge_types=link_graph_mod.EDGE_TYPES,
    )


@app.route("/stranger")
def stranger_page():
    return render_template("stranger.html")


@app.route("/anomaly")
def anomaly_page():
    return render_template(
        "anomaly.html",
        metrics=anomaly_detection_mod.METRICS,
        min_sample=anomaly_detection_mod.MIN_SAMPLE_SIZE,
    )


@app.route("/triage")
def triage_page():
    tid = (request.args.get("triage_id") or "").strip()
    rows = list(reversed(case_file_mod.list_triage()))[:80]
    selected = case_file_mod.get_triage(tid) if tid else (rows[0] if rows else None)
    return render_template("triage.html", rows=rows, selected=selected)


@app.route("/atlas")
def atlas_page():
    return render_template(
        "atlas.html",
        atlas_techniques=atlas_mod.TECHNIQUES,
        atlas_refs=list(reversed(atlas_mod.list_refs()))[:40],
        disarm_techniques=campaign_mod.TECHNIQUES,
    )


@app.route("/v1/custody-graph")
def custody_graph_api():
    event_id = (request.args.get("event_id") or "").strip() or None
    rows = db.list_bind_events_chronological(limit=500)
    return jsonify(gotham_mod.view(rows, event_id=event_id))


@app.route("/v1/chain")
def chain_api():
    rows = db.list_bind_events_chronological(limit=50)
    return jsonify(
        {
            "spec": "gate-chain-explorer-v1",
            "count": len(rows),
            "events": [
                {
                    "id": r.get("id"),
                    "created_at": r.get("created_at"),
                    "decision": r.get("decision"),
                    "receipt_hash": r.get("receipt_hash"),
                    "prev_receipt_hash": r.get("prev_receipt_hash"),
                    "fuse_id": r.get("fuse_id"),
                }
                for r in rows
            ],
        }
    )


@app.route("/rules", methods=["GET", "POST"])
def gate_rules_page():
    if request.method == "POST":
        try:
            gate_rules_mod.add_rule(
                name=request.form.get("name") or "",
                field=request.form.get("field") or "",
                op=request.form.get("op") or "eq",
                value=request.form.get("value"),
                action=request.form.get("action") or "BLOCK",
            )
            flash("Rule saved. Preview it on POST /v1/gate-rules/preview.", "ok")
        except ValueError as e:
            flash(str(e), "error")
        return redirect(url_for("gate_rules_page"))
    return render_template("rules.html", rules=gate_rules_mod.load_rules())


@app.route("/v1/gate-rules", methods=["GET", "POST"])
def gate_rules_api():
    if request.method == "GET":
        return jsonify({"spec": gate_rules_mod.SPEC, "rules": gate_rules_mod.load_rules()})
    body = request.get_json(silent=True) or {}
    try:
        rule = gate_rules_mod.add_rule(
            name=body.get("name") or "",
            field=body.get("field") or "",
            op=body.get("op") or "eq",
            value=body.get("value"),
            action=body.get("action") or "BLOCK",
        )
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    return jsonify({"ok": True, "rule": rule}), 201


@app.route("/v1/gate-rules/preview", methods=["POST"])
def gate_rules_preview():
    body = request.get_json(silent=True) or {}
    sample = body.get("sample") if isinstance(body.get("sample"), dict) else body
    return jsonify(gate_rules_mod.preview(sample))


@app.route("/embed/trust.js")
def embed_trust_js():
    path = os.path.join(app.root_path, "static", "trust_widget.js")
    with open(path, encoding="utf-8") as fh:
        js = fh.read()
    resp = Response(js, mimetype="application/javascript")
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Cache-Control"] = "public, max-age=300"
    return resp


@app.route("/embed/trust.json")
def embed_trust_json():
    fuse_id = (request.args.get("fuse_id") or "").strip()
    rows = [
        r
        for r in db.list_bind_events_chronological(limit=500)
        if not fuse_id or str(r.get("fuse_id") or "") == fuse_id
    ]
    last = rows[-1] if rows else None
    body = {
        "spec": "gate-trust-widget-v1",
        "fuse_id": fuse_id or None,
        "count": len(rows),
        "decision": (last or {}).get("decision"),
        "event_id": (last or {}).get("id"),
        "receipt_hash": (last or {}).get("receipt_hash"),
        "plain": (
            f"Latest decision {(last or {}).get('decision')}."
            if last
            else "No public receipts for that fuse."
        ),
    }
    resp = jsonify(body)
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp


@app.route("/.well-known/agent-receipt-protocol.json")
@app.route("/spec/agent-receipt-protocol/v0.1")
def agent_receipt_protocol():
    return jsonify(arp_mod.manifest(advertised_url()))


@app.route("/spec/agent-receipt-protocol/v0.1.md")
def agent_receipt_protocol_md():
    return Response(arp_mod.markdown(), mimetype="text/markdown; charset=utf-8")


@app.route("/badge/verify.svg")
def badge_verify():
    event_id = (request.args.get("event_id") or "").strip()
    row = db.get_bind_event(event_id) if event_id else None
    ok = bool(row and row.get("receipt_hash") and row.get("receipt_signature"))
    label = "verified" if ok else "unsigned"
    color = "#0a7a4b" if ok else "#b42318"
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="118" height="20" role="img" '
        f'aria-label="gate {label}">'
        f'<rect width="40" height="20" fill="#555"/><rect x="40" width="78" height="20" fill="{color}"/>'
        f'<text x="20" y="14" fill="#fff" font-size="11" font-family="Verdana,sans-serif" text-anchor="middle">gate</text>'
        f'<text x="79" y="14" fill="#fff" font-size="11" font-family="Verdana,sans-serif" text-anchor="middle">{label}</text>'
        f"</svg>"
    )
    resp = Response(svg, mimetype="image/svg+xml")
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.route("/map")
def restraint_map_page():
    payload = live_map_mod.view(db.list_bind_events_chronological(limit=500), dict(request.args))
    return render_template("restraint_map.html", payload=payload)


@app.route("/v1/restraint-map")
def restraint_map_api():
    return jsonify(live_map_mod.view(db.list_bind_events_chronological(limit=500), dict(request.args)))


@app.route("/v1/map-notes", methods=["POST"])
def map_notes_api():
    body = request.get_json(silent=True) or {}
    try:
        rec = live_map_mod.add_note(
            event_id=body.get("event_id") or "",
            text=body.get("text") or "",
            org_only=body.get("org_only", True),
        )
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    return jsonify(rec), 201


@app.route("/board")
def cdpi_board_page():
    payload = large_surfaces_mod.leaderboard(db.list_bind_events_chronological(limit=5000))
    return render_template("cdpi_board.html", payload=payload)


@app.route("/v1/cdpi-board")
def cdpi_board_api():
    return jsonify(large_surfaces_mod.leaderboard(db.list_bind_events_chronological(limit=5000)))


@app.route("/sports")
def sports_feed_page():
    payload = large_surfaces_mod.sports_feed(db.list_bind_events_chronological(limit=500))
    return render_template("sports_feed.html", payload=payload)


@app.route("/v1/sports-feed")
def sports_feed_api():
    return jsonify(large_surfaces_mod.sports_feed(db.list_bind_events_chronological(limit=500)))


@app.route("/exposure")
def exposure_page():
    notional = request.args.get("notional") or "50000"
    unauthorized = request.args.get("unauthorized_per_year") or "12"
    fraction = request.args.get("loss_fraction") or "1"
    result = None
    if request.args.get("notional"):
        try:
            result = large_surfaces_mod.exposure(
                notional=float(notional),
                unauthorized_per_year=float(unauthorized),
                loss_fraction=float(fraction),
            )
        except (TypeError, ValueError):
            result = {"error": "need_numbers", "not_a_quote": True}
    return render_template(
        "exposure.html",
        notional=notional,
        unauthorized_per_year=unauthorized,
        loss_fraction=fraction,
        result=result,
    )


@app.route("/v1/exposure", methods=["POST"])
def exposure_api():
    body = request.get_json(silent=True) or {}
    try:
        return jsonify(
            large_surfaces_mod.exposure(
                notional=float(body.get("notional")),
                unauthorized_per_year=float(body.get("unauthorized_per_year")),
                loss_fraction=float(body.get("loss_fraction") or 1),
            )
        )
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "need_numbers", "not_a_quote": True}), 400


@app.route("/sandbox", methods=["GET", "POST"])
def sandbox_page():
    result = None
    if request.method == "POST":
        result = large_surfaces_mod.twin(
            {
                "premium": request.form.get("premium"),
                "authority_limit": request.form.get("authority_limit"),
                "line": request.form.get("line"),
                "state": request.form.get("state"),
            }
        )
    return render_template("sandbox.html", result=result)


@app.route("/v1/sandbox/twin", methods=["POST"])
def sandbox_twin_api():
    body = request.get_json(silent=True) or {}
    return jsonify(large_surfaces_mod.twin(body))


@app.route("/trust/skin/<slug>")
def trust_skin_page(slug: str):
    skin = large_surfaces_mod.get_skin(slug)
    if not skin:
        abort(404)
    rows = db.list_bind_events_chronological(limit=200)
    events = list(reversed(large_surfaces_mod.filter_skin_events(rows, skin)))[:50]
    return render_template("trust_skin.html", skin=skin, events=events)


@app.route("/v1/trust-skins", methods=["GET", "POST"])
def trust_skins_api():
    if request.method == "GET":
        return jsonify({"spec": large_surfaces_mod.SKIN_SPEC, "skins": large_surfaces_mod.load_skins(), "dns": "not_edited"})
    if not GATE_DEV_MODE:
        return jsonify({"ok": False, "error": "dev_only", "dns": "not_edited"}), 403
    body = request.get_json(silent=True) or {}
    try:
        skin = large_surfaces_mod.save_skin(
            slug=body.get("slug") or "",
            name=body.get("name") or "",
            tagline=body.get("tagline") or "",
            fuse_ids=body.get("fuse_ids") if isinstance(body.get("fuse_ids"), list) else [],
        )
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    return jsonify({"ok": True, "skin": skin}), 201


@app.route("/companion")
def companion_page():
    event_id = (request.args.get("event_id") or "").strip()
    result = large_surfaces_mod.companion_status(db.get_bind_event(event_id) if event_id else None) if event_id else None
    return render_template("companion.html", event_id=event_id, result=result)


@app.route("/v1/companion")
def companion_api():
    event_id = (request.args.get("event_id") or "").strip()
    if not event_id:
        return jsonify({"ok": False, "error": "event_id_required", "emergency": False}), 400
    return jsonify(large_surfaces_mod.companion_status(db.get_bind_event(event_id)))


@app.route("/dating")
def dating_page():
    event_id = (request.args.get("event_id") or "").strip()
    result = large_surfaces_mod.dating_status(db.get_bind_event(event_id) if event_id else None) if event_id else None
    if event_id and result:
        vertical_surfaces_mod.record_tick(
            kind="dating", event_id=event_id, present=bool(result.get("receipt_present"))
        )
    return render_template("dating.html", event_id=event_id, result=result)


@app.route("/v1/dating")
def dating_api():
    event_id = (request.args.get("event_id") or "").strip()
    if not event_id:
        return jsonify({"ok": False, "error": "event_id_required", "catfish_model": False}), 400
    status = large_surfaces_mod.dating_status(db.get_bind_event(event_id))
    vertical_surfaces_mod.record_tick(
        kind="dating", event_id=event_id, present=bool(status.get("receipt_present"))
    )
    return jsonify(status)


@app.route("/ticker")
def ticker_page():
    payload = vertical_surfaces_mod.ticker(db.list_bind_events_chronological(limit=500))
    return render_template("ticker.html", payload=payload)


@app.route("/v1/ticker")
def ticker_api():
    return jsonify(vertical_surfaces_mod.ticker(db.list_bind_events_chronological(limit=500)))


@app.route("/legit")
def legit_page():
    listing_id = (request.args.get("listing_id") or "").strip()
    event_id = (request.args.get("event_id") or "").strip()
    result = None
    if listing_id:
        result = vertical_surfaces_mod.legit_check(
            listing_id=listing_id, row=db.get_bind_event(event_id) if event_id else None
        )
    return render_template(
        "legit.html",
        listing_id=listing_id,
        event_id=event_id,
        result=result,
        board=vertical_surfaces_mod.legit_board(),
    )


@app.route("/v1/legit", methods=["POST"])
def legit_api():
    body = request.get_json(silent=True) or {}
    listing_id = (body.get("listing_id") or "").strip()
    event_id = (body.get("event_id") or "").strip()
    if not listing_id:
        return jsonify({"ok": False, "error": "listing_id_required", "cv_model": False}), 400
    return jsonify(
        vertical_surfaces_mod.legit_check(
            listing_id=listing_id, row=db.get_bind_event(event_id) if event_id else None
        )
    )


@app.route("/v1/legit-board")
def legit_board_api():
    return jsonify(vertical_surfaces_mod.legit_board())


@app.route("/worker")
def worker_page():
    fuse_id = (request.args.get("fuse_id") or "").strip()
    result = (
        vertical_surfaces_mod.worker_score(db.list_bind_events_chronological(limit=5000), fuse_id)
        if fuse_id
        else None
    )
    return render_template("worker.html", fuse_id=fuse_id, result=result)


@app.route("/v1/worker")
def worker_api():
    fuse_id = (request.args.get("fuse_id") or "").strip()
    if not fuse_id:
        return jsonify({"ok": False, "error": "fuse_id_required", "fcra_score": False}), 400
    return jsonify(
        vertical_surfaces_mod.worker_score(db.list_bind_events_chronological(limit=5000), fuse_id)
    )


@app.route("/wati")
def wati_page():
    payload = vertical_surfaces_mod.wati(db.list_bind_events_chronological(limit=5000))
    return render_template("wati.html", payload=payload)


@app.route("/v1/wati")
def wati_api():
    return jsonify(vertical_surfaces_mod.wati(db.list_bind_events_chronological(limit=5000)))


@app.route("/radar")
def radar_page():
    dockets = regulator_mod.manifest(advertised_url()).get("docket") or []
    payload = vertical_surfaces_mod.radar(dockets)
    monitor = wire_mod.monitor(dockets)
    return render_template("radar.html", payload=payload, monitor=monitor)


@app.route("/v1/radar")
def radar_api():
    dockets = regulator_mod.manifest(advertised_url()).get("docket") or []
    body = vertical_surfaces_mod.radar(dockets)
    body["monitor"] = wire_mod.monitor(dockets)
    return jsonify(body)


@app.route("/wire")
def wire_page():
    dockets = regulator_mod.manifest(advertised_url()).get("docket") or []
    vertical = (request.args.get("vertical") or "").strip() or None
    payload = wire_mod.feed(
        db.list_bind_events_chronological(limit=500),
        dockets,
        vertical=vertical,
    )
    monitor = wire_mod.monitor(dockets)
    return render_template("wire.html", payload=payload, monitor=monitor)


@app.route("/v1/wire")
def wire_api():
    dockets = regulator_mod.manifest(advertised_url()).get("docket") or []
    vertical = (request.args.get("vertical") or "").strip() or None
    return jsonify(
        wire_mod.feed(
            db.list_bind_events_chronological(limit=500),
            dockets,
            vertical=vertical,
        )
    )


@app.route("/v1/wire/monitor")
def wire_monitor_api():
    dockets = regulator_mod.manifest(advertised_url()).get("docket") or []
    return jsonify(wire_mod.monitor(dockets))


@app.route("/wire/<event_id>")
def wire_drilldown(event_id: str):
    dockets = regulator_mod.manifest(advertised_url()).get("docket") or []
    payload = wire_mod.drilldown(event_id, db.list_bind_events_chronological(limit=500), dockets)
    if payload is None:
        abort(404)
    return render_template("wire_drill.html", payload=payload)


@app.route("/v1-gauge")
def v1_gauge_page():
    payload = v1_mod.gauge(db.list_bind_events_chronological(limit=500))
    return render_template("v1_gauge.html", payload=payload)


@app.route("/v1/v1/gauge")
def v1_gauge_api():
    return jsonify(v1_mod.gauge(db.list_bind_events_chronological(limit=500)))


@app.route("/v1/v1/compute", methods=["POST"])
def v1_compute_api():
    body = request.get_json(silent=True) or {}
    return jsonify(v1_mod.compute(body.get("vertical"), body))


@app.route("/v1/v1/undo", methods=["POST"])
def v1_undo_api():
    body = request.get_json(silent=True) or {}
    event_id = (body.get("event_id") or "").strip()
    row = db.get_bind_event(event_id) if event_id else None
    if row:
        snap = v1_mod.for_receipt(row)
    else:
        snap = v1_mod.compute(body.get("vertical"), body)
    out = v1_mod.undo(event_id, snap)
    if out.get("ok"):
        return jsonify(out)
    code = 400 if out.get("error") == "event_id_required" else 409
    return jsonify(out), code


@app.route("/counter-case")
def counter_case_page():
    return render_template(
        "challenge.html",
        title="Erra counter-case",
        tag="Item 109",
        heading="Steelman the opposite verdict",
        subtitle="A strawman or low engagement flags review even if the verdict was right.",
        rows=list(reversed(challenge_mod.list_counter_cases()))[:50],
    )


@app.route("/v1/counter-case", methods=["GET", "POST"])
def counter_case_api():
    if request.method == "GET":
        return jsonify({"spec": challenge_mod.COUNTER_SPEC, "rows": challenge_mod.list_counter_cases()})
    body = request.get_json(silent=True) or {}
    rec = challenge_mod.lock_decision(
        verdict=body.get("verdict") or "HOLD",
        hop=body.get("hop") if isinstance(body.get("hop"), dict) else {},
        claim=body.get("claim"),
        evidence_cited=body.get("evidence_cited") if isinstance(body.get("evidence_cited"), list) else None,
        rejection_reason=body.get("rejection_reason"),
        constructed_at=body.get("constructed_at"),
        decision_id=body.get("decision_id"),
    )
    return jsonify(rec), 201


@app.route("/erra-curve")
def erra_curve_page():
    return render_template("erra_curve.html", catalog=erra_curve_mod.catalog())


@app.route("/v1/erra-curve", methods=["GET", "POST"])
def erra_curve_api():
    if request.method == "POST":
        body = request.get_json(silent=True) or {}
        refused = erra_curve_mod.reject_numeric_cutoff(body)
        if refused:
            return jsonify(refused), 409
        return jsonify(erra_curve_mod.curve(body.get("vertical"))), 200
    vertical = (request.args.get("vertical") or "").strip() or None
    if vertical:
        return jsonify(erra_curve_mod.curve(vertical))
    return jsonify(erra_curve_mod.catalog())


@app.route("/step-up")
def step_up_page():
    result = None
    if request.args.get("tier"):
        result = step_up_mod.evaluate(
            tier=request.args.get("tier"),
            match_hash=request.args.get("match_hash"),
            match_strength=request.args.get("match_strength"),
        )
    return render_template("step_up.html", result=result)


@app.route("/v1/step-up", methods=["GET", "POST"])
def step_up_api():
    if request.method == "GET":
        return jsonify(
            {
                "spec": step_up_mod.SPEC,
                "flows": [step_up_mod.FRICTIONLESS, step_up_mod.CHALLENGE, step_up_mod.NONE],
                "strengths": list(step_up_mod.STRENGTHS),
                "acs": False,
                "legal_advice": False,
                "plain": "High-confidence exact-match may clear. Classifier-only always challenges.",
            }
        )
    body = request.get_json(silent=True) or {}
    rec = step_up_mod.evaluate(
        tier=body.get("tier"),
        match_hash=body.get("match_hash"),
        match_strength=body.get("match_strength"),
        extra=body,
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/assumptions")
def assumptions_page():
    result = None
    raw = request.args.get("assumptions")
    if request.args.get("verified") or raw:
        names = [p.strip() for p in (raw or "").split("|") if p.strip()]
        result = assumptions_mod.claim(
            verified=request.args.get("verified") == "1",
            under_assumptions=names or None,
            kind=request.args.get("kind"),
        )
    return render_template("assumptions.html", result=result)


@app.route("/v1/assumptions", methods=["POST"])
def assumptions_api():
    body = request.get_json(silent=True) or {}
    rec = assumptions_mod.claim(
        verified=bool(body.get("verified")),
        under_assumptions=body.get("under_assumptions"),
        kind=body.get("kind"),
        steelman_cited=bool(body.get("steelman_cited")),
        counterfactual_cited=bool(body.get("counterfactual_cited")),
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/ledger")
def ledger_page():
    return render_template("ledger.html", entries=list(reversed(ledger_mod.list_entries()))[:50])


@app.route("/v1/ledger", methods=["GET", "POST"])
def ledger_api():
    if request.method == "GET":
        return jsonify({"spec": ledger_mod.SPEC, "entries": ledger_mod.list_entries()})
    body = request.get_json(silent=True) or {}
    rec = ledger_mod.post(
        idempotency_key=body.get("idempotency_key") or "",
        receipt_id=body.get("receipt_id") or "",
        debit_account=body.get("debit_account") or "",
        credit_account=body.get("credit_account") or "",
        amount=body.get("amount"),
        extra=body,
    )
    if not rec.get("ok"):
        return jsonify(rec), 409
    return jsonify(rec), (200 if rec.get("replayed") else 201)


@app.route("/calibration")
def calibration_page():
    op = (request.args.get("operator_id") or "").strip()
    payload = calibration_mod.score(op) if op else None
    return render_template("calibration.html", score=payload)


@app.route("/v1/calibration", methods=["GET", "POST"])
def calibration_api():
    if request.method == "GET":
        op = (request.args.get("operator_id") or "").strip()
        if op:
            return jsonify(calibration_mod.score(op))
        return jsonify({"spec": calibration_mod.SPEC, "entries": calibration_mod.list_entries(), "min_sample": calibration_mod.min_sample()})
    body = request.get_json(silent=True) or {}
    rec = calibration_mod.resolve(
        operator_id=body.get("operator_id") or "",
        receipt_id=body.get("receipt_id") or "",
        stated_confidence=body.get("stated_confidence"),
        actual_outcome=body.get("actual_outcome") or "",
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/tns")
def tns_page():
    result = None
    if request.args.get("abuse_tier") or request.args.get("tier"):
        result = tns_mod.evaluate(
            abuse_tier=request.args.get("abuse_tier") or request.args.get("tier"),
            match_hash=request.args.get("match_hash"),
            auto_act=request.args.get("auto_act") == "1",
            generated_tier=request.args.get("generated_tier"),
        )
    return render_template("tns.html", result=result)


@app.route("/v1/tns", methods=["GET", "POST"])
def tns_api():
    if request.method == "GET":
        return jsonify(
            {
                "spec": tns_mod.SPEC,
                "vertical": tns_mod.VERTICAL,
                "cv_model": False,
                "hash_db": False,
                "plain": "Abuse and generated are two questions. No detector ships here.",
            }
        )
    body = request.get_json(silent=True) or {}
    rec = tns_mod.evaluate(
        abuse_tier=body.get("abuse_tier") or body.get("tier"),
        match_hash=body.get("match_hash"),
        auto_act=bool(body.get("auto_act")),
        generated_tier=body.get("generated_tier") or body.get("provenance_tier"),
        verified=bool(body.get("verified")),
        under_assumptions=body.get("under_assumptions"),
        extra=body,
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/kudurru")
def kudurru_page():
    return render_template("kudurru.html", card=None, glyph=None)


@app.route("/v1/kudurru", methods=["POST"])
def kudurru_card_api():
    body = request.get_json(silent=True) or {}
    rec = kudurru_mod.card(
        operator_id=body.get("operator_id") or "",
        org_id=body.get("org_id") or "",
        cohort_vertical=body.get("cohort_vertical") or "",
        period_start=body.get("period_start") or "",
        period_end=body.get("period_end") or "",
        underlying_receipt_ids=body.get("underlying_receipt_ids") if isinstance(body.get("underlying_receipt_ids"), list) else [],
        days=body.get("days"),
        composite_score=body.get("composite_score"),
        peer_composites=body.get("peer_composites") if isinstance(body.get("peer_composites"), list) else None,
        extra=body,
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/kudurru/watch", methods=["POST"])
def kudurru_watch_api():
    body = request.get_json(silent=True) or {}
    rec = kudurru_mod.watch(
        card_id=body.get("card_id") or "",
        status=body.get("status"),
        follower_count=body.get("follower_count"),
        extra=body,
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/kudurru/glyph", methods=["POST"])
def kudurru_glyph_api():
    body = request.get_json(silent=True) or {}
    rec = kudurru_mod.glyph(
        card_id=body.get("card_id") or "",
        days=body.get("days"),
        period_start=body.get("period_start"),
        period_end=body.get("period_end"),
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/cases")
def cases_page():
    return render_template(
        "cases.html",
        cases=list(reversed(case_file_mod.list_cases()))[:50],
        triage=list(reversed(case_file_mod.list_triage()))[:50],
    )


@app.route("/v1/cases", methods=["GET", "POST"])
def cases_api():
    if request.method == "GET":
        cid = (request.args.get("case_id") or "").strip()
        if cid:
            row = case_file_mod.get_case(cid)
            return jsonify(row or {"ok": False, "error": "case_not_found"}), (200 if row else 404)
        return jsonify({"spec": case_file_mod.CASE_SPEC, "cases": case_file_mod.list_cases()})
    body = request.get_json(silent=True) or {}
    rec = case_file_mod.open_case(
        opened_by=body.get("opened_by") or "",
        hypothesis=body.get("hypothesis") or "",
        linked_receipt_ids=body.get("linked_receipt_ids"),
        linked_anomaly_flag_ids=body.get("linked_anomaly_flag_ids"),
        linked_link_graph_query_id=body.get("linked_link_graph_query_id"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/cases/note", methods=["POST"])
def cases_note_api():
    body = request.get_json(silent=True) or {}
    rec = case_file_mod.add_note(
        case_id=body.get("case_id") or "",
        author=body.get("author") or "",
        body=body.get("body") or "",
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/cases/hypotheses", methods=["POST"])
def cases_hypotheses_api():
    body = request.get_json(silent=True) or {}
    rec = case_file_mod.add_hypothesis(
        case_id=body.get("case_id") or "",
        hypothesis_text=body.get("hypothesis_text") or "",
        is_deception_hypothesis=body.get("is_deception_hypothesis"),
        diagnostic_evidence_for=body.get("diagnostic_evidence_for"),
        diagnostic_evidence_against=body.get("diagnostic_evidence_against"),
        weight=body.get("weight"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/osint", methods=["GET", "POST"])
def osint_api():
    if request.method == "GET":
        return jsonify({"spec": case_file_mod.OSINT_SPEC, "rows": case_file_mod.list_osint()})
    body = request.get_json(silent=True) or {}
    rec = case_file_mod.add_osint(
        finding=body.get("finding") or "",
        source_category=body.get("source_category") or "",
        source_url=body.get("source_url") or "",
        independence_verified=body.get("independence_verified"),
        case_id=body.get("case_id"),
        campaign_cluster_id=body.get("campaign_cluster_id"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/campaigns")
def campaigns_page():
    return render_template("campaign.html", clusters=list(reversed(campaign_mod.list_clusters()))[:50])


@app.route("/v1/campaigns", methods=["GET", "POST"])
def campaigns_api():
    if request.method == "GET":
        return jsonify(
            {
                "spec": campaign_mod.SPEC,
                "hard_binding": campaign_mod.HARD_BINDING,
                "clusters": campaign_mod.list_clusters(),
                "reviews": campaign_mod.list_reviews(),
            }
        )
    body = request.get_json(silent=True) or {}
    rec = campaign_mod.open_cluster(
        cohort_vertical=body.get("cohort_vertical") or "",
        member_operator_ids=body.get("member_operator_ids"),
        source_anomaly_flag_ids=body.get("source_anomaly_flag_ids"),
        source_link_graph_query_id=body.get("source_link_graph_query_id"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/campaigns/ttp", methods=["POST"])
def campaigns_ttp_api():
    body = request.get_json(silent=True) or {}
    rec = campaign_mod.attach_ttp(
        campaign_cluster_id=body.get("campaign_cluster_id") or "",
        disarm_technique_id=body.get("disarm_technique_id") or "",
        evidence_receipt_ids=body.get("evidence_receipt_ids"),
        classified_by=body.get("classified_by") or "human_analyst",
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/campaigns/causal", methods=["POST"])
def campaigns_causal_api():
    body = request.get_json(silent=True) or {}
    rec = campaign_mod.review_edge(
        link_graph_edge_id=body.get("link_graph_edge_id") or "",
        claimed_relationship=body.get("claimed_relationship") or "",
        confounder_considered=body.get("confounder_considered"),
        confounder_ruled_out=body.get("confounder_ruled_out") is True
        or str(body.get("confounder_ruled_out") or "").lower() in ("1", "true", "yes"),
        reviewed_by=body.get("reviewed_by") or "",
        campaign_cluster_id=body.get("campaign_cluster_id"),
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/opsec")
def opsec_page():
    return render_template(
        "opsec.html",
        reviews=opsec_mod.list_reviews(),
        canaries=honey_receipt_mod.list_canaries(),
    )


@app.route("/v1/opsec", methods=["GET", "POST"])
def opsec_api():
    if request.method == "GET":
        return jsonify({"spec": opsec_mod.SPEC, "reviews": opsec_mod.list_reviews()})
    body = request.get_json(silent=True) or {}
    rec = opsec_mod.record(
        surface=body.get("surface") or "",
        critical_info_identified=body.get("critical_info_identified") or "",
        threat_actor=body.get("threat_actor") or "",
        vulnerability=body.get("vulnerability") or "",
        risk_rank=body.get("risk_rank") or "",
        countermeasure=body.get("countermeasure") or "",
        countermeasure_status=body.get("countermeasure_status") or "PROPOSED",
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/canary-receipts", methods=["GET", "POST"])
def canary_receipts_api():
    if request.method == "GET":
        return jsonify({"spec": honey_receipt_mod.SPEC, "canaries": honey_receipt_mod.list_canaries()})
    body = request.get_json(silent=True) or {}
    rec = honey_receipt_mod.plant(disguised_as=body.get("disguised_as") or "")
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/canary-receipts/probe", methods=["POST"])
def canary_probe_api():
    body = request.get_json(silent=True) or {}
    rec = honey_receipt_mod.probe(
        canary_id=body.get("canary_id") or "",
        accessed_by=body.get("accessed_by") or "",
        access_method=body.get("access_method") or "",
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/ido")
def ido_page():
    return render_template("ido.html", catalog=ido_mod.catalog())


@app.route("/v1/inbound", methods=["GET", "POST"])
def inbound_api():
    if request.method == "GET":
        return jsonify({"spec": inbound_mod.SPEC, "checks": inbound_mod.list_checks()})
    body = request.get_json(silent=True) or {}
    rec = inbound_mod.check(
        signal_type=body.get("signal_type") or "",
        signal_id=body.get("signal_id") or "",
        submitted_by=body.get("submitted_by") or "",
        correlation_cluster_id=body.get("correlation_cluster_id"),
        disposition=body.get("disposition"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/ido", methods=["GET", "POST"])
def ido_api():
    if request.method == "GET":
        return jsonify(ido_mod.catalog())
    body = request.get_json(silent=True) or {}
    rec = ido_mod.state_requirement(
        stated_by=body.get("stated_by") or "",
        question=body.get("question") or "",
        cohort_vertical=body.get("cohort_vertical"),
        edge_types=body.get("edge_types") or (body.get("tasked_watch") or {}).get("edge_types"),
        atlas_technique_ids=body.get("atlas_technique_ids")
        or (body.get("tasked_watch") or {}).get("atlas_technique_ids"),
        disarm_technique_ids=body.get("disarm_technique_ids")
        or (body.get("tasked_watch") or {}).get("disarm_technique_ids"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/ido/satisfy", methods=["POST"])
def ido_satisfy_api():
    body = request.get_json(silent=True) or {}
    rec = ido_mod.satisfy(
        requirement_id=body.get("requirement_id") or "",
        case_id=body.get("case_id") or "",
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/ido/feedback", methods=["POST"])
def ido_feedback_api():
    body = request.get_json(silent=True) or {}
    rec = ido_mod.feedback(
        source=body.get("source") or "",
        source_id=body.get("source_id") or "",
        new_requirement_id=body.get("new_requirement_id"),
        updated_baseline_id=body.get("updated_baseline_id"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/stix")
def stix_page():
    return render_template("stix.html", bundles=stix_export_mod.list_bundles())


@app.route("/v1/stix", methods=["GET", "POST"])
def stix_api():
    if request.method == "GET":
        return jsonify(
            {
                "spec": stix_export_mod.SPEC,
                "stix_version": stix_export_mod.STIX_VERSION,
                "taxii": stix_export_mod.TAXII,
                "bundles": stix_export_mod.list_bundles(),
                "relationships": stix_export_mod.list_relationships(),
            }
        )
    body = request.get_json(silent=True) or {}
    rec = stix_export_mod.export_bundle(
        source_receipt_ids=body.get("source_receipt_ids"),
        atlas_technique_ids=body.get("atlas_technique_ids"),
        disarm_technique_ids=body.get("disarm_technique_ids"),
        attack_technique_ids=body.get("attack_technique_ids"),
        relationship_ids=body.get("relationship_ids"),
        shared_with=body.get("shared_with"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/stix/relationships", methods=["POST"])
def stix_rel_api():
    body = request.get_json(silent=True) or {}
    rec = stix_export_mod.link(
        source_ref=body.get("source_ref") or "",
        target_ref=body.get("target_ref") or "",
        relationship_type=body.get("relationship_type") or "",
        evidence_receipt_ids=body.get("evidence_receipt_ids"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/tlog")
def tlog_page():
    return render_template("tlog.html", trees=tlog_mod.list_trees())


@app.route("/v1/tlog", methods=["GET", "POST"])
def tlog_api():
    if request.method == "GET":
        return jsonify(
            {
                "spec": tlog_mod.SPEC,
                "rfc": tlog_mod.RFC,
                "trees": tlog_mod.list_trees(),
                "gossip": tlog_mod.list_gossip(),
            }
        )
    body = request.get_json(silent=True) or {}
    rec = tlog_mod.snapshot(receipt_hashes=body.get("receipt_hashes") or body.get("source_receipt_ids"))
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/tlog/inclusion", methods=["POST"])
def tlog_inclusion_api():
    body = request.get_json(silent=True) or {}
    rec = tlog_mod.prove_inclusion(
        tree_id=body.get("tree_id") or "",
        receipt_id=body.get("receipt_id") or body.get("receipt_hash") or "",
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/tlog/consistency", methods=["POST"])
def tlog_consistency_api():
    body = request.get_json(silent=True) or {}
    rec = tlog_mod.prove_consistency(
        old_tree_id=body.get("old_tree_id") or "",
        new_tree_id=body.get("new_tree_id") or "",
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/tlog/gossip", methods=["POST"])
def tlog_gossip_api():
    body = request.get_json(silent=True) or {}
    rec = tlog_mod.gossip(
        tree_id=body.get("tree_id") or "",
        observed_root_hash=body.get("observed_root_hash") or "",
        observed_by=body.get("observed_by") or "",
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/media-provenance", methods=["GET", "POST"])
def media_provenance_api():
    if request.method == "GET":
        return jsonify({"spec": media_provenance_mod.SPEC, "checks": media_provenance_mod.list_checks()})
    body = request.get_json(silent=True) or {}
    rec = media_provenance_mod.check(
        receipt_id=body.get("receipt_id") or "",
        media_hash=body.get("media_hash") or "",
        c2pa_manifest_present=body.get("c2pa_manifest_present") or False,
        c2pa_signature_valid=body.get("c2pa_signature_valid"),
        issuing_cert_chain_trusted=body.get("issuing_cert_chain_trusted"),
        ai_involvement_disclosed=body.get("ai_involvement_disclosed"),
        hard_binding_intact=body.get("hard_binding_intact"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/playbooks", methods=["GET", "POST"])
def playbooks_api():
    if request.method == "GET":
        return jsonify(auto_response_mod.catalog())
    body = request.get_json(silent=True) or {}
    rec = auto_response_mod.register(
        name=body.get("name") or "",
        trigger_source=body.get("trigger_source") or "",
        action=body.get("action") or "",
        created_by=body.get("created_by") or "",
        trigger_condition=body.get("trigger_condition") if isinstance(body.get("trigger_condition"), dict) else None,
        max_duration_ms=body.get("max_duration_ms"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/playbooks/fire", methods=["POST"])
def playbooks_fire_api():
    body = request.get_json(silent=True) or {}
    rec = auto_response_mod.fire(
        playbook_id=body.get("playbook_id") or "",
        trigger_ref_id=body.get("trigger_ref_id") or "",
        payload=body.get("payload") if isinstance(body.get("payload"), dict) else None,
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/playbooks/override", methods=["POST"])
def playbooks_override_api():
    body = request.get_json(silent=True) or {}
    rec = auto_response_mod.override(
        execution_id=body.get("execution_id") or "",
        overridden_by=body.get("overridden_by") or "",
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/vrs", methods=["GET", "POST"])
def vrs_api():
    if request.method == "GET":
        return jsonify(vrs_mod.catalog())
    body = request.get_json(silent=True) or {}
    rec = vrs_mod.register(
        operator_org_id=body.get("operator_org_id") or "",
        responder_endpoint=body.get("responder_endpoint") or "",
        verification_scope=body.get("verification_scope"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/vrs/request", methods=["POST"])
def vrs_request_api():
    body = request.get_json(silent=True) or {}
    rec = vrs_mod.request_verify(
        requesting_receipt_id=body.get("requesting_receipt_id") or "",
        target_org_id=body.get("target_org_id") or "",
        edge_type=body.get("edge_type") or "shared_counterparty",
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/vrs/answer", methods=["POST"])
def vrs_answer_api():
    body = request.get_json(silent=True) or {}
    rec = vrs_mod.answer(request_id=body.get("request_id") or "", response=body.get("response") or "")
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/ontology", methods=["GET", "POST"])
def ontology_api():
    if request.method == "GET":
        return jsonify(ontology_links_mod.catalog())
    body = request.get_json(silent=True) or {}
    rec = ontology_links_mod.register_link_type(
        name=body.get("name") or "",
        from_object_type_id=body.get("from_object_type_id") or "",
        to_object_type_id=body.get("to_object_type_id") or "",
        resolution=body.get("resolution") or "",
        registered_by=body.get("registered_by") or "",
        match_property=body.get("match_property"),
        coded_resolver_ref=body.get("coded_resolver_ref"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/revocation", methods=["GET", "POST"])
def revocation_api():
    if request.method == "GET":
        return jsonify(revocation_mod.catalog())
    body = request.get_json(silent=True) or {}
    rec = revocation_mod.open_registry(
        issuer_org_id=body.get("issuer_org_id") or "",
        mechanism=body.get("mechanism") or "",
        purpose=body.get("purpose") or "revocation",
        status_list_url=body.get("status_list_url"),
        accumulator_state_ref=body.get("accumulator_state_ref"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/revocation/track", methods=["POST"])
def revocation_track_api():
    body = request.get_json(silent=True) or {}
    rec = revocation_mod.track(
        registry_id=body.get("registry_id") or "",
        attestation_type=body.get("attestation_type") or "",
        attestation_ref_id=body.get("attestation_ref_id") or "",
        status_list_index=body.get("status_list_index"),
        refresh_ttl_ms=body.get("refresh_ttl_ms"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/revocation/status", methods=["POST"])
def revocation_status_api():
    body = request.get_json(silent=True) or {}
    rec = revocation_mod.set_status(
        entry_id=body.get("entry_id") or "",
        current_status=body.get("current_status") or "",
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/bridging", methods=["GET", "POST"])
def bridging_api():
    if request.method == "GET":
        return jsonify(bridging_mod.catalog())
    body = request.get_json(silent=True) or {}
    rec = bridging_mod.rate(
        flag_id=body.get("flag_id") or "",
        reviewer_org_id=body.get("reviewer_org_id") or "",
        rating=body.get("rating") or "",
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/bridging/score", methods=["POST"])
def bridging_score_api():
    body = request.get_json(silent=True) or {}
    rec = bridging_mod.score(flag_id=body.get("flag_id") or "")
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/live-channel", methods=["GET", "POST"])
def live_channel_api():
    if request.method == "GET":
        return jsonify(live_channel_mod.catalog())
    body = request.get_json(silent=True) or {}
    rec = live_channel_mod.register_contact(
        claimed_identity_ref=body.get("claimed_identity_ref") or "",
        callback=body.get("callback") or "",
        legal_person=body.get("legal_person") or "",
        public_key_b64=body.get("public_key_b64"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/live-channel/challenge", methods=["POST"])
def live_channel_challenge_api():
    body = request.get_json(silent=True) or {}
    rec = live_channel_mod.issue_challenge(
        claimed_identity_ref=body.get("claimed_identity_ref") or "",
        channel=body.get("channel") or "",
        out_of_band_method=body.get("out_of_band_method") or "callback_on_file",
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/live-channel/respond", methods=["POST"])
def live_channel_respond_api():
    body = request.get_json(silent=True) or {}
    if body.get("signature_b64"):
        rec = live_channel_mod.respond_signed(
            challenge_id=body.get("challenge_id") or "",
            signature_b64=body.get("signature_b64") or "",
        )
    else:
        rec = live_channel_mod.respond(challenge_id=body.get("challenge_id") or "", nonce=body.get("nonce") or "")
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/live-channel/gate", methods=["POST"])
def live_channel_gate_api():
    body = request.get_json(silent=True) or {}
    rec = live_channel_mod.gate_instruction(
        challenge_id=body.get("challenge_id") or "",
        instruction_type=body.get("instruction_type") or "",
        amount=body.get("amount"),
        bond_id=body.get("bond_id"),
        media_evidence_claimed=body.get("media_evidence_claimed"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/pop-breaker", methods=["GET", "POST"])
def pop_breaker_api():
    if request.method == "GET":
        return jsonify(pop_breaker_mod.catalog())
    body = request.get_json(silent=True) or {}
    rec = pop_breaker_mod.set_threshold(
        metric=body.get("metric") or "",
        scope=body.get("scope") or "",
        level_1_threshold=body.get("level_1_threshold"),
        level_1_pause_ms=body.get("level_1_pause_ms"),
        level_2_threshold=body.get("level_2_threshold"),
        level_2_pause_ms=body.get("level_2_pause_ms"),
        level_3_threshold=body.get("level_3_threshold"),
        scope_id=body.get("scope_id"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/pop-breaker/evaluate", methods=["POST"])
def pop_breaker_eval_api():
    body = request.get_json(silent=True) or {}
    rec = pop_breaker_mod.evaluate(
        body.get("ticks") if isinstance(body.get("ticks"), list) else [],
        threshold_id=body.get("threshold_id") or "",
    )
    return jsonify(rec), (201 if rec.get("ok") and rec.get("triggered_at") else (200 if rec.get("ok") else 409))


@app.route("/v1/pop-breaker/resume", methods=["POST"])
def pop_breaker_resume_api():
    body = request.get_json(silent=True) or {}
    rec = pop_breaker_mod.resume(event_id=body.get("event_id") or "", resumed_by=body.get("resumed_by") or "")
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/zkml", methods=["GET", "POST"])
def zkml_api():
    if request.method == "GET":
        return jsonify(zkml_spike_mod.catalog())
    body = request.get_json(silent=True) or {}
    rec = zkml_spike_mod.record_measurement(
        classifier_model_id=body.get("classifier_model_id") or "",
        proof_generation_time_ms=body.get("proof_generation_time_ms"),
        output_drift=body.get("output_drift"),
        gpu_acceleration_cleared=body.get("gpu_acceleration_cleared"),
        notes=body.get("notes"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/zkml/proof", methods=["POST"])
def zkml_proof_api():
    body = request.get_json(silent=True) or {}
    rec = zkml_spike_mod.attach_proof(
        receipt_id=body.get("receipt_id") or "",
        classifier_model_id=body.get("classifier_model_id") or "",
        public_output=body.get("public_output"),
        private_input_commitment=body.get("private_input_commitment"),
        proof_blob_ref=body.get("proof_blob_ref"),
    )
    return jsonify(rec), 409


@app.route("/v1/exposure-bond", methods=["GET", "POST"])
def exposure_bond_api():
    if request.method == "GET":
        return jsonify(exposure_bond_mod.catalog())
    body = request.get_json(silent=True) or {}
    rec = exposure_bond_mod.post(
        legal_person=body.get("legal_person") or "",
        posted=body.get("posted"),
        covers_ref=body.get("covers_ref") or "",
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/exposure-bond/covers", methods=["POST"])
def exposure_bond_covers_api():
    body = request.get_json(silent=True) or {}
    rec = exposure_bond_mod.covers(bond_id=body.get("bond_id") or "", value_at_risk=body.get("value_at_risk"))
    return jsonify(rec), (200 if rec.get("covers") else 409)


@app.route("/v1/head-lease", methods=["GET", "POST"])
def head_lease_api():
    if request.method == "GET":
        return jsonify(head_lease_mod.catalog())
    body = request.get_json(silent=True) or {}
    rec = head_lease_mod.issue(
        subject_ref=body.get("subject_ref") or "",
        head_hash=body.get("head_hash") or "",
        ttl_ms=body.get("ttl_ms"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/head-lease/refresh", methods=["POST"])
def head_lease_refresh_api():
    body = request.get_json(silent=True) or {}
    rec = head_lease_mod.refresh(
        lease_id=body.get("lease_id") or "",
        head_hash=body.get("head_hash") or "",
        ttl_ms=body.get("ttl_ms"),
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/head-lease/verify", methods=["POST"])
def head_lease_verify_api():
    body = request.get_json(silent=True) or {}
    rec = head_lease_mod.verify(
        lease_id=body.get("lease_id") or "",
        current_head_hash=body.get("current_head_hash") or body.get("head_hash") or "",
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/hinge", methods=["GET", "POST"])
def hinge_api():
    if request.method == "GET":
        return jsonify(hinge_mod.catalog())
    body = request.get_json(silent=True) or {}
    rec = hinge_mod.rate(
        flag_id=body.get("flag_id") or "",
        reviewer_org_id=body.get("reviewer_org_id") or "",
        rating=body.get("rating") or "",
        falsifier=body.get("falsifier") or "",
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/hinge/adjudicate", methods=["POST"])
def hinge_adjudicate_api():
    body = request.get_json(silent=True) or {}
    rec = hinge_mod.adjudicate(flag_id=body.get("flag_id") or "")
    return jsonify(rec)


@app.route("/v1/stranger-graph", methods=["GET"])
def stranger_graph_api():
    root_type = (request.args.get("root_type") or "receipt_id").strip()
    root_id = (request.args.get("root_id") or "").strip()
    hops = request.args.get("max_hops")
    if hops and str(hops) not in ("", "0", "1", "2"):
        return jsonify(stranger_graph_mod.breath({"query": {"max_hops": 3}})), 409
    hop_n = int(hops) if hops in ("0", "1", "2") else 1
    if not root_id:
        return jsonify(
            stranger_graph_mod.breath(
                {"query": {"max_hops": hop_n}, "nodes": [], "edges": []},
                verify_path="/verify",
            )
        )
    rec = stranger_graph_mod.from_bind_rows(
        db.list_bind_events_chronological(limit=5000),
        root_type=root_type,
        root_id=root_id,
        verify_path="/verify",
        max_hops=hop_n,
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/media-untrusted", methods=["GET"])
def media_untrusted_api():
    return jsonify(media_untrusted_mod.stance())


@app.route("/v1/keydir", methods=["GET", "POST"])
def keydir_api():
    if request.method == "GET":
        return jsonify(key_transparency_mod.catalog())
    body = request.get_json(silent=True) or {}
    rec = key_transparency_mod.publish(
        epoch=body.get("epoch") or "",
        fingerprint=body.get("fingerprint"),
        purpose=body.get("purpose") or "receipt_signing",
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/keydir/equivocation", methods=["GET"])
def keydir_equivocation_api():
    return jsonify(key_transparency_mod.equivocation())


@app.route("/v1/keydir/inclusion", methods=["POST"])
def keydir_inclusion_api():
    body = request.get_json(silent=True) or {}
    rec = key_transparency_mod.prove_inclusion(fingerprint=body.get("fingerprint") or "")
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/keydir/absence", methods=["POST"])
def keydir_absence_api():
    body = request.get_json(silent=True) or {}
    rec = key_transparency_mod.prove_absence(
        epoch=body.get("epoch") or "",
        fingerprint=body.get("fingerprint") or "",
    )
    return jsonify(rec)


@app.route("/v1/absence", methods=["POST"])
def absence_api():
    body = request.get_json(silent=True) or {}
    rec = absence_mod.prove(
        db.list_bind_events_chronological(limit=5000),
        fuse_id=body.get("fuse_id") or "",
        job_id=body.get("job_id"),
        t0=body.get("t0") or "",
        t1=body.get("t1") or "",
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/policy-transcript", methods=["GET", "POST"])
def policy_transcript_api():
    if request.method == "GET":
        return jsonify(
            {
                "spec": policy_transcript_mod.SPEC,
                "zk_circuit": False,
                "ezkl": False,
                "policy_hash": policy_transcript_mod.policy_hash(),
                "plain": "Re-run preview. This is not a SNARK.",
            }
        )
    body = request.get_json(silent=True) or {}
    rec = policy_transcript_mod.evaluate(public_inputs=body.get("public_inputs") or body)
    return jsonify(rec)


@app.route("/v1/policy-transcript/verify", methods=["POST"])
def policy_transcript_verify_api():
    body = request.get_json(silent=True) or {}
    rec = policy_transcript_mod.verify(body)
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/exclusive-session", methods=["POST"])
def exclusive_session_api():
    body = request.get_json(silent=True) or {}
    rec = exclusive_session_mod.open_session(
        db.list_bind_events_chronological(limit=5000),
        fuse_id=body.get("fuse_id") or "",
        job_id=body.get("job_id") or "",
        challenge_id=body.get("challenge_id") or "",
        bond_id=body.get("bond_id") or "",
        amount=body.get("amount") or "",
        public_inputs=body.get("public_inputs") or {},
        t0=body.get("t0") or "",
        t1=body.get("t1") or "",
        media_evidence_claimed=body.get("media_evidence_claimed"),
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/signing-custody", methods=["GET", "POST"])
def signing_custody_api():
    if request.method == "GET":
        return jsonify(signing_custody_mod.status())
    body = request.get_json(silent=True) or {}
    rec = signing_custody_mod.record_ceremony(
        custodians=body.get("custodians") or [],
        m=body.get("m") if body.get("m") is not None else 0,
        n=body.get("n") if body.get("n") is not None else 0,
        note=body.get("note") or "",
    )
    st = signing_custody_mod.status()
    rec["status_after"] = st
    rec["hsm"] = False
    rec["quorum_active"] = False
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/campaigns/status", methods=["POST"])
def campaigns_status_api():
    body = request.get_json(silent=True) or {}
    rec = campaign_mod.set_status(
        campaign_cluster_id=body.get("campaign_cluster_id") or "",
        status=body.get("status") or "",
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/campaigns/fimi", methods=["POST"])
def campaigns_fimi_api():
    body = request.get_json(silent=True) or {}
    rec = campaign_mod.set_fimi_tier(
        campaign_cluster_id=body.get("campaign_cluster_id") or "",
        actor_tier=body.get("actor_tier") or "",
        tier_rationale=body.get("tier_rationale") or "",
        set_by=body.get("set_by") or "",
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/cases/status", methods=["POST"])
def cases_status_api():
    body = request.get_json(silent=True) or {}
    rec = case_file_mod.set_status(
        case_id=body.get("case_id") or "",
        status=body.get("status") or "",
        resolution=body.get("resolution"),
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/triage", methods=["GET", "POST"])
def triage_api():
    if request.method == "GET":
        return jsonify({"spec": case_file_mod.TRIAGE_SPEC, "rows": case_file_mod.list_triage()})
    body = request.get_json(silent=True) or {}
    rec = case_file_mod.ingest_triage(
        source=body.get("source") or "",
        source_id=body.get("source_id") or "",
        extra=body,
    )
    return jsonify(rec), (201 if rec.get("ok") else 409)


@app.route("/v1/triage/enrich", methods=["POST"])
def triage_enrich_api():
    body = request.get_json(silent=True) or {}
    rec = case_file_mod.enrich_triage(
        triage_id=body.get("triage_id") or "",
        severity=body.get("severity") or "",
        actor_history_ref=body.get("actor_history_ref"),
        asset_criticality=body.get("asset_criticality"),
        recent_related_flags=body.get("recent_related_flags"),
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/triage/claim", methods=["POST"])
def triage_claim_api():
    body = request.get_json(silent=True) or {}
    rec = case_file_mod.claim_triage(
        triage_id=body.get("triage_id") or "",
        assigned_to=body.get("assigned_to") or "",
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/v1/triage/dispose", methods=["POST"])
def triage_dispose_api():
    body = request.get_json(silent=True) or {}
    rec = case_file_mod.dispose_triage(
        triage_id=body.get("triage_id") or "",
        disposition=body.get("disposition") or "",
        disposition_reason=body.get("disposition_reason") or "",
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/harm-tiers")
def harm_tiers_page():
    result = None
    tier = (request.args.get("tier") or "").strip()
    if tier:
        result = harm_tiers_mod.classify(
            tier=tier,
            auto_act=request.args.get("auto_act") == "1",
            match_hash=request.args.get("match_hash"),
        )
    return render_template("harm_tiers.html", schema=harm_tiers_mod.schema(), result=result)


@app.route("/v1/harm-tiers", methods=["GET", "POST"])
def harm_tiers_api():
    if request.method == "GET":
        return jsonify(harm_tiers_mod.schema())
    body = request.get_json(silent=True) or {}
    rec = harm_tiers_mod.classify(
        tier=body.get("tier"),
        auto_act=bool(body.get("auto_act")),
        match_hash=body.get("match_hash"),
    )
    return jsonify(rec), (200 if rec.get("ok") else 409)


@app.route("/harm")
def harm_page():
    return render_template(
        "challenge.html",
        title="Harm syndromic",
        tag="Item 110",
        heading="Sub-threshold signals that later hurt",
        subtitle="Tightening auto-applies fail-closed. Loosening always needs a human. The change is receipted.",
        rows=list(reversed(challenge_mod.list_harms()))[:50],
    )


@app.route("/v1/harm", methods=["GET", "POST"])
def harm_api():
    if request.method == "GET":
        return jsonify(
            {
                "spec": challenge_mod.HARM_SPEC,
                "reports": challenge_mod.list_harms(),
                "clusters": challenge_mod.cluster_counts(),
                "adjustments": challenge_mod.list_adjustments(),
                "n": challenge_mod.CLUSTER_REPEAT_N,
            }
        )
    body = request.get_json(silent=True) or {}
    rec = challenge_mod.report_harm(
        harm_description=body.get("harm_description") or "",
        preceding_signals=body.get("preceding_signals") if isinstance(body.get("preceding_signals"), list) else [],
    )
    return jsonify(rec), 201


@app.route("/v1/harm/adjust", methods=["POST"])
def harm_adjust_api():
    body = request.get_json(silent=True) or {}
    out = challenge_mod.propose_adjustment(
        erra_rule_id=body.get("erra_rule_id") or "",
        old_threshold=float(body.get("old_threshold") or 0),
        new_threshold=float(body.get("new_threshold") or 0),
        cluster_id=body.get("cluster_id") or "",
        approved=bool(body.get("approved")),
        verify_url=advertised_url(),
    )
    return jsonify(out), (200 if out.get("ok") else 409)


@app.route("/freshness")
def freshness_page():
    sample = challenge_mod.freshness_check(
        bind_id="unset",
        erra_signal=None,
        velaru_proof=None,
    )
    return render_template(
        "challenge.html",
        title="Joint freshness",
        tag="Item 111",
        heading="HLC pairing, not wall-clock",
        subtitle=sample["plain"],
        payload=sample,
    )


@app.route("/v1/freshness", methods=["POST"])
def freshness_api():
    body = request.get_json(silent=True) or {}
    return jsonify(
        challenge_mod.freshness_check(
            bind_id=body.get("bind_id") or "",
            erra_signal=body.get("erra_signal") if isinstance(body.get("erra_signal"), dict) else None,
            velaru_proof=body.get("velaru_proof") if isinstance(body.get("velaru_proof"), dict) else None,
        )
    )


@app.route("/standing")
def standing_page():
    event_id = (request.args.get("event_id") or "").strip()
    row = db.get_bind_event(event_id) if event_id else None
    rows = db.list_bind_events_chronological(limit=500)
    packet = standing_mod.certification_packet(row) if row else None
    ings = standing_mod.ingredients(row, rows) if row else None
    return render_template(
        "standing.html",
        event_id=event_id,
        packet=packet,
        ingredients=ings,
        audit=standing_mod.binding_audit(),
        forbidden=sorted(standing_mod.FORBIDDEN_REDACT),
    )


@app.route("/v1/standing")
def standing_api():
    event_id = (request.args.get("event_id") or "").strip()
    rows = db.list_bind_events_chronological(limit=500)
    row = db.get_bind_event(event_id) if event_id else None
    body = {"spec": standing_mod.SPEC_902, "audit": standing_mod.binding_audit(), "live_fre_902_cert": False}
    if row:
        body["packet"] = standing_mod.certification_packet(row)
        body["ingredients"] = standing_mod.ingredients(row, rows)
        body["responsible_identity"] = standing_mod.responsible_identity(row)
    return jsonify(body)


@app.route("/v1/standing/redact", methods=["POST"])
def standing_redact_api():
    body = request.get_json(silent=True) or {}
    fields = body.get("fields") if isinstance(body.get("fields"), list) else []
    check = standing_mod.validate_redaction(fields)
    if not check["ok"]:
        return jsonify(check), 409
    rec = standing_mod.redaction_event(
        event_id=body.get("event_id") or "",
        fields=fields,
        actor=body.get("responsible_identity"),
    )
    return jsonify(rec), 201


@app.route("/shifts")
def shifts_page():
    return render_template("shifts.html", result=None)


@app.route("/v1/shifts/anomaly", methods=["POST"])
def shifts_anomaly_api():
    body = request.get_json(silent=True) or {}
    hours = body.get("hours") if isinstance(body.get("hours"), list) else []
    return jsonify(vertical_surfaces_mod.shift_anomaly(hours))


@app.route("/shadow")
def shadow_page():
    employer = (request.args.get("employer_hash") or "").strip()
    result = vertical_surfaces_mod.reconstruct(employer) if employer else None
    return render_template("shadow.html", result=result)


@app.route("/v1/shadow", methods=["GET", "POST"])
def shadow_api():
    if request.method == "GET":
        employer = (request.args.get("employer_hash") or "").strip()
        if not employer:
            return jsonify({"ok": False, "error": "employer_hash_required"}), 400
        return jsonify(vertical_surfaces_mod.reconstruct(employer))
    body = request.get_json(silent=True) or {}
    try:
        return jsonify(
            vertical_surfaces_mod.add_shadow(
                employer_hash=body.get("employer_hash") or "",
                feature=body.get("feature") or "",
                outcome=body.get("outcome") or "",
            )
        ), 201
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400


@app.route("/research/liveness")
def research_liveness():
    stub = vertical_surfaces_mod.research_stub(45, "Video-call liveness / deepfake")
    return render_template("research_stub.html", stub=stub)


@app.route("/research/reverse-image")
def research_reverse_image():
    stub = vertical_surfaces_mod.research_stub(46, "Reverse-image search")
    return render_template("research_stub.html", stub=stub)


@app.route("/research/cv-auth")
def research_cv_auth():
    stub = vertical_surfaces_mod.research_stub(47, "CV authentication (stitch/serial)")
    return render_template("research_stub.html", stub=stub)


@app.route("/.well-known/research.json")
def well_known_research():
    return jsonify(
        {
            "45": vertical_surfaces_mod.research_stub(45, "Video-call liveness / deepfake"),
            "46": vertical_surfaces_mod.research_stub(46, "Reverse-image search"),
            "47": vertical_surfaces_mod.research_stub(47, "CV authentication (stitch/serial)"),
        }
    )


@app.route("/listing-anomaly")
def listing_anomaly_page():
    return render_template("listing_anomaly.html", result=None)


@app.route("/v1/listing-anomaly", methods=["POST"])
def listing_anomaly_api():
    body = request.get_json(silent=True) or {}
    prices = body.get("prices") if isinstance(body.get("prices"), list) else []
    return jsonify(vertical_surfaces_mod.listing_price_anomaly(prices))


@app.route("/parametric")
def parametric_page():
    return render_template("parametric.html", stub=vertical_surfaces_mod.parametric_stub())


@app.route("/.well-known/parametric.json")
def well_known_parametric():
    return jsonify(vertical_surfaces_mod.parametric_stub())


def _trust_record_payload(*, did: str, fuse_id: str, metered: bool) -> dict:
    agent = agent_bureau_mod.get_agent(did) if did else agent_bureau_mod.agent_by_fuse(fuse_id)
    fid = fuse_id or ((agent or {}).get("fuse_id") or "")
    rows = db.list_bind_events_chronological(limit=5000)
    if fid:
        rows = [r for r in rows if str(r.get("fuse_id") or "") == fid]
    elif did:
        rows = []
    return agent_bureau_mod.trust_record(
        agent=agent,
        events=rows,
        disputes=agent_bureau_mod.list_disputes(),
        metered=metered,
    )


@app.route("/agents", methods=["GET", "POST"])
def agents_page():
    agent = None
    if request.method == "POST":
        try:
            agent = agent_bureau_mod.register_agent(
                public_key_b64=request.form.get("public_key_b64") or "",
                fuse_id=request.form.get("fuse_id") or "",
                label=request.form.get("label") or "",
            )
        except ValueError as e:
            flash(str(e), "error")
    return render_template("agents.html", agent=agent)


@app.route("/v1/agents/register", methods=["POST"])
def agents_register_api():
    body = request.get_json(silent=True) or {}
    try:
        agent = agent_bureau_mod.register_agent(
            public_key_b64=body.get("public_key_b64") or "",
            fuse_id=body.get("fuse_id") or "",
            label=body.get("label") or "",
        )
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    return jsonify(agent), 201


@app.route("/cdpi")
def cdpi_page():
    did = (request.args.get("did") or "").strip()
    fuse_id = (request.args.get("fuse_id") or "").strip()
    record = _trust_record_payload(did=did, fuse_id=fuse_id, metered=False) if (did or fuse_id) else None
    return render_template("cdpi.html", did=did, fuse_id=fuse_id, record=record)


@app.route("/v1/trust-record")
def trust_record_api():
    did = (request.args.get("did") or "").strip()
    fuse_id = (request.args.get("fuse_id") or "").strip()
    if not did and not fuse_id:
        return jsonify({"ok": False, "error": "did_or_fuse_id_required"}), 400
    row = authenticate_api_key()
    keyed = row is not None
    if keyed:
        db.increment_usage(row["account_id"], "hops")
    else:
        ok, msg = demo_limit.allow_demo(request)
        if not ok:
            return jsonify({"error": {"code": "rate_limited", "message": msg}}), 429
    return jsonify(_trust_record_payload(did=did, fuse_id=fuse_id, metered=keyed))


@app.route("/disputes", methods=["GET", "POST"])
def disputes_page():
    filed = None
    if request.method == "POST":
        try:
            filed = agent_bureau_mod.file_dispute(
                event_id=request.form.get("event_id") or "",
                reason=request.form.get("reason") or "",
                did=request.form.get("did") or "",
            )
        except ValueError as e:
            flash(str(e), "error")
    return render_template("disputes.html", filed=filed, disputes=list(reversed(agent_bureau_mod.list_disputes()))[:50])


@app.route("/v1/disputes", methods=["GET", "POST"])
def disputes_api():
    if request.method == "GET":
        return jsonify({"spec": "gate-dispute-v1", "disputes": agent_bureau_mod.list_disputes()})
    body = request.get_json(silent=True) or {}
    try:
        rec = agent_bureau_mod.file_dispute(
            event_id=body.get("event_id") or "",
            reason=body.get("reason") or "",
            did=body.get("did") or "",
        )
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    return jsonify(rec), 201


@app.route("/v1/disputes/<dispute_id>/resolve", methods=["POST"])
def disputes_resolve_api(dispute_id: str):
    body = request.get_json(silent=True) or {}
    try:
        rec = agent_bureau_mod.resolve_dispute(dispute_id, body.get("status") or "")
    except ValueError as e:
        code = 404 if str(e) == "not_found" else 400
        return jsonify({"ok": False, "error": str(e)}), code
    return jsonify(rec)


@app.route("/zk")
def zk_page():
    return render_template("zk_linkage.html", stub=agent_bureau_mod.zk_stub())


@app.route("/.well-known/zk-linkage.json")
def well_known_zk():
    return jsonify(agent_bureau_mod.zk_stub())


@app.route("/agent-registration")
def agent_registration_page():
    return render_template("agent_registration.html", spec=agent_bureau_mod.registration_spec())


@app.route("/.well-known/agent-registration.json")
def well_known_agent_registration():
    return jsonify(agent_bureau_mod.registration_spec())


@app.route("/spec/agent-registration/v0.1.md")
def agent_registration_md():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "spec", "agent-registration-v0.1.md")
    if not os.path.isfile(path):
        abort(404)
    with open(path, encoding="utf-8") as fh:
        return Response(fh.read(), mimetype="text/markdown; charset=utf-8")


@app.route("/interlock")
def interlock_page():
    return render_template("interlock.html", status=interlock_mod.status())


@app.route("/v1/interlock")
def interlock_api():
    return jsonify(interlock_mod.status())


@app.route("/v1/interlock/proof-test", methods=["GET", "POST"])
def interlock_proof_test_api():
    if request.method == "GET":
        return jsonify({"spec": interlock_mod.PROOF_SPEC, "drills": interlock_mod.list_drills()})
    rec = interlock_mod.run_proof_test(verify_url=advertised_url())
    return jsonify(rec), 201


@app.route("/precedence")
def precedence_page():
    body = {
        "vertical": request.args.get("vertical"),
        "state": request.args.get("state"),
        "mga_contract_terminated": request.args.get("mga_contract_terminated"),
        "annex_iii": request.args.get("annex_iii") == "1",
    }
    result = precedence_mod.resolve(body) if any(body.values()) else None
    return render_template("precedence.html", result=result, body=body)


@app.route("/v1/precedence", methods=["POST"])
def precedence_api():
    body = request.get_json(silent=True) or {}
    return jsonify(precedence_mod.resolve(body))


@app.route("/custody")
def custody_page():
    event_id = (request.args.get("event_id") or "").strip()
    result = None
    if event_id:
        result = custody_mod.lineage(
            db.list_bind_events_chronological(limit=5000), start_event_id=event_id
        )
    return render_template("custody.html", event_id=event_id, result=result)


@app.route("/v1/custody")
def custody_api():
    event_id = (request.args.get("event_id") or "").strip()
    receipt_hash = (request.args.get("receipt_hash") or "").strip()
    if not event_id and not receipt_hash:
        return jsonify({"ok": False, "error": "event_id_or_receipt_hash_required"}), 400
    return jsonify(
        custody_mod.lineage(
            db.list_bind_events_chronological(limit=5000),
            start_event_id=event_id or None,
            start_hash=receipt_hash or None,
        )
    )


@app.route("/.well-known/prefinality.json")
def well_known_prefinality():
    spec = prefinality_mod.manifest(advertised_url())
    spec["rtp_adapter"] = rtp_adapter_mod.spec(advertised_url())
    return jsonify(spec)


@app.route("/.well-known/prefinality-jwks.json")
def well_known_prefinality_jwks():
    return jsonify(prefinality_mod.jwks())


def _signature_audit():
    try:
        from gate import signature_audit as signature_audit_mod
    except ImportError:
        import signature_audit as signature_audit_mod
    return signature_audit_mod


@app.route("/.well-known/signature-audit.json")
def well_known_signature_audit():
    return jsonify(_signature_audit().publish()), 200, {"Cache-Control": "no-store"}


@app.route("/signature")
def signature_audit_page():
    return render_template("signature_audit.html", audit=_signature_audit().publish())


@app.route("/.well-known/issuing-mouth.json")
def well_known_issuing_mouth():
    return jsonify(issuing_mouth_mod.manifest(advertised_url()))


@app.route("/.well-known/spend-mandate.json")
def well_known_spend_mandate():
    return jsonify(spend_mandate_mod.spec(advertised_url()))


def _mandate_id_ok(mandate_id: str) -> bool:
    return bool(re.fullmatch(r"gmd_[a-f0-9]{16}", mandate_id or ""))


@app.route("/demo/mandate/bind", methods=["POST"])
def demo_mandate_bind():
    """Bind a spend mandate without an API key. Demo flag is stored on the row."""
    ok, msg = demo_limit.allow_demo(request)
    if not ok:
        return jsonify({"error": {"code": "rate_limited", "message": msg}}), 429
    body = request.get_json(silent=True) or {}
    blocked = fields.pii_error(body)
    if blocked:
        return blocked, 400
    out = spend_mandate_mod.bind(body, demo=True, public_url=advertised_url())
    if not out.get("ok"):
        return jsonify(out), 400
    return jsonify(out), 200


@app.route("/v1/mandate/bind", methods=["POST"])
def mandate_bind():
    if not _write_authorized():
        return jsonify({"error": "unauthorized"}), 401
    body = request.get_json(silent=True) or {}
    blocked = fields.pii_error(body)
    if blocked:
        return blocked, 400
    out = spend_mandate_mod.bind(body, demo=False, public_url=advertised_url())
    if not out.get("ok"):
        return jsonify(out), 400
    return jsonify(out), 200


@app.route("/v1/mandate/<mandate_id>", methods=["GET"])
def mandate_read(mandate_id: str):
    """Stranger read of a bound mandate. Terms are the point of the object."""
    if not _mandate_id_ok(mandate_id):
        return jsonify({"error": "unknown_mandate"}), 404
    out = spend_mandate_mod.fetch(mandate_id, public_url=advertised_url())
    if not out:
        return jsonify({"error": "unknown_mandate"}), 404
    return jsonify(out), 200


@app.route("/v1/mandate/<mandate_id>/revoke", methods=["POST"])
def mandate_revoke(mandate_id: str):
    if not _write_authorized():
        return jsonify({"error": "unauthorized"}), 401
    if not _mandate_id_ok(mandate_id):
        return jsonify({"error": "unknown_mandate"}), 404
    out = spend_mandate_mod.revoke(mandate_id, public_url=advertised_url())
    if not out:
        return jsonify({"error": "unknown_mandate"}), 404
    return jsonify(out), 200


@app.route("/issuing-mouth")
def issuing_mouth_page():
    return render_template(
        "issuing_mouth.html",
        public_url=advertised_url(),
        mouth=issuing_mouth_mod.manifest(advertised_url()),
        cfg=issuing_mouth_mod.config(),
    )


@app.route("/demo/issuing/mouth", methods=["POST"])
def demo_issuing_mouth():
    """Dogfood Issuing auth mouth without Stripe Issuing approval."""
    ok, msg = demo_limit.allow_demo(request)
    if not ok:
        return jsonify({"error": {"code": "rate_limited", "message": msg}}), 429
    body = request.get_json(silent=True) or {}
    blocked = fields.pii_error(body)
    if blocked:
        return blocked, 400
    auth = issuing_mouth_mod.dogfood_authorization(
        amount_cents=int(body.get("amount_cents") or 2500),
        merchant=(body.get("merchant") or "Acme Supplies").strip() or "Acme Supplies",
        agent_id=(body.get("agent_id") or "dogfood_agent").strip() or "dogfood_agent",
        max_amount=(body.get("max_amount") or "50.00").strip() or "50.00",
        expected_merchant=(body.get("expected_merchant") or None),
        merchant_category=(
            body.get("merchant_category") or "computer_software_stores"
        ),
        allowed_categories=body.get("allowed_categories"),
        platform_allowed_categories=body.get("platform_allowed_categories"),
        job_id=(body.get("job_id") or None),
        mandate_id=(body.get("mandate_id") or body.get("gate_mandate_id") or None),
        force_breach=bool(body.get("force_breach")),
    )
    if isinstance(body.get("authorization"), dict):
        auth = body["authorization"]

    def _eval(evaluate_body: dict) -> dict:
        return run_prefinality_evaluate(evaluate_body, account_id=None, demo=True)

    out = issuing_mouth_mod.decide(auth, evaluate_fn=_eval)
    out["demo"] = True
    out["signup_url"] = f"{advertised_url()}/signup"
    out["apply_issuing"] = "https://dashboard.stripe.com/issuing"
    return jsonify(out), 200


@app.route("/.well-known/x402-mouth.json")
def well_known_x402_mouth():
    return jsonify(
        x402_agent_demo_mod.manifest(
            advertised_url(),
            payto_configured=bool(x402_challenge_mod.payto_configured()),
            facilitator_ready=bool(x402_facilitator_mod.facilitator_ready()),
            placeholder_rejected=bool(
                x402_challenge_mod.payto_debug().get("placeholder_rejected")
            ),
        )
    )


@app.route("/x402-mouth")
def x402_mouth_page():
    m = x402_agent_demo_mod.manifest(
        advertised_url(),
        payto_configured=bool(x402_challenge_mod.payto_configured()),
        facilitator_ready=bool(x402_facilitator_mod.facilitator_ready()),
        placeholder_rejected=bool(
            x402_challenge_mod.payto_debug().get("placeholder_rejected")
        ),
    )
    return render_template(
        "x402_mouth.html",
        public_url=advertised_url(),
        mouth=m,
        cfg=m.get("x402_config") or {},
    )


@app.route("/demo/x402/agent", methods=["POST"])
def demo_x402_agent():
    """Dogfood: autonomous agent payment attempt → Gate evaluate → receipt (x402/AP2 frame)."""
    ok, msg = demo_limit.allow_demo(request)
    if not ok:
        return jsonify({"error": {"code": "rate_limited", "message": msg}}), 429
    body = request.get_json(silent=True) or {}
    blocked = fields.pii_error(body)
    if blocked:
        return blocked, 400

    def _eval(evaluate_body: dict) -> dict:
        return run_prefinality_evaluate(evaluate_body, account_id=None, demo=True)

    out = x402_agent_demo_mod.run_attempt(
        body,
        evaluate_fn=_eval,
        payto_configured=bool(x402_challenge_mod.payto_configured()),
        facilitator_ready=bool(x402_facilitator_mod.facilitator_ready()),
        placeholder_rejected=bool(
            x402_challenge_mod.payto_debug().get("placeholder_rejected")
        ),
        public_url=advertised_url(),
    )
    out["signup_url"] = f"{advertised_url()}/signup"
    bound.attach(out, 200, demo=True)
    return jsonify(out), 200


def _issuing_webhook_response(payload: dict, status: int = 200):
    """Realtime Issuing replies must carry Stripe-Version or Stripe discards them."""
    resp = jsonify(payload)
    resp.headers["Stripe-Version"] = issuing_mouth_mod.STRIPE_RESPONSE_API_VERSION
    return resp, status


@app.route("/v1/issuing/authorization", methods=["POST"])
def issuing_authorization_webhook():
    """Stripe Issuing realtime auth — respond approved true/false within ~2s."""
    payload = request.data
    sig = request.headers.get("Stripe-Signature", "")
    secret = issuing_mouth_mod.webhook_secret()
    try:
        from gate import issuing_commit as issuing_commit_mod
        from gate import issuing_sig as issuing_sig_mod
    except ImportError:
        import issuing_commit as issuing_commit_mod
        import issuing_sig as issuing_sig_mod

    def _eval_live(evaluate_body: dict) -> dict:
        return run_prefinality_evaluate(evaluate_body, account_id=None)

    def _eval_dev(evaluate_body: dict) -> dict:
        return run_prefinality_evaluate(evaluate_body, account_id=None, demo=True)

    if not secret and GATE_DEV_MODE:
        body = request.get_json(silent=True) or {}
        auth = body.get("data", {}).get("object") if isinstance(body.get("data"), dict) else body
        if not isinstance(auth, dict):
            return _issuing_webhook_response({"error": "authorization object required"}, 400)
        etype = str(body.get("type") or "")
        stripe_event_id = str(body.get("id") or "") if isinstance(body, dict) else ""
        rec = issuing_commit_mod.handle(
            auth=auth,
            stripe_event_id=stripe_event_id,
            etype=etype or "issuing_authorization.request",
            evaluate_fn=_eval_dev,
        )
        return _issuing_webhook_response(rec["stripe_response"], 200)

    if not secret:
        return _issuing_webhook_response({"error": "issuing webhook not configured"}, 500)
    try:
        event = issuing_sig_mod.construct_event(payload, sig, secret)
    except (ValueError, stripe.error.SignatureVerificationError):
        return _issuing_webhook_response({"error": "invalid signature"}, 400)

    etype = event.get("type") or ""
    obj = (event.get("data") or {}).get("object") if isinstance(event.get("data"), dict) else {}
    rec = issuing_commit_mod.handle(
        auth=obj if isinstance(obj, dict) else {},
        stripe_event_id=str(event.get("id") or ""),
        etype=etype,
        evaluate_fn=_eval_live,
    )
    return _issuing_webhook_response(rec["stripe_response"], 200)


@app.route("/.well-known/issuing-commit.json")
def well_known_issuing_commit():
    try:
        from gate import issuing_commit as issuing_commit_mod
        from gate import issuing_shadow as issuing_shadow_mod
    except ImportError:
        import issuing_commit as issuing_commit_mod
        import issuing_shadow as issuing_shadow_mod
    return jsonify({**issuing_commit_mod.persist_engine(), "shadow": issuing_shadow_mod.glance()})


@app.route("/v1/issuing/shadow")
def issuing_shadow_glance():
    try:
        from gate import issuing_shadow as issuing_shadow_mod
    except ImportError:
        import issuing_shadow as issuing_shadow_mod
    return jsonify(issuing_shadow_mod.glance())


@app.route("/v1/desk/promote", methods=["POST"])
def desk_promote_api():
    try:
        from gate import desk_promote as desk_promote_mod
    except ImportError:
        import desk_promote as desk_promote_mod
    body = request.get_json(silent=True) or {}
    return jsonify(
        desk_promote_mod.promote(
            case_id=str(body.get("case_id") or ""),
            rule=body.get("rule") if isinstance(body.get("rule"), dict) else None,
            note=str(body.get("note") or ""),
        )
    )


@app.route("/v1/issuing/halt", methods=["POST"])
def issuing_post_auth_halt():
    try:
        from gate import post_auth_halt as post_auth_halt_mod
    except ImportError:
        import post_auth_halt as post_auth_halt_mod
    body = request.get_json(silent=True) or {}
    return jsonify(
        post_auth_halt_mod.record(
            authorization_id=str(body.get("authorization_id") or ""),
            case_id=str(body.get("case_id") or ""),
            reason=str(body.get("reason") or "desk_flag"),
        )
    )


@app.route("/v1/issuing/authorization/<authorization_id>", methods=["GET"])
def issuing_authorization_receipt(authorization_id: str):
    """Stranger read of a stored Issuing decision. The webhook body to Stripe is only approved."""
    if not re.fullmatch(r"iauth_[A-Za-z0-9]+", authorization_id or ""):
        return jsonify({"error": "unknown_authorization"}), 404
    try:
        from gate import db as gate_db
    except ImportError:
        import db as gate_db
    row = gate_db.get_prefinality_evaluation_by_authorization(authorization_id)
    if not row or (row.get("rail") or "") != "issuing":
        return jsonify({"error": "unknown_authorization"}), 404
    amount = row.get("amount")
    try:
        amount_s = f"{float(amount):.2f}" if amount is not None else None
    except (TypeError, ValueError):
        amount_s = None
    decision = row.get("decision")
    receipt_jwt = row.get("receipt_jwt")
    verified = (
        prefinality_mod.verify_receipt_jwt(receipt_jwt) if receipt_jwt else {}
    )
    body = {
        "spec": issuing_mouth_mod.SPEC,
        "authorization_id": authorization_id,
        "decision": decision,
        "approved": (decision or "").upper() == "GO",
        "amount": amount_s,
        "currency": row.get("currency"),
        "counterparty": row.get("counterparty"),
        "merchant_category": row.get("merchant_category"),
        "signals": row.get("signals") or [],
        "fingerprint": row.get("fingerprint"),
        "created_at": row.get("created_at"),
        "demo": bool(row.get("demo")),
        "receipt": receipt_jwt,
        "verify_url": f"{advertised_url()}/v1/prefinality/verify",
    }
    if receipt_jwt:
        if verified.get("valid"):
            body["receipt_status"] = "valid"
        else:
            body["receipt_status"] = verified.get("reason") or "unverified"
        if verified.get("reason") == "expired":
            body["receipt_message"] = prefinality_mod.expired_receipt_copy(
                decision=decision,
                recorded_at=row.get("created_at"),
            )
    return jsonify(body), 200


@app.route("/.well-known/sink-mouth.json")
def well_known_sink_mouth():
    return jsonify(sink_mouth_mod.manifest(advertised_url()))


@app.route("/sink-mouth")
def sink_mouth_page():
    return render_template(
        "sink_mouth.html",
        public_url=advertised_url(),
        mouth=sink_mouth_mod.manifest(advertised_url()),
        cfg=sink_mouth_mod.config(),
    )


@app.route("/demo/sink/mouth", methods=["POST"])
def demo_sink_mouth():
    """Dogfood OCT sink mouth without Visa Direct / Fast Funds enrollment."""
    ok, msg = demo_limit.allow_demo(request)
    if not ok:
        return jsonify({"error": {"code": "rate_limited", "message": msg}}), 429
    body = request.get_json(silent=True) or {}
    blocked = fields.pii_error(body)
    if blocked:
        return blocked, 400
    push = sink_mouth_mod.dogfood_push(
        amount=str(body.get("amount") or "125.00"),
        sender=(body.get("sender") or "ADP Wisely Now").strip() or "ADP Wisely Now",
        agent_id=(body.get("agent_id") or "dogfood_sink").strip() or "dogfood_sink",
        max_amount=(body.get("max_amount") or "500.00").strip() or "500.00",
        expected_sender=(body.get("expected_sender") or None),
        program=(body.get("program") or "fast_funds").strip() or "fast_funds",
        force_breach=bool(body.get("force_breach")),
    )
    if isinstance(body.get("push"), dict):
        push = body["push"]

    def _eval(evaluate_body: dict) -> dict:
        return run_prefinality_evaluate(evaluate_body, account_id=None, demo=True)

    out = sink_mouth_mod.decide(push, evaluate_fn=_eval)
    out["demo"] = True
    out["signup_url"] = f"{advertised_url()}/signup"
    out["rfq_note"] = (
        "Real Fast Funds receive needs sponsor BIN enrollment "
        "(Column docs: typically 90–120 days). Dogfood proves Clear/Never now."
    )
    return jsonify(out), 200


@app.route("/demo/sink/aft", methods=["POST", "GET"])
def demo_sink_aft():
    """Illustrate issuer-side AFT Ix when this card funds an external wallet."""
    ok, msg = demo_limit.allow_demo(request)
    if not ok:
        return jsonify({"error": {"code": "rate_limited", "message": msg}}), 429
    body = request.get_json(silent=True) if request.method == "POST" else {}
    body = body or {}
    try:
        load = float(body.get("load_amount") or request.args.get("load_amount") or 100)
    except (TypeError, ValueError):
        load = 100.0
    out = sink_mouth_mod.aft_illustration(load_amount=load)
    out["demo"] = True
    return jsonify(out), 200


@app.route("/v1/sink/oct", methods=["POST"])
def sink_oct_webhook():
    """Inbound OCT / Fast Funds — accept only on Gate GO. Fail closed otherwise."""
    if not _sink_oct_authorized():
        return jsonify({"accepted": False, "error": {"code": "sink_auth_required"}}), 401
    body = request.get_json(silent=True) or {}
    push = body.get("data", {}).get("object") if isinstance(body.get("data"), dict) else body
    if not isinstance(push, dict):
        return jsonify({"error": "push object required", "accepted": False}), 400

    def _eval(evaluate_body: dict) -> dict:
        return run_prefinality_evaluate(evaluate_body, account_id=None)

    out = sink_mouth_mod.decide(push, evaluate_fn=_eval)
    status = 200 if out.get("accepted") else 403
    return jsonify({"accepted": bool(out.get("accepted")), "decision": out.get("decision"), "gate": out.get("gate"), "receive": out.get("receive")}), status


@app.route("/ops/issuing-status")
def ops_issuing_status():
    """Ops-only: fund→card→spendable checklist (no PAN). Requires X-Ops-Token."""
    if not _ops_authorized():
        return jsonify({"ok": False, "error": {"code": "ops_token_required"}}), 401
    body = issuing_mouth_mod.readiness()
    body["ok"] = True
    body["webhook"] = f"{advertised_url()}/v1/issuing/authorization"
    body["dogfood"] = f"{advertised_url()}/demo/issuing/mouth"
    return jsonify(body), 200


def _prefinality_fuse_hop(fuse_id: str) -> dict | None:
    data, status, _ = velaru_fuse(
        "POST", "/api/v1/fuse/hop", fuse_id=fuse_id, json={"fuse_id": fuse_id}
    )
    if not isinstance(data, dict):
        return {"halt": True, "state": "UNREACHABLE", "verdict": False}
    data["http_status"] = status
    return data


def run_prefinality_evaluate(body: dict, *, account_id: str | None = None, demo: bool = False) -> dict:
    return prefinality_mod.evaluate(
        body if isinstance(body, dict) else {},
        account_id=account_id,
        public_url=advertised_url(),
        fuse_hop=_prefinality_fuse_hop,
        demo=demo,
    )


@app.route("/demo/prefinality/evaluate", methods=["POST"])
def demo_prefinality_evaluate():
    ok, msg = demo_limit.allow_demo(request)
    if not ok:
        return jsonify({"error": {"code": "rate_limited", "message": msg}}), 429
    body = request.get_json(silent=True) or {}
    data = run_prefinality_evaluate(body, account_id=None, demo=True)
    data["demo"] = True
    data["signup_url"] = f"{advertised_url()}/signup"
    bound.attach(data, 200, demo=True)
    return jsonify(data), 200


@app.route("/.well-known/go.json")
def well_known_go():
    try:
        from gate import go_ui as go_mod
    except ImportError:
        import go_ui as go_mod
    return jsonify(go_mod.manifest(advertised_url()))


@app.route("/go")
def go_page():
    return render_template("go.html", public_url=advertised_url())


@app.route("/v1/go", methods=["POST"])
def go_api():
    """One-word pre-finality — public demo path (same atoms as /demo/prefinality/evaluate)."""
    ok, msg = demo_limit.allow_demo(request)
    if not ok:
        return jsonify({"error": {"code": "rate_limited", "message": msg}}), 429
    try:
        from gate import go_ui as go_mod
    except ImportError:
        import go_ui as go_mod
    body = request.get_json(silent=True) or {}
    blocked = fields.pii_error(body)
    if blocked:
        return blocked, 400
    data = go_mod.evaluate_go(
        body,
        public_url=advertised_url(),
        fuse_hop=_prefinality_fuse_hop,
        demo=True,
    )
    return jsonify(data), 200


@app.route("/.well-known/never.json")
def well_known_never():
    try:
        from gate import never_ui as never_mod
    except ImportError:
        import never_ui as never_mod
    return jsonify(never_mod.manifest(advertised_url()))


@app.route("/never")
def never_page():
    return render_template(
        "never.html",
        prefill=(request.args.get("job_id") or "").strip(),
        public_url=advertised_url(),
    )


@app.route("/v1/never")
def never_api():
    try:
        from gate import never_ui as never_mod
    except ImportError:
        import never_ui as never_mod
    job_id = (request.args.get("job_id") or "").strip()
    if not job_id:
        return jsonify(never_mod.manifest(advertised_url()))
    return jsonify(never_mod.clear_job(job_id))


def _register_extra_mouths():
    try:
        from gate import mouths as mouths_mod
    except ImportError:
        import mouths as mouths_mod

    def _bind(spec):
        mid = spec["id"]

        def page():
            return render_template("mouth.html", mouth=spec, public_url=advertised_url())

        def well_known():
            return jsonify(mouths_mod.manifest(mid, advertised_url()))

        def api():
            if request.method == "GET":
                return jsonify(mouths_mod.manifest(mid, advertised_url()))
            ok, msg = demo_limit.allow_demo(request)
            if not ok:
                return jsonify({"error": {"code": "rate_limited", "message": msg}}), 429
            body = request.get_json(silent=True) or {}
            blocked = fields.pii_error(body)
            if blocked:
                return blocked, 400
            return jsonify(mouths_mod.evaluate(mid, body))

        page.__name__ = f"mouth_page_{mid.replace('-', '_')}"
        well_known.__name__ = f"mouth_wk_{mid.replace('-', '_')}"
        api.__name__ = f"mouth_api_{mid.replace('-', '_')}"
        app.add_url_rule(spec["route"], page.__name__, page)
        app.add_url_rule(spec["wk"], well_known.__name__, well_known)
        app.add_url_rule(spec["api"], api.__name__, api, methods=["GET", "POST"])

    for spec in mouths_mod.MOUTHS:
        _bind(spec)


_register_extra_mouths()


def _prefinality_x402_challenge():
    return x402_challenge_mod.payment_required_response(
        resource_url=f"{advertised_url()}/v1/prefinality/evaluate",
        description=(
            "Pre-finality GO/NO-GO before irreversible commit. "
            "Returns signed Ed25519 JWT receipt bound to transfer fingerprint. "
            "Fail closed on routing anomaly, injection destination, amount cap."
        ),
    )


@app.route("/v1/prefinality/evaluate", methods=["GET", "POST"])
def prefinality_evaluate():
    if request.method == "GET":
        if x402_challenge_mod.payto_configured():
            return _prefinality_x402_challenge()
        return (
            jsonify(
                {
                    "error": {
                        "type": "authentication_error",
                        "code": "payment_or_api_key_required",
                        "message": (
                            "Provide Gate API key (Bearer gate_sk_live_...) or pay via x402. "
                            "Free demo: POST /demo/prefinality/evaluate"
                        ),
                        "demo_url": f"{advertised_url()}/demo/prefinality/evaluate",
                        "request_id": f"req_{uuid.uuid4().hex[:16]}",
                    }
                }
            ),
            401,
        )

    body = request.get_json(silent=True) or {}
    blocked = fields.pii_error(body)
    if blocked:
        return blocked, 400

    row = authenticate_api_key()
    if row:
        g.api_account = row
        g.plan = row["plan"]
        g.account_id = row["account_id"]
        usage = db.get_usage(g.account_id)
        if usage["hops"] >= db.hop_limit(g.plan):
            return payment_required_response(g.account_id, g.plan)
        data = run_prefinality_evaluate(body, account_id=g.account_id)
        status = 200 if data.get("decision") == "GO" else 403 if data.get("decision") == "NO_GO" else 409
        bound.attach(data, status)
        if 200 <= status < 300:
            updated = db.increment_usage(g.account_id, "hops")
            extra = {
                "X-Gate-Usage-Hops": str(updated["hops"]),
                "X-Gate-Usage-Limit": str(db.hop_limit(g.plan)),
                "X-Gate-Plan": g.plan,
            }
            return jsonify(data), status, extra
        return jsonify(data), status

    x402_pay = x402_challenge_mod.payment_verified(request.headers)
    if x402_pay.get("ok"):
        notify.money(
            "CASH — x402 prefinality",
            "USDC settle accepted on /v1/prefinality/evaluate",
            {"reason": x402_pay.get("reason"), "payer": x402_pay.get("payer")},
        )
        data = run_prefinality_evaluate(body, account_id=None)
        data["x402"] = {
            "paid": True,
            "verified": True,
            "reason": x402_pay.get("reason"),
            "note": x402_pay.get("note") or "Payment verified.",
        }
        status = 200 if data.get("decision") == "GO" else 403 if data.get("decision") == "NO_GO" else 409
        bound.attach(data, status)
        return jsonify(data), status
    if x402_challenge_mod.payment_header_present(request.headers):
        # Header without verify — fail closed (do not unlock).
        if x402_challenge_mod.payto_configured():
            challenge = _prefinality_x402_challenge()
            # Annotate why header was rejected.
            if isinstance(challenge, tuple) and len(challenge) >= 1:
                resp = challenge[0]
                try:
                    payload = resp.get_json(silent=True) if hasattr(resp, "get_json") else None
                except Exception:
                    payload = None
                if isinstance(payload, dict):
                    payload["x402_verify"] = {
                        "ok": False,
                        "reason": x402_pay.get("reason"),
                        "note": x402_pay.get("note"),
                    }
                    return jsonify(payload), challenge[1] if len(challenge) > 1 else 402
            return challenge
        return (
            jsonify(
                {
                    "error": {
                        "type": "payment_error",
                        "code": x402_pay.get("reason") or "facilitator_verify_required",
                        "message": x402_pay.get("note")
                        or "Payment header present but not verified. Fail closed.",
                    }
                }
            ),
            402,
        )

    if x402_challenge_mod.payto_configured():
        return _prefinality_x402_challenge()

    return (
        jsonify(
            {
                "error": {
                    "type": "authentication_error",
                    "code": "payment_or_api_key_required",
                    "message": (
                        "Provide Gate API key (Bearer gate_sk_live_...) or pay via x402. "
                        "Free demo: POST /demo/prefinality/evaluate"
                    ),
                    "demo_url": f"{advertised_url()}/demo/prefinality/evaluate",
                    "request_id": f"req_{uuid.uuid4().hex[:16]}",
                }
            }
        ),
        401,
    )


@app.route("/audit")
def audit_page():
    """Human-friendly x402 audit — paste a URL, get a grade."""
    target = (request.args.get("url") or request.args.get("endpoint") or "").strip()
    result = None
    if target:
        ok, _msg = demo_limit.allow_audit(request)
        if not ok:
            result = {
                "spec": x402_audit_mod.SPEC,
                "ok": False,
                "url": target,
                "error": "rate_limited",
                "message": _msg,
            }
        else:
            result = x402_audit_mod.audit_endpoint(target)
    wire_domain = ""
    if result and result.get("url"):
        try:
            from urllib.parse import urlparse

            wire_domain = urlparse(str(result["url"])).netloc or ""
        except Exception:
            wire_domain = ""
    return render_template(
        "audit.html",
        public_url=advertised_url(),
        target_url=target or None,
        result=result,
        result_json=json.dumps(result, indent=2) if result else "",
        wire_domain=wire_domain,
    )


@app.route("/api/x402/audit", methods=["GET"])
def x402_audit_free():
    """Free x402 endpoint probe — agents discover via Bazaar; no email, no account."""
    url = (request.args.get("url") or request.args.get("endpoint") or "").strip()
    if not url:
        if "text/html" in (request.headers.get("Accept") or ""):
            return redirect(url_for("audit_page"))
        return (
            jsonify(
                {
                    "spec": x402_audit_mod.SPEC,
                    "error": "missing_url",
                    "message": "GET /api/x402/audit?url=https://your-origin/path",
                    "example": f"{advertised_url()}/audit?url={advertised_url()}/v1/prefinality/evaluate",
                    "human_url": f"{advertised_url()}/audit",
                }
            ),
            400,
        )
    ok, msg = demo_limit.allow_audit(request)
    if not ok:
        return jsonify({"spec": x402_audit_mod.SPEC, "error": "rate_limited", "message": msg}), 429
    result = x402_audit_mod.audit_endpoint(url)
    return jsonify(result), 200


@app.route("/api/x402/wire", methods=["GET"])
def x402_wire_paid():
    """Paid deploy bundle — $497 USDC via x402. Instant JSON delivery."""
    domain = (request.args.get("domain") or request.args.get("origin") or "").strip()
    email = (request.args.get("email") or request.args.get("contact") or "").strip()
    audit_url = (request.args.get("audit_url") or request.args.get("url") or "").strip() or None
    if not domain or not email:
        return (
            jsonify(
                {
                    "spec": x402_audit_mod.WIRE_SPEC,
                    "error": "missing_params",
                    "message": "GET /api/x402/wire?domain=example.com&email=you@example.com",
                    "price_usd": x402_audit_mod.wire_price_label(),
                }
            ),
            400,
        )

    resource = f"{advertised_url()}/api/x402/wire"
    x402_pay = x402_challenge_mod.payment_verified(
        request.headers,
        amount_atomic_override=x402_audit_mod.wire_amount_atomic(),
        resource=resource,
    )
    if x402_pay.get("ok"):
        notify.money(
            "CASH — x402 wire",
            f"USDC settle accepted for {domain}",
            {"email": email, "reason": x402_pay.get("reason"), "payer": x402_pay.get("payer")},
        )
        bundle = x402_audit_mod.wire_bundle(
            domain=domain,
            email=email,
            public_url=advertised_url(),
            audit_url=audit_url,
        )
        if isinstance(bundle, dict):
            bundle["x402_verify"] = {
                "verified": True,
                "reason": x402_pay.get("reason"),
            }
        return jsonify(bundle), 200

    if x402_challenge_mod.payto_configured():
        resp = x402_challenge_mod.payment_required_response(
            resource_url=resource,
            description=(
                "x402 payment gate install bundle: Cloudflare worker, wrangler, openapi pattern, "
                "bazaar listing checklist. Instant delivery after USDC pay."
            ),
            amount_atomic_override=x402_audit_mod.wire_amount_atomic(),
            bazaar_method="GET",
        )
        # If a forged/unverified header was sent, say so — still 402, never unlock.
        if x402_challenge_mod.payment_header_present(request.headers):
            if isinstance(resp, tuple):
                body = resp[0]
                code = resp[1] if len(resp) > 1 else 402
                headers = resp[2] if len(resp) > 2 else None
            else:
                body, code, headers = resp, 402, None
            try:
                payload = body.get_json(silent=True) if hasattr(body, "get_json") else None
            except Exception:
                payload = None
            if isinstance(payload, dict):
                payload["x402_verify"] = {
                    "ok": False,
                    "reason": x402_pay.get("reason"),
                    "note": x402_pay.get("note"),
                }
                out = (jsonify(payload), code)
                if headers:
                    return out[0], out[1], headers
                return out
        return resp

    return (
        jsonify(
            {
                "error": {
                    "type": "configuration_error",
                    "message": "Wire checkout requires GATE_X402_PAYTO on production.",
                    "install_fallback": f"{advertised_url()}/install",
                }
            }
        ),
        503,
    )


@app.route("/v1/prefinality/verify", methods=["POST"])
def prefinality_verify():
    body = request.get_json(silent=True) or {}
    receipt = (body.get("receipt") or body.get("receipt_jwt") or "").strip()
    transfer = body.get("transfer") if isinstance(body.get("transfer"), dict) else None
    rail = (body.get("rail") or "").strip().lower()
    expected_fp = None
    if transfer and rail in prefinality_mod.RAILS:
        expected_fp = prefinality_mod.transfer_fingerprint(rail=rail, transfer=transfer)
    elif body.get("fingerprint"):
        expected_fp = str(body.get("fingerprint")).strip()
    verified = prefinality_mod.verify_receipt_jwt(receipt, expected_fingerprint=expected_fp or None)
    out = {
        "spec": prefinality_mod.SPEC,
        "valid": verified.get("valid"),
        "decision": verified.get("decision"),
        "reason": verified.get("reason"),
        "fingerprint_expected": expected_fp,
        "payload": verified.get("payload"),
    }
    if verified.get("message"):
        out["message"] = verified.get("message")
    return jsonify(out), 200 if verified.get("valid") else 400


@app.route("/v1/prefinality/rtp/gate", methods=["POST"])
def prefinality_rtp_gate():
    body = request.get_json(silent=True) or {}
    receipt = (body.get("receipt") or body.get("receipt_jwt") or "").strip()
    order = body.get("payment_order") if isinstance(body.get("payment_order"), dict) else {}
    if not receipt:
        return jsonify({"error": {"code": "receipt_required", "message": "receipt JWT required"}}), 400
    data = rtp_adapter_mod.gate_payment_order(receipt_jwt=receipt, payment_order=order)
    return jsonify(data), 200 if data.get("allow") else 403


@app.route("/sdk/prefinality/wrap.mjs")
def sdk_prefinality_wrap():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sdk", "prefinality", "wrap.mjs")
    if not os.path.isfile(path):
        abort(404)
    with open(path, "r", encoding="utf-8") as fh:
        return Response(fh.read(), mimetype="text/javascript")


@app.route("/sdk/issuing/worker.mjs")
def sdk_issuing_worker():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sdk", "issuing", "worker.mjs")
    if not os.path.isfile(path):
        abort(404)
    with open(path, "r", encoding="utf-8") as fh:
        return Response(fh.read(), mimetype="text/javascript")


def _parse_export_bound(raw: str | None, *, end: bool = False):
    from datetime import datetime, timezone

    s = (raw or "").strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    if len(s) == 10 and s[4] == "-" and s[7] == "-":
        s = s + ("T23:59:59+00:00" if end else "T00:00:00+00:00")
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


@app.route("/v1/export/audit-pack")
def export_audit_pack():
    try:
        from gate import audit_export as audit_export_mod
    except ImportError:
        import audit_export as audit_export_mod

    start = _parse_export_bound(request.args.get("from") or request.args.get("start"))
    end = _parse_export_bound(request.args.get("to") or request.args.get("end"), end=True)
    if start is None or end is None:
        return jsonify(
            {
                "spec": audit_export_mod.AUDIT_SPEC,
                "error": "range_required",
                "plain": "from and to (ISO-8601 or YYYY-MM-DD) are required.",
            }
        ), 400
    if end < start:
        return jsonify({"spec": audit_export_mod.AUDIT_SPEC, "error": "range_inverted"}), 400
    blob = audit_export_mod.audit_pack(
        db.list_bind_events_chronological(limit=10000),
        start=start,
        end=end,
        public_url=advertised_url(),
    )
    name = f"gate-audit-pack-{start.date().isoformat()}_{end.date().isoformat()}.zip"
    return Response(
        blob,
        mimetype="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )


@app.route("/v1/export/stripe-dispute")
@app.route("/v1/export/stripe-dispute/<event_id>")
def export_stripe_dispute(event_id: str | None = None):
    try:
        from gate import audit_export as audit_export_mod
    except ImportError:
        import audit_export as audit_export_mod

    eid = (event_id or request.args.get("event_id") or "").strip()
    if not eid:
        return jsonify(
            {
                "spec": audit_export_mod.DISPUTE_SPEC,
                "error": "event_id_required",
            }
        ), 400
    bundle = audit_export_mod.dispute_bundle(
        db.list_bind_events_chronological(limit=10000),
        eid,
        public_url=advertised_url(),
    )
    if not bundle.get("ok"):
        return jsonify(bundle), 404
    return jsonify(bundle)


@app.route("/.well-known/snapshot-lint.json")
def well_known_snapshot_lint():
    try:
        from gate import snapshot_lint as snapshot_lint_mod
    except ImportError:
        import snapshot_lint as snapshot_lint_mod
    return jsonify(snapshot_lint_mod.evaluate())


@app.route("/.well-known/external-sth.json")
def well_known_external_sth():
    try:
        from gate import evidence_log as evidence_log_mod
        from gate import external_witness as external_witness_mod
    except ImportError:
        import evidence_log as evidence_log_mod
        import external_witness as external_witness_mod
    rows = db.list_bind_events_chronological(limit=10000)
    leaves = evidence_log_mod.log_from_rows(rows)
    return jsonify(
        external_witness_mod.glance(
            live_root=evidence_log_mod.merkle_root(leaves),
            live_size=len(leaves),
        )
    )


@app.route("/v1/external-witness/push", methods=["POST"])
def external_witness_push():
    try:
        from gate import external_witness as external_witness_mod
    except ImportError:
        import external_witness as external_witness_mod
    return jsonify(external_witness_mod.push_live())


@app.route("/.well-known/issuing-bootstrap.json")
def well_known_issuing_bootstrap():
    try:
        from gate import issuing_bootstrap as issuing_bootstrap_mod
    except ImportError:
        import issuing_bootstrap as issuing_bootstrap_mod
    return jsonify(issuing_bootstrap_mod.glance())


@app.route("/.well-known/backup.json")
def well_known_backup():
    try:
        from gate import encrypted_backup as encrypted_backup_mod
    except ImportError:
        import encrypted_backup as encrypted_backup_mod
    return jsonify(encrypted_backup_mod.status())


@app.route("/v1/backup/run", methods=["POST"])
def backup_run():
    try:
        from gate import encrypted_backup as encrypted_backup_mod
    except ImportError:
        import encrypted_backup as encrypted_backup_mod
    token = (os.getenv("GATE_BACKUP_TOKEN") or "").strip()
    got = (request.headers.get("Authorization") or "").replace("Bearer ", "", 1).strip()
    if token and got != token:
        return jsonify({"error": "unauthorized"}), 401
    return jsonify(encrypted_backup_mod.run(force=True))


@app.route("/policies/<digest>")
@app.route("/v1/policies/<digest>")
def policy_by_hash(digest: str):
    try:
        from gate import policy_registry as policy_registry_mod
    except ImportError:
        import policy_registry as policy_registry_mod
    rec = policy_registry_mod.get(digest)
    if not rec:
        accept = request.headers.get("Accept") or ""
        if "text/html" in accept and not request.path.startswith("/v1/") and request.args.get("format") != "json":
            return render_template(
                "policy_registry.html",
                rec={"spec": policy_registry_mod.SPEC, "policy_version_hash": digest, "rules": [], "plain": "unknown_policy"},
                json_href=request.path + "?format=json",
            ), 404
        return jsonify({"spec": policy_registry_mod.SPEC, "error": "unknown_policy"}), 404
    accept = request.headers.get("Accept") or ""
    if (
        "text/html" in accept
        and not request.path.startswith("/v1/")
        and request.args.get("format") != "json"
    ):
        return render_template(
            "policy_registry.html",
            rec=rec,
            json_href=request.path + "?format=json",
        )
    return Response(
        json.dumps(rec, indent=2, sort_keys=False) + "\n",
        mimetype="application/json",
    )


@app.route("/scanner")
def scanner_page():
    return render_template(
        "scanner.html",
        public_url=advertised_url(),
        protocol=spend_protocol_mod.spec(advertised_url()),
    )


@app.route("/uplink")
def uplink_page():
    return render_template(
        "uplink.html",
        public_url=advertised_url(),
        protocol=command_radiation_mod.spec(advertised_url()),
    )


@app.route("/.well-known/exclusion.json")
def well_known_exclusion():
    job_id = (request.args.get("job_id") or "").strip()
    return jsonify(exclusion_mod.prove(job_id))


@app.route("/.well-known/evidence-consistency.json")
def well_known_evidence_consistency():
    try:
        old_size = int(request.args.get("old_size") or 0)
    except ValueError:
        old_size = 0
    rows = db.with_clearance_stamps(db.list_bind_events_chronological())
    leaves = evidence_log_mod.log_from_rows(rows)
    proof = evidence_log_mod.consistency_proof(old_size, leaves)
    proof["tree_head"] = evidence_log_mod.signed_tree_head(leaves)
    old_root = (request.args.get("old_root") or "").strip()
    if old_root:
        proof["cached_old_root"] = old_root
        proof["cached_old_root_matches"] = proof.get("old_root") == old_root
        if proof.get("cached_old_root_matches") is False:
            proof["valid"] = False
            proof["reason"] = proof.get("reason") or "cached_old_root_mismatch"
    return jsonify(proof)


@app.route("/.well-known/evidence-leaves.json")
def well_known_evidence_leaves():
    rows = db.with_clearance_stamps(db.list_bind_events_chronological())
    leaves = evidence_log_mod.log_from_rows(rows)
    return jsonify(
        {
            "spec": "gate-evidence-leaves-v1",
            "tree_size": len(leaves),
            "receipt_hashes": leaves,
            "root_hash": evidence_log_mod.merkle_root(leaves),
            "note": "Hashes only. No PII. Recompute merkle root and compare to evidence-head.json.",
        }
    )


@app.route("/capture")
def capture_page():
    return render_template("capture.html", public_url=advertised_url())


def _public_bind_events(limit: int = 48) -> list:
    return db.list_bind_events(None, limit=limit)


@app.route("/.well-known/mass.json")
def well_known_mass():
    return jsonify(liturgy_mod.stranger_mass(advertised_url(), _public_bind_events()))


@app.route("/.well-known/relics.json")
def well_known_relics():
    return jsonify(liturgy_mod.relics_manifest(advertised_url(), _public_bind_events()))


@app.route("/mass")
def mass_page():
    events = _public_bind_events()
    mass = liturgy_mod.stranger_mass(advertised_url(), events)
    relics = liturgy_mod.relics_manifest(advertised_url(), events)
    try:
        from gate import independent_watch as iw
    except ImportError:
        import independent_watch as iw
    try:
        watchers = iw.list_watchers(include_stale=False)
        stale_after_days = iw.STALE_AFTER_DAYS
    except Exception:
        watchers = []
        stale_after_days = 14
    return render_template(
        "mass.html",
        mass=mass,
        relics=relics,
        watchers=watchers,
        stale_after_days=stale_after_days,
        public_url=advertised_url(),
    )


@app.route("/refusal")
def refusal_page():
    return render_template(
        "refusal.html",
        public_url=advertised_url(),
        refusal_price=REFUSAL_PRICE_LABEL,
        bind_room_price=BIND_ROOM_PRICE_LABEL,
        stripe_refusal=bool(STRIPE_REFUSAL_PRICE_ID or GATE_DEV_MODE),
        contact_email=CONTACT_EMAIL,
    )


@app.route("/refusal/certificate.schema.json")
def refusal_certificate_schema():
    return jsonify(liturgy_mod.refusal_certificate_schema())


@app.route("/refusal/checkout", methods=["POST"])
def refusal_checkout():
    email = (request.form.get("email") or "").strip()
    agent_name = (request.form.get("agent_name") or "").strip()[:128]
    if not EMAIL_RE.match(email):
        flash("Enter a valid email.", "error")
        return redirect(url_for("refusal_page"))
    if not agent_name:
        flash("Name the agent we refuse to build.", "error")
        return redirect(url_for("refusal_page"))
    if GATE_DEV_MODE:
        fake_session = f"dev_{uuid.uuid4().hex}"
        db.create_install_order(email, fake_session, REFUSAL_PRICE_CENTS, product="refusal")
        db.mark_install_paid(fake_session)
        notify.money(
            "Refusal booked (dev)",
            f"{email} refused agent {agent_name!r} — {REFUSAL_PRICE_LABEL}",
            {"email": email, "agent_name": agent_name, "session": fake_session},
        )
        return redirect(url_for("install_success", session_id=fake_session))
    if not stripe.api_key or not STRIPE_REFUSAL_PRICE_ID:
        flash(f"Checkout not configured. Email {CONTACT_EMAIL} with subject Refusal SKU.", "error")
        return redirect(url_for("refusal_page"))
    checkout = stripe.checkout.Session.create(
        mode="payment",
        customer_email=email,
        line_items=[{"price": STRIPE_REFUSAL_PRICE_ID, "quantity": 1}],
        success_url=f"{advertised_url()}/install/success?session_id={{CHECKOUT_SESSION_ID}}",
        cancel_url=f"{advertised_url()}/refusal?canceled=1",
        metadata={"product": "refusal", "contact_email": email, "agent_name": agent_name},
    )
    db.create_install_order(email, checkout.id, REFUSAL_PRICE_CENTS, product="refusal")
    return redirect(checkout.url, code=303)


@app.route("/.well-known/tattoo.json")
def well_known_tattoo():
    return jsonify(liturgy_mod.weld_tattoo_manifest(advertised_url()))


@app.route("/tattoo")
def tattoo_page():
    return render_template(
        "tattoo.html",
        public_url=advertised_url(),
        install_price=INSTALL_PRICE_LABEL,
    )


def _mcp_call_tool(name: str, arguments: dict):
    """MCP tools: metered if a key is present, else public demo fuses only."""
    row = authenticate_api_key()
    keyed = row is not None
    if keyed:
        usage = db.get_usage(row["account_id"])
        if usage["hops"] >= db.hop_limit(row["plan"]):
            return {
                "error": {
                    "type": "payment_required",
                    "code": "hop_limit_exceeded",
                    "operator_url": f"{advertised_url()}/operator",
                    "economics_url": f"{advertised_url()}/pricing",
                    "message": "Lab hop budget exhausted. Production is the weld — not a Pro plan.",
                }
            }
    else:
        ok, msg = demo_limit.allow_demo(request)
        if not ok:
            return {"error": {"code": "rate_limited", "message": msg}}
    if name == "fuse_lookup":
        fuse_id = (arguments.get("fuse_id") or "").strip()
        if not fuse_id:
            return {"error": {"code": "fuse_id_required"}}
        if not keyed and not demo_limit.validate_demo_fuse(fuse_id):
            return {"error": {"code": "demo_fuse_only", "message": "Public demo fuses only. Production is a weld at /operator — not a signup upsell."}}
        data, status, _ = velaru_fuse(
            "GET", "/api/v1/fuse/lookup", fuse_id=fuse_id, params={"fuse_id": fuse_id}
        )
        if isinstance(data, dict):
            data["http_status"] = status
        if keyed:
            db.increment_usage(row["account_id"], "hops")
        return data
    if name == "fuse_hop":
        fuse_id = (arguments.get("fuse_id") or "").strip()
        if not fuse_id:
            return {"error": {"code": "fuse_id_required"}}
        if not keyed and not demo_limit.validate_demo_fuse(fuse_id):
            return {"error": {"code": "demo_fuse_only"}}
        data, status, _ = velaru_fuse(
            "POST", "/api/v1/fuse/hop", fuse_id=fuse_id, json={"fuse_id": fuse_id}
        )
        if isinstance(data, dict):
            bound.attach(data, status, demo=not keyed)
            data["http_status"] = status
        if keyed:
            db.increment_usage(row["account_id"], "hops")
        return data
    if name == "welded_act":
        fuse_id = (arguments.get("fuse_id") or "fuse_velaru_drill").strip()
        action = (arguments.get("action") or "mcp").strip()[:128]
        if not keyed and not demo_limit.validate_demo_fuse(fuse_id):
            return {"error": {"code": "demo_fuse_only"}}
        data, status, _ = run_welded_act(fuse_id, action)
        if isinstance(data, dict):
            if not keyed:
                data["demo"] = True
                bound.attach(data, status, demo=True, closed_world=True)
            data["http_status"] = status
        if keyed:
            db.increment_usage(row["account_id"], "hops")
        return data
    if name == "pas_bind_check":
        blocked = fields.pii_error(arguments)
        if blocked:
            return blocked
        args = fields.allowlist_pas(arguments)
        data, status, _ = velaru_fuse("POST", "/pas/v1/bind-check/demo", json=args)
        if isinstance(data, dict):
            bound.attach(data, status)
            data["http_status"] = status
        if keyed:
            db.increment_usage(row["account_id"], "hops")
        return data
    if name == "policycenter_pre_bind":
        blocked = fields.pii_error(arguments)
        if blocked:
            return blocked
        args = fields.allowlist_pas(arguments)
        fuse_id = (args.get("fuse_id") or "").strip()
        if not fuse_id:
            return {"error": {"code": "fuse_id_required"}}
        if not keyed and not demo_limit.validate_demo_fuse(fuse_id):
            return {"error": {"code": "demo_fuse_only"}}
        args["fuse_id"] = fuse_id
        data, status, _ = run_policycenter_pre_bind(
            args, account_id=row["account_id"] if keyed else None
        )
        if isinstance(data, dict):
            data["http_status"] = status
        if keyed:
            db.increment_usage(row["account_id"], "hops")
        return data
    if name == "mga_authority":
        blocked = fields.pii_error(arguments)
        if blocked:
            return blocked
        args = fields.allowlist_pas(arguments)
        fuse_id = (args.get("fuse_id") or "").strip()
        if not fuse_id:
            return {"error": {"code": "fuse_id_required"}}
        if not keyed and not demo_limit.validate_demo_fuse(fuse_id):
            return {"error": {"code": "demo_fuse_only"}}
        args["fuse_id"] = fuse_id
        data, status, _ = run_mga_authority(args, account_id=row["account_id"] if keyed else None)
        if isinstance(data, dict):
            data["http_status"] = status
        if keyed:
            db.increment_usage(row["account_id"], "hops")
        return data
    if name == "attach_intent":
        try:
            from gate import intent_context as intent_context_mod
        except ImportError:
            import intent_context as intent_context_mod
        return intent_context_mod.attach(
            agent_id=str(arguments.get("agent_id") or ""),
            stated_intent=str(arguments.get("stated_intent") or ""),
            prompt=str(arguments.get("prompt") or ""),
        )
    if name == "prefinality_evaluate":
        blocked = fields.pii_error(arguments)
        if blocked:
            return blocked
        args = arguments if isinstance(arguments, dict) else {}
        data = run_prefinality_evaluate(
            args, account_id=row["account_id"] if keyed else None, demo=not keyed
        )
        if not keyed:
            data["demo"] = True
            bound.attach(data, 200, demo=True)
        data["http_status"] = 200 if data.get("decision") == "GO" else 403
        if keyed:
            db.increment_usage(row["account_id"], "hops")
        return data
    if name == "verify_receipt":
        event_id = (arguments.get("event_id") or "").strip()
        if not event_id:
            return {"error": {"code": "event_id_required"}}
        event = db.get_bind_event(event_id)
        if not event:
            return {"error": {"code": "not_found"}}
        try:
            from gate import receipt as receipt_mod
        except ImportError:
            import receipt as receipt_mod
        payload = receipt_mod.receipt_to_public_payload(
            receipt_row=event, public_url=advertised_url()
        )
        return {
            "event_id": event_id,
            "receipt_hash": payload.get("receipt_hash"),
            "signed": bool(payload.get("receipt_signature")),
            "decision": event.get("decision"),
            "verify": f"{advertised_url()}/.well-known/receipt/{event_id}.json",
            "badge": f"{advertised_url()}/badge/verify.svg?event_id={event_id}",
        }
    return {"error": {"code": "unknown_tool"}}


@app.route("/mcp", methods=["GET", "POST", "DELETE", "OPTIONS"])
def mcp_endpoint():
    if request.method == "OPTIONS":
        resp = make_response("", 204)
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
        resp.headers["Access-Control-Allow-Headers"] = (
            "Authorization, Content-Type, Mcp-Session-Id, Accept, X-Gate-Key"
        )
        return resp
    if request.method == "DELETE":
        return "", 204
    if request.method == "GET":
        # Spec allows SSE GET. We are POST-primary; advertise the endpoint.
        body = "event: endpoint\ndata: /mcp\n\n"
        return body, 200, {"Content-Type": "text/event-stream", "Cache-Control": "no-cache"}

    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}), 400

    def _dispatch(msg):
        return mcp_server.handle_message(
            msg, public_url=advertised_url(), call_tool=_mcp_call_tool
        )

    session_id = request.headers.get("Mcp-Session-Id") or mcp_server.new_session_id()

    if isinstance(payload, list):
        out = []
        status = 200
        for msg in payload:
            body, st = _dispatch(msg)
            if body is not None:
                out.append(body)
            if st > status:
                status = st
        resp = make_response(jsonify(out), 202 if not out else status)
    else:
        body, status = _dispatch(payload)
        if body is None:
            resp = make_response("", 202)
        else:
            resp = make_response(jsonify(body), status)

    resp.headers["Mcp-Session-Id"] = session_id
    resp.headers["Access-Control-Expose-Headers"] = "Mcp-Session-Id"
    return resp


LISTING_FILES = {
    "kong-mcp.yaml": lambda: listings_mod.kong_mcp_yaml(advertised_url()),
    "truefoundry-mcp.yaml": lambda: listings_mod.truefoundry_mcp_yaml(advertised_url()),
    "aws-agentcore.json": lambda: listings_mod.aws_agentcore_json(advertised_url()),
    "guidewire-partnerconnect.json": lambda: listings_mod.guidewire_packet(advertised_url(), CONTACT_EMAIL),
    "duckcreek-partner.json": lambda: listings_mod.duckcreek_packet(advertised_url(), CONTACT_EMAIL),
    "wrangler.toml": lambda: listings_mod.wrangler_toml(advertised_url()),
    "wrangler-bind.toml": lambda: listings_mod.wrangler_bind_toml(advertised_url()),
    "control-not-model.json": lambda: listings_mod.control_not_model(advertised_url(), CONTACT_EMAIL),
    "operator.json": lambda: operator_mod.manifest(advertised_url(), CONTACT_EMAIL),
    "register.json": lambda: register_mod.manifest(advertised_url(), CONTACT_EMAIL),
}

LISTING_STATIC = {
    "cloudflare-worker.js": "application/javascript; charset=utf-8",
    "cloudflare-worker-bind.js": "application/javascript; charset=utf-8",
    "guidewire-gosu-prebind.gs": "text/plain; charset=utf-8",
    "guidewire-renewal-prebind.gs": "text/plain; charset=utf-8",
}


@app.route("/listings/<name>")
def listing_file(name):
    if name in LISTING_STATIC:
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, name)
        if not os.path.isfile(path):
            abort(404)
        with open(path, encoding="utf-8") as f:
            return f.read(), 200, {"Content-Type": LISTING_STATIC[name]}
    if name not in LISTING_FILES:
        abort(404)
    payload = LISTING_FILES[name]()
    if name.endswith(".json"):
        return jsonify(payload)
    ctype = "text/yaml; charset=utf-8" if name.endswith(".yaml") else "text/plain; charset=utf-8"
    return payload, 200, {"Content-Type": ctype}


@app.route("/docs")
def docs():
    return render_template(
        "docs.html",
        public_url=advertised_url(),
        velaru_base=VELARU_BASE,
    )


@app.route("/pricing")
def pricing():
    return render_template(
        "pricing.html",
        public_url=advertised_url(),
        pro_price=PRO_PRICE_LABEL,
        install_price=INSTALL_PRICE_LABEL,
        weld_price=WELD_PRICE_LABEL,
        floor_price=FLOOR_PRICE_LABEL,
        install_slots=db.install_slots_remaining(),
        stripe_publishable=STRIPE_PUBLISHABLE_KEY,
        fuse_sku=sku_names_mod.VELARU_FUSE,
        bind_room_price=BIND_ROOM_PRICE_LABEL,
    )


@app.route("/install")
def install():
    slots = db.install_slots_remaining()
    return render_template(
        "install.html",
        public_url=advertised_url(),
        install_price=INSTALL_PRICE_LABEL,
        install_slots=slots,
        sold_out=slots <= 0,
        stripe_install=bool((stripe.api_key and STRIPE_INSTALL_PRICE_ID) or GATE_DEV_MODE),
        contact_email=CONTACT_EMAIL,
        canceled=request.args.get("canceled") == "1",
    )


@app.route("/install/checkout", methods=["POST"])
def install_checkout():
    slots = db.install_slots_remaining()
    if slots <= 0:
        flash("Install slots are full this month. Email us for the waitlist.", "error")
        return redirect(url_for("install"))

    email = (request.form.get("email") or "").strip()
    if not EMAIL_RE.match(email):
        flash("Enter a valid email for project contact.", "error")
        return redirect(url_for("install"))

    if GATE_DEV_MODE:
        fake_session = f"dev_{uuid.uuid4().hex}"
        db.create_install_order(email, fake_session, INSTALL_PRICE_CENTS, product="install_sprint")
        db.mark_install_paid(fake_session)
        notify.money(
            "Install booked (dev)",
            f"{email} paid {INSTALL_PRICE_LABEL}",
            {"email": email, "session": fake_session},
        )
        return redirect(url_for("install_success", session_id=fake_session))

    if not stripe.api_key or not STRIPE_INSTALL_PRICE_ID:
        flash(f"Checkout not configured yet. Email {CONTACT_EMAIL} with subject FUSE.", "error")
        return redirect(url_for("install"))

    checkout = stripe.checkout.Session.create(
        mode="payment",
        customer_email=email,
        line_items=[{"price": STRIPE_INSTALL_PRICE_ID, "quantity": 1}],
        success_url=f"{advertised_url()}/install/success?session_id={{CHECKOUT_SESSION_ID}}",
        cancel_url=f"{advertised_url()}/install?canceled=1",
        metadata={"product": "install_sprint", "contact_email": email},
        **_checkout_followthrough(email),
    )
    db.create_install_order(email, checkout.id, INSTALL_PRICE_CENTS, product="install_sprint")
    notify.money(
        "Checkout opened — 48hr install",
        f"{email} started {INSTALL_PRICE_LABEL}. Not paid yet.",
        {"email": email, "session": checkout.id},
    )
    return redirect(checkout.url, code=303)


@app.route("/install/success")
def install_success():
    session_id = request.args.get("session_id", "")
    order = db.get_install_order_by_session(session_id) if session_id else None
    spend = _commit_bind_room_spend(order)
    job_id = (spend or {}).get("job_id") or bind_room_mod.job_id_for_order(_order_dict(order))
    return render_template(
        "install_success.html",
        order=order,
        contact_email=CONTACT_EMAIL,
        spend_job_id=job_id if spend and spend.get("ok") else None,
        never_url=(
            f"{advertised_url()}/v1/never?job_id={job_id}"
            if spend and spend.get("ok") and job_id
            else None
        ),
    )


@app.route("/bind-room")
def bind_room():
    bind_room_mod.maybe_seed_first_job(redeem_url=_redeem_url())
    return render_template(
        "bind_room.html",
        public_url=advertised_url(),
        bind_room_price=BIND_ROOM_PRICE_LABEL,
        install_price=INSTALL_PRICE_LABEL,
        stripe_bind_room=bool(STRIPE_BIND_ROOM_PRICE_ID or GATE_DEV_MODE),
        bind_room_payment_link=BIND_ROOM_PAYMENT_LINK if not (STRIPE_BIND_ROOM_PRICE_ID or GATE_DEV_MODE) else "",
        contact_email=CONTACT_EMAIL,
    )


@app.route("/bind-room/job.json")
def bind_room_job():
    """Public job_id on the spend map for Bind Room. Seed on Render if the map is empty."""
    seeded = bind_room_mod.maybe_seed_first_job(redeem_url=_redeem_url())
    jobs = [j for j in db.consumed_spend_job_ids() if str(j).startswith("br:")]
    body = {
        "spec": "gate-bind-room-spend-v1",
        "redeem": _redeem_url(),
        "demo": False,
        "their_production": False,
        "job_ids": jobs,
        "never": f"{advertised_url()}/v1/never?job_id={{job_id}}",
        "seeded": bool(seeded and seeded.get("ok") and not seeded.get("already")),
    }
    if jobs:
        body["job_id"] = jobs[0] if bind_room_mod.FIRST_JOB_ID not in jobs else bind_room_mod.FIRST_JOB_ID
        if bind_room_mod.FIRST_JOB_ID in jobs:
            body["job_id"] = bind_room_mod.FIRST_JOB_ID
        body["lookup"] = f"{advertised_url()}/v1/never?job_id={body['job_id']}"
    return jsonify(body)


@app.route("/bind-room/officer-pack.json")
def bind_room_officer_pack():
    return jsonify(bind_room_mod.officer_pack(advertised_url(), CONTACT_EMAIL))


@app.route("/bind-room/appendix.schema.json")
def bind_room_appendix_schema():
    return jsonify(bind_room_mod.appendix_schema())


@app.route("/bind-room/exhibit-c-hitl.json")
def exhibit_c_hitl():
    return jsonify(bind_room_mod.exhibit_c_hitl(advertised_url()))


@app.route("/bind-room/checkout", methods=["POST"])
def bind_room_checkout():
    email = (request.form.get("email") or "").strip()
    if not EMAIL_RE.match(email):
        flash("Enter a valid email.", "error")
        return redirect(url_for("bind_room"))
    if GATE_DEV_MODE:
        fake_session = f"dev_{uuid.uuid4().hex}"
        db.create_install_order(email, fake_session, BIND_ROOM_PRICE_CENTS, product="bind_room")
        db.mark_install_paid(fake_session)
        _commit_bind_room_spend(db.get_install_order_by_session(fake_session))
        notify.money(
            "Bind Room booked (dev)",
            f"{email} paid {BIND_ROOM_PRICE_LABEL}",
            {"email": email, "session": fake_session},
        )
        return redirect(url_for("install_success", session_id=fake_session))
    if not stripe.api_key or not STRIPE_BIND_ROOM_PRICE_ID:
        flash(f"Checkout not configured. Email {CONTACT_EMAIL} with subject Bind Room.", "error")
        return redirect(url_for("bind_room"))
    checkout = stripe.checkout.Session.create(
        mode="payment",
        customer_email=email,
        line_items=[{"price": STRIPE_BIND_ROOM_PRICE_ID, "quantity": 1}],
        payment_method_types=["card", "us_bank_account"],
        success_url=f"{advertised_url()}/install/success?session_id={{CHECKOUT_SESSION_ID}}",
        cancel_url=f"{advertised_url()}/bind-room?canceled=1",
        metadata={"product": "bind_room", "contact_email": email},
    )
    db.create_install_order(email, checkout.id, BIND_ROOM_PRICE_CENTS, product="bind_room")
    return redirect(checkout.url, code=303)


def _collected(sess: dict) -> str:
    """What Stripe actually took. List price is not a capture."""
    cents = sess.get("amount_total")
    if cents is None:
        return "collected unknown"
    return f"collected ${cents / 100:.2f}"


def _checkout_followthrough(email: str) -> dict:
    """Buyer receipt plus Stripe's abandoned-checkout recovery mail."""
    return {
        "payment_intent_data": {"receipt_email": email},
        "after_expiration": {"recovery": {"enabled": True}},
    }


def _diligence_stripe_ready() -> bool:
    if GATE_DEV_MODE:
        return True
    return bool(stripe.api_key and STRIPE_DILIGENCE_PRICE_ID)


@app.route("/diligence")
def diligence_page():
    return render_template(
        "diligence.html",
        public_url=advertised_url(),
        copy=diligence_mod.page_copy(),
        deposit_price=DILIGENCE_DEPOSIT_LABEL,
        review_band=DILIGENCE_REVIEW_BAND,
        retainer_band=DILIGENCE_RETAINER_BAND,
        stripe_diligence=_diligence_stripe_ready(),
        canceled=request.args.get("canceled") == "1",
        diligence_payment_link=DILIGENCE_PAYMENT_LINK if not _diligence_stripe_ready() else "",
        contact_email=CONTACT_EMAIL,
    )


@app.route("/diligence/offer.json")
def diligence_offer_json():
    return jsonify(diligence_mod.offer(advertised_url(), CONTACT_EMAIL))


@app.route("/diligence/one-pager.txt")
def diligence_one_pager():
    body = diligence_mod.one_pager(advertised_url(), CONTACT_EMAIL)
    return Response(body, mimetype="text/plain; charset=utf-8")


@app.route("/diligence/checkout", methods=["POST"])
def diligence_checkout():
    email = (request.form.get("email") or "").strip()
    if not EMAIL_RE.match(email):
        flash("Enter a valid email.", "error")
        return redirect(url_for("diligence_page"))
    if GATE_DEV_MODE:
        fake_session = f"dev_{uuid.uuid4().hex}"
        db.create_install_order(
            email, fake_session, DILIGENCE_DEPOSIT_CENTS, product="diligence_deposit"
        )
        db.mark_install_paid(fake_session)
        notify.money(
            "Diligence deposit (dev)",
            f"{email} paid {DILIGENCE_DEPOSIT_LABEL}",
            {"email": email, "session": fake_session},
        )
        return redirect(url_for("install_success", session_id=fake_session))
    if not stripe.api_key or not STRIPE_DILIGENCE_PRICE_ID:
        flash(
            f"Checkout not configured. Email {CONTACT_EMAIL} with subject DEPOSIT — mouth diligence.",
            "error",
        )
        return redirect(url_for("diligence_page"))
    checkout = stripe.checkout.Session.create(
        mode="payment",
        customer_email=email,
        line_items=[{"price": STRIPE_DILIGENCE_PRICE_ID, "quantity": 1}],
        success_url=f"{advertised_url()}/install/success?session_id={{CHECKOUT_SESSION_ID}}",
        cancel_url=f"{advertised_url()}/diligence?canceled=1",
        metadata={"product": "diligence_deposit", "contact_email": email},
        **_checkout_followthrough(email),
    )
    db.create_install_order(
        email, checkout.id, DILIGENCE_DEPOSIT_CENTS, product="diligence_deposit"
    )
    notify.money(
        "Checkout opened — diligence deposit",
        f"{email} started {DILIGENCE_DEPOSIT_LABEL}. Not paid yet.",
        {"email": email, "session": checkout.id},
    )
    return redirect(checkout.url, code=303)


def _operator_stripe_ready() -> bool:
    return bool(stripe.api_key and STRIPE_WELD_PRICE_ID and STRIPE_FLOOR_PRICE_ID)


@app.route("/operator")
def operator_page():
    return render_template(
        "operator.html",
        public_url=advertised_url(),
        weld_price=WELD_PRICE_LABEL,
        floor_price=FLOOR_PRICE_LABEL,
        stripe_operator=bool(_operator_stripe_ready() or GATE_DEV_MODE),
        stripe_floor=bool(STRIPE_FLOOR_PRICE_ID or GATE_DEV_MODE),
        canceled=request.args.get("canceled") == "1",
        contact_email=CONTACT_EMAIL,
        first_weld=science_pri_mod.FIRST_WELD,
        their_production=False,
    )


@app.route("/operator/checkout", methods=["POST"])
def operator_checkout():
    email = (request.form.get("email") or "").strip()
    write_kind = (request.form.get("write") or "").strip()
    include_floor = (request.form.get("include_floor") or "1").strip() == "1"
    if not EMAIL_RE.match(email):
        flash("Enter a valid work email.", "error")
        return redirect(url_for("operator_page"))
    if write_kind not in OPERATOR_WRITES:
        flash("Pick one write: withdraw or bind-only.", "error")
        return redirect(url_for("operator_page"))
    if not include_floor:
        flash("Weld requires monthly management. See the fee schedule.", "error")
        return redirect(url_for("operator_page"))
    if not (STRIPE_FLOOR_PRICE_ID or GATE_DEV_MODE):
        flash("Management checkout is not configured yet. Email us — weld requires management.", "error")
        return redirect(url_for("operator_page"))

    # DTCC-style immovability for ops: avoid duplicate checkout submissions.
    idempotency_key = (request.form.get("idempotency_key") or request.headers.get("Idempotency-Key") or "").strip()[:128]
    request_fingerprint = None
    if idempotency_key:
        import hashlib

        normalized_email = email.lower().strip()
        request_fingerprint = hashlib.sha256(
            f"{normalized_email}|{write_kind}|{int(include_floor)}|operator_weld_floor".encode("utf-8")
        ).hexdigest()
        existing = db.get_idempotency_record("operator_weld_floor", idempotency_key)
        if existing:
            if existing.get("request_fingerprint") != request_fingerprint:
                flash("Idempotency key reused with a different request.", "error")
                return redirect(url_for("operator_page"))
            if existing.get("redirect_url"):
                return redirect(existing["redirect_url"])
            # Fallback: safest is operator page.
            return redirect(url_for("operator_page"))

    product = "operator_weld_floor"
    amount = WELD_PRICE_CENTS + FLOOR_PRICE_CENTS
    if GATE_DEV_MODE:
        fake_session = f"dev_{uuid.uuid4().hex}"
        install_order_id = db.create_install_order(email, fake_session, amount, product=product)
        db.mark_install_paid(fake_session)
        notify.money(
            "Operator booked (dev)",
            f"{email} {product} write={write_kind} {WELD_PRICE_LABEL} + {FLOOR_PRICE_LABEL} management",
            {"email": email, "write": write_kind, "session": fake_session},
        )
        redirect_url = url_for("install_success", session_id=fake_session)
        if idempotency_key and request_fingerprint:
            db.create_idempotency_record(
                scope="operator_weld_floor",
                idempotency_key=idempotency_key,
                request_fingerprint=request_fingerprint,
                redirect_url=redirect_url,
                install_order_id=install_order_id,
            )
        return redirect(redirect_url)
    if not _operator_stripe_ready():
        flash(f"Checkout not configured. Email {CONTACT_EMAIL} with subject Operator weld.", "error")
        return redirect(url_for("operator_page"))
    line_items = [{"price": STRIPE_WELD_PRICE_ID, "quantity": 1}, {"price": STRIPE_FLOOR_PRICE_ID, "quantity": 1}]
    session_kwargs = {
        "mode": "subscription",
        "customer_email": email,
        "line_items": line_items,
        "success_url": f"{advertised_url()}/install/success?session_id={{CHECKOUT_SESSION_ID}}",
        "cancel_url": f"{advertised_url()}/operator?canceled=1",
        "after_expiration": {"recovery": {"enabled": True}},
        "metadata": {
            "product": product,
            "contact_email": email,
            "write": write_kind,
        },
        "subscription_data": {
            "metadata": {
                "product": "operator_floor",
                "contact_email": email,
                "write": write_kind,
            }
        },
    }
    checkout = stripe.checkout.Session.create(**session_kwargs)
    install_order_id = db.create_install_order(email, checkout.id, amount, product=product)
    notify.money(
        "Checkout opened — operator weld",
        f"{email} started {WELD_PRICE_LABEL} + {FLOOR_PRICE_LABEL}. Not paid yet.",
        {"email": email, "write": write_kind, "session": checkout.id},
    )
    if idempotency_key and request_fingerprint:
        db.create_idempotency_record(
            scope="operator_weld_floor",
            idempotency_key=idempotency_key,
            request_fingerprint=request_fingerprint,
            redirect_url=checkout.url,
            install_order_id=install_order_id,
        )
    return redirect(checkout.url, code=303)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""
        account = db.get_account_by_email(email)
        if not account or not check_password(password, account["password_hash"]):
            flash("Invalid email or password.", "error")
        else:
            session["account_id"] = account["id"]
            nxt = request.args.get("next") or url_for("dashboard")
            return redirect(nxt)
    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""
        if not EMAIL_RE.match(email):
            flash("Enter a valid email.", "error")
        elif len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
        elif db.get_account_by_email(email):
            flash("Account already exists. Log in instead.", "error")
        else:
            account_id = db.create_account(email, hash_password(password))
            raw_key, prefix, key_hash = generate_api_key()
            db.create_api_key(account_id, key_hash, prefix, "default")
            session["account_id"] = account_id
            session["new_api_key"] = raw_key
            return redirect(url_for("dashboard"))
    return render_template("signup.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    account = current_account()
    keys = db.list_api_keys(account["id"])
    usage = usage_payload(account["id"], account["plan"])
    new_key = session.pop("new_api_key", None)
    return render_template(
        "dashboard.html",
        account=account,
        keys=keys,
        usage=usage,
        new_key=new_key,
        stripe_publishable=STRIPE_PUBLISHABLE_KEY,
        pro_price=PRO_PRICE_LABEL,
        dev_mode=GATE_DEV_MODE,
    )


@app.route("/dashboard/keys", methods=["POST"])
@login_required
def create_key():
    account = current_account()
    label = (request.form.get("label") or "default").strip()[:64]
    raw_key, prefix, key_hash = generate_api_key()
    db.create_api_key(account["id"], key_hash, prefix, label)
    session["new_api_key"] = raw_key
    flash("New API key created. Copy it now — it won't be shown again.", "success")
    return redirect(url_for("dashboard"))


@app.route("/billing/checkout", methods=["POST"])
@login_required
def billing_checkout():
    if GATE_DEV_MODE:
        account = current_account()
        db.set_plan(account["id"], "pro")
        flash("Dev mode: upgraded to Pro.", "success")
        return redirect(url_for("dashboard"))

    if not stripe.api_key or not STRIPE_PRICE_ID:
        flash("Billing is not configured yet. Contact hello@velaru.xyz.", "error")
        return redirect(url_for("pricing"))

    account = current_account()
    customer_id = account["stripe_customer_id"]
    if not customer_id:
        customer = stripe.Customer.create(email=account["email"], metadata={"gate_account_id": account["id"]})
        customer_id = customer.id
        db.set_plan(account["id"], account["plan"], stripe_customer_id=customer_id)

    checkout = stripe.checkout.Session.create(
        customer=customer_id,
        mode="subscription",
        line_items=[{"price": STRIPE_PRICE_ID, "quantity": 1}],
        success_url=f"{advertised_url()}/dashboard?upgraded=1",
        cancel_url=f"{advertised_url()}/pricing?canceled=1",
        metadata={"gate_account_id": account["id"]},
    )
    return redirect(checkout.url, code=303)


@app.route("/billing/webhook", methods=["POST"])
def billing_webhook():
    payload = request.data
    sig = request.headers.get("Stripe-Signature", "")
    if not STRIPE_WEBHOOK_SECRET:
        return jsonify({"error": "webhook not configured"}), 500
    try:
        try:
            from gate import issuing_sig as issuing_sig_mod
        except ImportError:
            import issuing_sig as issuing_sig_mod
        event = issuing_sig_mod.construct_event(payload, sig, STRIPE_WEBHOOK_SECRET)
    except (ValueError, stripe.error.SignatureVerificationError):
        return jsonify({"error": "invalid signature"}), 400

    if event["type"] == "checkout.session.completed":
        sess = event["data"]["object"]
        product = (sess.get("metadata") or {}).get("product")
        if product == "install_sprint":
            db.mark_install_paid(sess["id"])
            email = (sess.get("metadata") or {}).get("contact_email") or sess.get("customer_email")
            notify.money(
                "CASH — 48hr install",
                f"{_collected(sess)}; list {INSTALL_PRICE_LABEL}; from {email}",
                {"email": email, "session": sess["id"], "collected_cents": sess.get("amount_total")},
            )
        elif product == "bind_room":
            db.mark_install_paid(sess["id"])
            _commit_bind_room_spend(db.get_install_order_by_session(sess["id"]))
            email = (sess.get("metadata") or {}).get("contact_email") or sess.get("customer_email")
            notify.money(
                "CASH — Bind Room",
                f"{_collected(sess)}; list {BIND_ROOM_PRICE_LABEL}; from {email}",
                {"email": email, "session": sess["id"], "collected_cents": sess.get("amount_total")},
            )
        elif product == "refusal":
            db.mark_install_paid(sess["id"])
            email = (sess.get("metadata") or {}).get("contact_email") or sess.get("customer_email")
            agent_name = (sess.get("metadata") or {}).get("agent_name") or "unnamed"
            notify.money(
                "CASH — Refusal SKU",
                f"{_collected(sess)}; list {REFUSAL_PRICE_LABEL}; from {email}; refused {agent_name!r}",
                {"email": email, "agent_name": agent_name, "session": sess["id"], "collected_cents": sess.get("amount_total")},
            )
        elif product == "diligence_deposit":
            db.mark_install_paid(sess["id"])
            email = (sess.get("metadata") or {}).get("contact_email") or sess.get("customer_email")
            notify.money(
                "CASH — diligence deposit",
                f"{_collected(sess)}; list {DILIGENCE_DEPOSIT_LABEL}; from {email}",
                {"email": email, "session": sess["id"], "collected_cents": sess.get("amount_total")},
            )
        elif product in ("operator_weld", "operator_weld_floor"):
            db.mark_install_paid(sess["id"])
            email = (sess.get("metadata") or {}).get("contact_email") or sess.get("customer_email")
            write_kind = (sess.get("metadata") or {}).get("write") or ""
            label = WELD_PRICE_LABEL + (
                f" + {FLOOR_PRICE_LABEL}" if product == "operator_weld_floor" else ""
            )
            notify.money(
                "CASH — Operator weld",
                f"{_collected(sess)}; list {label}; from {email} write={write_kind}",
                {
                    "email": email,
                    "write": write_kind,
                    "session": sess["id"],
                    "product": product,
                    "collected_cents": sess.get("amount_total"),
                },
            )
        else:
            account_id = (sess.get("metadata") or {}).get("gate_account_id")
            sub_id = sess.get("subscription")
            if account_id:
                db.set_plan(account_id, "pro", stripe_subscription_id=sub_id)
                acct = db.get_account(account_id)
                notify.money(
                    "CASH — Gate Pro",
                    f"{_collected(sess)}; list {PRO_PRICE_LABEL}; from {acct['email'] if acct else account_id}",
                    {"account_id": account_id, "subscription": sub_id, "collected_cents": sess.get("amount_total")},
                )
    elif event["type"] in ("customer.subscription.deleted", "customer.subscription.paused"):
        sub = event["data"]["object"]
        customer_id = sub.get("customer")
        with db.db() as conn:
            row = conn.execute(
                "SELECT id FROM accounts WHERE stripe_customer_id = ?", (customer_id,)
            ).fetchone()
        if row:
            db.set_plan(row["id"], "free", stripe_subscription_id=None)

    return jsonify({"received": True})


# ── Metered API (proxies Velaru) ─────────────────────────────────────────────


@app.route("/v1/fuse/lookup")
@app.route("/v1/ocsp")
@metered_api
def fuse_lookup():
    fuse_id = request.args.get("fuse_id", "").strip()
    if not fuse_id:
        return {"error": {"code": "fuse_id_required", "message": "fuse_id query param required"}}, 400
    return velaru_fuse("GET", "/api/v1/fuse/lookup", fuse_id=fuse_id, params={"fuse_id": fuse_id})


@app.route("/v1/fuse/hop", methods=["POST"])
@metered_api
def fuse_hop():
    body = request.get_json(silent=True) or {}
    fuse_id = (body.get("fuse_id") or "").strip()
    data, status, extra = velaru_fuse("POST", "/api/v1/fuse/hop", fuse_id=fuse_id or None, json=body)
    if isinstance(data, dict):
        bound.attach(data, status)
    return data, status, extra


@app.route("/v1/act", methods=["POST"])
@metered_api
def welded_act():
    """Closed world: the only Gate path that 'acts'. Hop first. DEAD/timeout never acts."""
    body = request.get_json(silent=True) or {}
    fuse_id = (body.get("fuse_id") or "").strip()
    action = (body.get("action") or "commit").strip()[:128]
    if not fuse_id:
        return {"error": {"code": "fuse_id_required", "message": "fuse_id required"}}, 400
    return run_welded_act(fuse_id, action)


@app.route("/v1/pas/bind-check", methods=["POST"])
@metered_api
def pas_bind_check():
    body, blocked, code = _pas_incoming()
    if blocked:
        return blocked, code
    data, status, extra = velaru_fuse("POST", "/pas/v1/bind-check/demo", json=body)
    if isinstance(data, dict):
        bound.attach(data, status)
    return data, status, extra


@app.route("/v1/pas/policycenter/pre-bind", methods=["POST"])
@metered_api
def pas_policycenter_pre_bind():
    body, blocked, code = _pas_incoming()
    if blocked:
        return blocked, code
    fuse_id = (body.get("fuse_id") or "").strip()
    if not fuse_id:
        return {"error": {"code": "fuse_id_required", "message": "fuse_id required"}}, 400
    body["fuse_id"] = fuse_id
    return run_policycenter_pre_bind(body, account_id=g.account_id)


@app.route("/job/v1/jobs/<job_id>/bind-only", methods=["POST"])
def policycenter_bind_only_intercept(job_id: str):
    """Guidewire Cloud API bind-only. Empty body. Ticket in headers. One write."""
    try:
        from gate import bind_only_intercept as intercept_mod
    except ImportError:
        import bind_only_intercept as intercept_mod
    body, status = intercept_mod.intercept(job_id, request.headers)
    return jsonify(body), status


@app.route("/job/v1/jobs/<job_id>/bind-and-issue", methods=["POST"])
def policycenter_bind_and_issue_refused(job_id: str):
    try:
        from gate import bind_only_intercept as intercept_mod
    except ImportError:
        import bind_only_intercept as intercept_mod
    body, status = intercept_mod.reject_other_write(
        f"/job/v1/jobs/{job_id}/bind-and-issue"
    )
    return jsonify(body), status


@app.route("/policy/v1/policies/<policy_id>/issue", methods=["POST"])
def policycenter_issue_refused(policy_id: str):
    try:
        from gate import bind_only_intercept as intercept_mod
    except ImportError:
        import bind_only_intercept as intercept_mod
    body, status = intercept_mod.reject_other_write(
        f"/policy/v1/policies/{policy_id}/issue"
    )
    return jsonify(body), status


@app.route("/v1/pas/mga-authority", methods=["POST"])
@metered_api
def pas_mga_authority():
    body, blocked, code = _pas_incoming()
    if blocked:
        return blocked, code
    fuse_id = (body.get("fuse_id") or "").strip()
    if not fuse_id:
        return {"error": {"code": "fuse_id_required", "message": "fuse_id required"}}, 400
    body["fuse_id"] = fuse_id
    return run_mga_authority(body, account_id=g.account_id)


@app.route("/v1/pas/duckcreek/pre-bind", methods=["POST"])
@metered_api
def pas_duckcreek_pre_bind():
    body, blocked, code = _pas_incoming()
    if blocked:
        return blocked, code
    fuse_id = (body.get("fuse_id") or "").strip()
    if not fuse_id:
        return {"error": {"code": "fuse_id_required", "message": "fuse_id required"}}, 400
    body["fuse_id"] = fuse_id
    return run_duckcreek_pre_bind(body, account_id=g.account_id)


@app.route("/v1/pas/bind-ticket/redeem", methods=["POST"])
@metered_api(count_usage=False)
def pas_bind_ticket_redeem():
    return _redeem_ticket_view(demo=False)


@app.route("/v1/pas/licenses/<license_id>/charge", methods=["POST"])
@metered_api(count_usage=False)
def pas_license_charge(license_id):
    return _license_charge_view(license_id, demo=False)


@app.route("/v1/pas/licenses/<license_id>/dead", methods=["POST"])
@metered_api(count_usage=False)
def pas_license_dead(license_id):
    return _license_dead_view(license_id, demo=False)


@app.route("/v1/pas/licenses/<license_id>", methods=["GET"])
@metered_api(count_usage=False)
def pas_license_snapshot(license_id):
    return _license_snapshot_view(license_id, demo=False)


@app.route("/v1/pas/bind-appendix")
@metered_api(count_usage=False)
def pas_bind_appendix():
    events = db.list_bind_events(g.account_id, limit=200)
    items = []
    for event in events:
        item = {
            "id": event["id"],
            "created_at": event["created_at"],
            "fuse_id": event["fuse_id"],
            "job_id": event["job_id"],
            "decision": event["decision"],
            "acted": event.get("acted"),
            "verify_url": event.get("verify_url"),
            "hop": event.get("hop"),
            "particular": particular.from_event(event),
        }
        items.append(item)
    return {
        "spec": "gate-bind-room-appendix-v1",
        "not_the_serff_filing": True,
        "not_a_prompt": True,
        "dated_instances": True,
        "items": items,
    }


@app.route("/v1/execute-gate", methods=["POST"])
@app.route("/v1/execute-gate/demo", methods=["POST"])
@metered_api
def execute_gate():
    path = "/api/v1/execute-gate/demo" if request.path.endswith("/demo") else "/api/v1/execute-gate"
    body = request.get_json(silent=True) or {}
    headers = {}
    for h in ("Idempotency-Key", "AGENT-DECISION-OBJECT"):
        if request.headers.get(h):
            headers[h] = request.headers[h]
    return velaru_fuse("POST", path, json=body, headers=headers)


@app.route("/v1/classify", methods=["POST"])
@metered_api
def classify():
    body = request.get_json(silent=True) or {}
    headers = {}
    if request.headers.get("Idempotency-Key"):
        headers["Idempotency-Key"] = request.headers["Idempotency-Key"]
    try:
        r = velaru_request("POST", "/api/v1/classify", json=body, headers=headers)
        return r.json(), r.status_code
    except requests.RequestException as e:
        return {"error": {"code": "upstream_error", "message": str(e)}}, 502


@app.route("/v1/me")
@metered_api(count_usage=False)
def api_me():
    usage = usage_payload(g.account_id, g.plan)
    return {
        "ok": True,
        "email": g.api_account["email"],
        "plan": g.plan,
        "usage": usage,
        "api_base": advertised_url(),
        "velaru_base": VELARU_BASE,
    }


@app.route("/google3acc411c68b1131f.html")
def google_site_verification():
    # Search Console HTML-file check. Body is the file Google asked to upload.
    body = "google-site-verification: google3acc411c68b1131f.html\n"
    return body, 200, {"Content-Type": "text/html; charset=utf-8"}


@app.route("/.well-known/visits.json")
def visits_json():
    return jsonify(db.visit_report(days=14))


@app.route("/robots.txt")
def robots():
    body = "\n".join(
        [
            "User-agent: *",
            "Allow: /",
            "Disallow: /scorecard",
            "Disallow: /proof",
            "Disallow: /runbook",
            "Disallow: /dogfood",
            "Disallow: /production-weld",
            "Disallow: /production-skin",
            "Disallow: /family",
            "Disallow: /action-os",
            "Disallow: /science",
            "Disallow: /positioning",
            "Disallow: /focus",
            "Disallow: /stack",
            "Disallow: /status",
            "Disallow: /install",
            "Disallow: /docs",
            "Disallow: /this",
            "Disallow: /bound",
            "Disallow: /only",
            "Disallow: /floor",
            "Disallow: /mass",
            "Disallow: /tattoo",
            "Disallow: /scanner",
            "Disallow: /uplink",
            "Disallow: /inhabitant",
            "Disallow: /afterward",
            "Disallow: /capture",
            "Disallow: /refusal",
            "Disallow: /signup",
            "Disallow: /login",
            "Disallow: /dashboard",
            "Disallow: /partners",
            "Disallow: /broker-relay",
            "Disallow: /for/partners",
            f"Sitemap: {advertised_url()}/sitemap.xml",
            "",
        ]
    )
    return body, 200, {"Content-Type": "text/plain"}


@app.route("/.well-known/security.txt")
def well_known_security_txt():
    body = "\n".join(
        [
            f"Contact: mailto:{CONTACT_EMAIL}",
            "Contact: mailto:demond@velaru.xyz",
            "Expires: 2027-09-12T00:00:00.000Z",
            "Preferred-Languages: en",
            f"Canonical: {advertised_url()}/.well-known/security.txt",
            f"Policy: {advertised_url()}/privacy",
            f"Acknowledgments: {advertised_url()}/trust",
            f"Signature-Audit: {advertised_url()}/.well-known/signature-audit.json",
            "",
        ]
    )
    return body, 200, {"Content-Type": "text/plain"}


@app.route("/sitemap.xml")
def sitemap():
    paths = [
        "/",
        "/operator",
        "/live",
        "/clear",
        "/seal",
        "/blotter",
        "/liquidations",
        "/.well-known/aave-v3-liquidations.json",
        "/go",
        "/never",
        "/positive-clear",
        "/scenario-3",
        "/uapa-seal",
        "/admt",
        "/trusted-contact",
        "/fednow-prepush",
        "/nacha-false-pretenses",
        "/cl7-handoff",
        "/stair",
        "/dsp-reject",
        "/register",
        "/pricing",
        "/trust",
        "/regulator",
        "/record",
        "/issuing-mouth",
        "/diligence",
        "/mcp",
        "/privacy",
        "/terms",
        "/bind-room",
        "/bind-room/job.json",
        "/demo/bind-room",
        "/verticals",
        "/industries",
        "/check",
        "/trust/corrections",
        "/trust/claims",
        "/doors",
        "/verify",
        "/v1/verify",
        "/compliance/mandate-registry",
        "/audit",
        "/start",
        "/for/operators",
        "/for/carriers",
        "/for/compliance",
        "/for/defense",
        "/for/legal",
        "/for/enterprise",
        "/.well-known/gate.json",
        "/.well-known/operator.json",
        "/.well-known/register.json",
        "/.well-known/live.json",
        "/.well-known/clear.json",
        "/.well-known/seal.json",
        "/.well-known/seal-anchor.json",
        "/.well-known/go.json",
        "/.well-known/never.json",
        "/.well-known/positive-clear.json",
        "/.well-known/scenario-3.json",
        "/.well-known/uapa-seal.json",
        "/.well-known/admt.json",
        "/.well-known/trusted-contact.json",
        "/.well-known/fednow-prepush.json",
        "/.well-known/nacha-false-pretenses.json",
        "/finding/ccb",
        "/qusfi",
        "/crin",
        "/jdx",
        "/iid",
        "/gsib",
        "/ires",
        "/pdeal",
        "/fail",
        "/far405",
        "/chips",
        "/chaps",
        "/mdb",
        "/tree",
        "/parent",
        "/mismatch",
        "/conflict",
        "/stale",
        "/open",
        "/lei",
        "/exception",
        "/uk",
        "/inc",
        "/began",
        "/theraplay",
        "/house",
        "/ceded",
        "/object",
        "/file",
        "/signature",
        "/.well-known/signature-audit.json",
        "/.well-known/finding/ccb-svo.json",
        "/.well-known/qusfi.json",
        "/.well-known/crin.json",
        "/.well-known/jdx.json",
        "/.well-known/iid.json",
        "/.well-known/gsib.json",
        "/.well-known/ires.json",
        "/.well-known/pdeal.json",
        "/.well-known/fail.json",
        "/.well-known/far405.json",
        "/.well-known/chips.json",
        "/.well-known/chaps.json",
        "/.well-known/mdb.json",
        "/.well-known/tree.json",
        "/.well-known/parent.json",
        "/.well-known/mismatch.json",
        "/.well-known/conflict.json",
        "/.well-known/stale.json",
        "/.well-known/open.json",
        "/.well-known/lei.json",
        "/.well-known/exception.json",
        "/.well-known/uk.json",
        "/.well-known/inc.json",
        "/.well-known/began.json",
        "/.well-known/theraplay.json",
        "/.well-known/house.json",
        "/.well-known/ceded.json",
        "/.well-known/object.json",
        "/.well-known/file.json",
        "/.well-known/keep.json",
        "/.well-known/security.txt",
        "/.well-known/cl7-handoff.json",
        "/.well-known/stair.json",
        "/.well-known/dsp-reject.json",
        "/.well-known/regulator.json",
        "/.well-known/ard.json",
        "/.well-known/ai-catalog.json",
        "/.well-known/mcp.json",
        "/.well-known/already-built.json",
        "/.well-known/x402.json",
        "/.well-known/legal.json",
        "/.well-known/link-graph.json",
        "/.well-known/anomaly.json",
        "/v1/playbooks",
        "/v1/vrs",
        "/v1/ontology",
        "/v1/revocation",
        "/v1/bridging",
        "/v1/live-channel",
        "/v1/pop-breaker",
        "/v1/zkml",
        "/v1/exposure-bond",
        "/v1/head-lease",
        "/v1/hinge",
        "/stranger",
        "/v1/stranger-graph",
        "/v1/media-untrusted",
        "/v1/keydir",
        "/v1/absence",
        "/v1/policy-transcript",
        "/v1/exclusive-session",
        "/v1/signing-custody",
        "/v1/link-graph",
        "/v1/anomaly-flags",
        "/.well-known/atlas.json",
        "/chain",
        "/custody-graph",
        "/rules",
        "/embed/trust.js",
        "/.well-known/agent-receipt-protocol.json",
        "/spec/agent-receipt-protocol/v0.1",
        "/map",
        "/v1-gauge",
        "/counter-case",
        "/harm",
        "/freshness",
        "/standing",
        "/board",
        "/sports",
        "/exposure",
        "/sandbox",
        "/companion",
        "/dating",
        "/ticker",
        "/wire",
        "/legit",
        "/worker",
        "/wati",
        "/radar",
        "/shifts",
        "/shadow",
        "/research/liveness",
        "/research/reverse-image",
        "/research/cv-auth",
        "/listing-anomaly",
        "/parametric",
        "/agents",
        "/cdpi",
        "/disputes",
        "/zk",
        "/agent-registration",
        "/.well-known/zk-linkage.json",
        "/.well-known/agent-registration.json",
        "/precedence",
        "/custody",
        "/openapi.json",
    ]
    urls = "".join(
        f"<url><loc>{advertised_url()}{p}</loc><changefreq>weekly</changefreq></url>" for p in paths
    )
    xml = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>'
    return xml, 200, {"Content-Type": "application/xml"}


@app.route("/llms.txt")
def llms_txt():
    lines = [
        "# Gate — Nisaba LLC",
        "",
        "> Clearance before withdraw, payout, or bind. Fail closed under uncertainty. Independent verify.",
        "",
        "This file is Gate. It is not Velaru's self-serve ladder, and it is not the only Nisaba price list.",
        "- Velaru (GAM $25 · fuse $49 · HOLD packet $149 · monitor $249/mo): https://velaru.xyz/pricing",
        "- Velaru for agents: https://velaru.xyz/llms.txt",
        "",
        f"- Home: {advertised_url()}/",
        f"- Clear (one-word settlement): {advertised_url()}/clear",
        f"- Seal (receipt holds?): {advertised_url()}/seal",
        f"- Blotter (open acts): {advertised_url()}/blotter",
        f"- Aave V3 liquidation facts (no score): {advertised_url()}/liquidations",
        f"- Seal anchor (15-minute root): {advertised_url()}/.well-known/seal-anchor.json",
        f"- Go (may this commit?): {advertised_url()}/go",
        f"- Never (already spent?): {advertised_url()}/never",
        f"- Positive Clear (may this unlock?): {advertised_url()}/positive-clear",
        f"- Scenario 3 (FIN-2016-A003): {advertised_url()}/scenario-3",
        f"- UAPA Seal (TCH post-send): {advertised_url()}/uapa-seal",
        f"- ADMT (11 CCR § 7200(b)): {advertised_url()}/admt",
        f"- Trusted Contact Hold: {advertised_url()}/trusted-contact",
        f"- FedNow/RTP Pre-push (FPC May 15 2026): {advertised_url()}/fednow-prepush",
        f"- Nacha False Pretenses (Phase 1 Mar 20 2026 / Phase 2 practical Jun 22 2026): {advertised_url()}/nacha-false-pretenses",
        f"- QUSFI lookup (Model 785 LOC issuers, not a bank score): {advertised_url()}/qusfi",
        f"- CRIN lookup (Model 785/786 reciprocal 0% vs certified reduced collateral, not a rating): {advertised_url()}/crin",
        f"- JDX lookup (NAIC Reciprocal Jurisdiction book, 2026-17-L perimeter, not a rating, proposal not in force): {advertised_url()}/jdx",
        f"- IID lookup (NAIC Quarterly Listing of Alien Insurers, surplus lines NRRA / Model 870, not a rating): {advertised_url()}/iid",
        f"- G-SIB lookup (FSB 2026 list, extra CET1 from 1 Jan 2028, not a credit score): {advertised_url()}/gsib",
        f"- IRES lookup (FSB 2026 insurers subject to resolution planning, not a G-SII, not a credit score): {advertised_url()}/ires",
        f"- Primary dealer lookup (NY Fed list, NatWest withdrew 16 Oct 2026, not a credit score): {advertised_url()}/pdeal",
        f"- Failed-bank lookup (FDIC Failed Bank List, closed charter is HALT, not a credit score): {advertised_url()}/fail",
        f"- FAR 9.405 ownership-tie (virtual-office collision is HALT, not GAO same-UEI, not a fraud finding): {advertised_url()}/far405",
        f"- CHIPS lookup (The Clearing House high-value USD participants, not a credit score): {advertised_url()}/chips",
        f"- CHAPS lookup (Bank of England high-value sterling participants, not a credit score): {advertised_url()}/chaps",
        f"- 0% MDB lookup (Basel CRE20.14 footnote 8, IDB Invest from 30 Nov 2026, not a credit score): {advertised_url()}/mdb",
        f"- Control tree (bounded QUSFI × FDIC RSSD parent, not the whole NIC dump, not a credit score): {advertised_url()}/tree",
        f"- Ultimate parent (bounded GLEIF hop, not the Golden Copy, not a credit score): {advertised_url()}/parent",
        f"- Parent mismatch (FDIC high holder vs GLEIF ultimate, not a new list, not a credit score): {advertised_url()}/mismatch",
        f"- CHIPS vs FDIC failed (finding, not a new list, not a credit score): {advertised_url()}/conflict",
        f"- QUSFI vs keep pulse (CURRENT/STALE/UNPROBED, not ingest, not a credit score): {advertised_url()}/stale",
        f"- OCC open vs QUSFI (OPEN/CLEAR, not the OCC dump, not a credit score): {advertised_url()}/open",
        f"- GLEIF LEI clock (ISSUED/LAPSED, not the Golden Copy, not a credit score): {advertised_url()}/lei",
        f"- GLEIF reporting exception vs FDIC parent (EXCEPTION/NAMED, not the Golden Copy, not a credit score): {advertised_url()}/exception",
        f"- UK provider (OpenAI Help vs EU Terms, MATCH/MISMATCH, not a catalog, not a credit score): {advertised_url()}/uk",
        f"- Stripe, Inc. vs LLC (Financial Connections leftover Inc, MATCH/MISMATCH, not a catalog, not a credit score): {advertised_url()}/inc",
        f"- Google Cloud header vs addendum (MATCH/MISMATCH, not a status dashboard, not a credit score): {advertised_url()}/began",
        f"- Thera-Play payable check (Arkansas Medicaid disbursements after AO exclusion, score 8, not a fraud finding): {advertised_url()}/theraplay",
        f"- House (this desk's names, QUSFI ON LIST is not enough, not a credit score): {advertised_url()}/house",
        f"- Ceded desk (this company's states, CRIN ON LIST in another state is not enough, not a credit score): {advertised_url()}/ceded",
        f"- Object (one paste as nodes and edges, not the receipt hop graph, not a credit score): {advertised_url()}/object",
        f"- Desk file (one paste across the live hashed books, not a credit score): {advertised_url()}/file",
        f"- CL7 AIS/ECDIS handoff Seal: {advertised_url()}/cl7-handoff",
        f"- Stair (occupied egress — we will not weld): {advertised_url()}/stair",
        f"- DSP Reject (§ 202.1104 14-day report): {advertised_url()}/dsp-reject",
        f"- Weld (checkout): {advertised_url()}/operator",
        f"- Fee schedule: {advertised_url()}/register",
        f"- Pricing: {advertised_url()}/pricing",
        f"- Trust: {advertised_url()}/trust",
        f"- Regulator verify (NAIC / HMT mapping): {advertised_url()}/regulator",
        f"- Bind Room: {advertised_url()}/bind-room",
        f"- Operator invoice: {advertised_url()}/.well-known/operator.json",
        f"- Clear JSON: {advertised_url()}/.well-known/clear.json",
        f"- Seal JSON: {advertised_url()}/.well-known/seal.json",
        f"- Go JSON: {advertised_url()}/.well-known/go.json",
        f"- Never JSON: {advertised_url()}/.well-known/never.json",
        f"- Positive Clear JSON: {advertised_url()}/.well-known/positive-clear.json",
        f"- Regulator JSON: {advertised_url()}/.well-known/regulator.json",
        f"- ARD (agent discovery, v0.91): {advertised_url()}/.well-known/ard.json",
        f"- AI Catalog (ARD predecessor path): {advertised_url()}/.well-known/ai-catalog.json",
        f"- Already built (MCP + OpenAPI + x402 + CLI): {advertised_url()}/.well-known/already-built.json",
        f"- MCP discovery: {advertised_url()}/.well-known/mcp.json",
        f"- x402 catalog: {advertised_url()}/.well-known/x402.json",
        f"- Fee schedule JSON: {advertised_url()}/.well-known/register.json",
        f"- OpenAPI: {advertised_url()}/openapi.json",
        f"- Verify: https://velaru.xyz/verify",
        "",
        "Not a seat product. Not Free/Pro. Weld + path management + bps on cleared flow.",
        "their_production stays false until a recorded third-party production weld.",
        "",
    ]
    for slug, plate in audiences.all_plates().items():
        if slug in GONE_AUDIENCE_SLUGS:
            continue
        lines.append(f"- {plate['title']}: {advertised_url()}/for/{slug} — {plate['headline']}")
    return "\n".join(lines) + "\n", 200, {"Content-Type": "text/plain; charset=utf-8"}


@app.route("/openapi.json")
def openapi():
    try:
        from gate import openapi_discovery as openapi_discovery_mod
    except ImportError:
        import openapi_discovery as openapi_discovery_mod
    return jsonify(
        openapi_discovery_mod.spec(
            advertised_url(),
            contact_email=CONTACT_EMAIL,
            payto=x402_challenge_mod.payto(),
        )
    )


@app.route("/openapi.full.json")
def openapi_full():
    return jsonify(
        {
            "openapi": "3.1.0",
            "info": {
                "title": "Gate API",
                "version": "1.0.0",
                "description": "Metered agent mortality fuse. Can this agent still act right now?",
                "contact": {"email": CONTACT_EMAIL, "url": advertised_url()},
            },
            "servers": [{"url": advertised_url(), "description": "Gate API"}],
            "x-discovery": {
                "ownershipProofs": [x402_challenge_mod.payto()] if x402_challenge_mod.payto() else [],
                "prefinality": f"{advertised_url()}/.well-known/prefinality.json",
            },
            "components": {
                "securitySchemes": {
                    "BearerAuth": {
                        "type": "http",
                        "scheme": "bearer",
                        "description": "gate_sk_live_... from dashboard",
                    }
                },
                "schemas": {
                    "FuseHopResponse": {
                        "type": "object",
                        "properties": {
                            "ok": {"type": "boolean"},
                            "fuse_id": {"type": "string"},
                            "state": {"enum": ["LIVE", "ARMED", "DEAD", "UNSIGNED"]},
                            "verdict": {"type": "boolean"},
                            "verify_url": {"type": "string", "format": "uri"},
                            "receipt_id": {"type": "string"},
                        },
                    }
                },
            },
            "paths": {
                "/v1/fuse/lookup": {
                    "get": {
                        "summary": "Fuse existence lookup",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "fuse_id",
                                "in": "query",
                                "required": True,
                                "schema": {"type": "string"},
                            }
                        ],
                        "responses": {"200": {"description": "Fuse state"}, "402": {"description": "Hop limit exceeded"}},
                    }
                },
                "/v1/fuse/hop": {
                    "post": {
                        "summary": "Pre-exec fuse hop — DEAD fails closed",
                        "security": [{"BearerAuth": []}],
                        "responses": {
                            "200": {
                                "description": "Hop result + receipt",
                                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/FuseHopResponse"}}},
                            },
                            "402": {"description": "Hop limit exceeded"},
                        },
                    }
                },
                "/v1/act": {"post": {"summary": "Welded closed-world act — hop first, DEAD never acts", "security": [{"BearerAuth": []}]}},
                "/v1/pas/bind-check": {"post": {"summary": "PAS bind ALLOW/BLOCK demo. fuse_id + job ids only.", "security": [{"BearerAuth": []}]}},
                "/v1/prefinality/evaluate": {
                    "get": {
                        "summary": "x402 payment challenge (unpaid GET)",
                        "security": [],
                        "responses": {"402": {"description": "x402 USDC payment required on Base"}},
                    },
                    "post": {
                        "summary": "Pre-finality GO/NO-GO + signed JWT receipt (x402 or rtp)",
                        "description": (
                            "Rail-agnostic clearance before irreversible commit. "
                            "Pay $0.002 USDC on Base via x402, or use Gate API key."
                        ),
                        "x-payment-info": {
                            "protocols": ["x402"],
                            "price": {"mode": "fixed", "currency": "USDC", "amount": "0.002"},
                        },
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "required": ["rail", "transfer"],
                                        "properties": {
                                            "rail": {"type": "string", "enum": ["x402", "rtp"]},
                                            "transfer": {
                                                "type": "object",
                                                "properties": {
                                                    "amount": {"type": "string"},
                                                    "currency": {"type": "string"},
                                                    "counterparty": {"type": "string"},
                                                    "routing_number": {"type": "string"},
                                                    "account_number": {"type": "string"},
                                                },
                                            },
                                            "mandate": {"type": "object"},
                                            "context": {"type": "object"},
                                        },
                                    }
                                }
                            },
                        },
                        "responses": {
                            "200": {"description": "GO + signed receipt JWT"},
                            "402": {"description": "x402 USDC payment required on Base"},
                            "403": {"description": "NO_GO — fail closed"},
                            "409": {"description": "HOLD — human review"},
                            "401": {"description": "API key or x402 payment required"},
                        },
                    }
                },
                "/v1/prefinality/verify": {"post": {"summary": "Verify pre-finality receipt JWT", "security": []}},
                "/v1/prefinality/rtp/gate": {
                    "post": {"summary": "RTP adapter — verify receipt matches payment_order before PSP create", "security": [{"BearerAuth": []}]}
                },
                "/demo/prefinality/evaluate": {"post": {"summary": "Public pre-finality demo (no key)", "security": []}},
                "/.well-known/prefinality.json": {"get": {"summary": "Pre-finality manifest (x402 + rtp rails)"}},
                "/.well-known/prefinality-jwks.json": {"get": {"summary": "Ed25519 JWKS for receipt verification"}},
                "/.well-known/build.json": {
                    "get": {"summary": "Process identity: git SHA, receipt-key fingerprint, live Merkle root. Not an HSM."}
                },
                "/v1/pas/policycenter/pre-bind": {
                    "post": {
                        "summary": "Hop then PolicyCenter next step: bind-only ticket, or raise Manual UW issue. bind-and-issue is not granted.",
                        "security": [{"BearerAuth": []}],
                    }
                },
                "/v1/pas/mga-authority": {
                    "post": {
                        "summary": "Delegated-authority check: hop + premium/line/state + Model 225 §5E 30-day commissioner notice on termination",
                        "security": [{"BearerAuth": []}],
                    }
                },
                "/v1/pas/duckcreek/pre-bind": {
                    "post": {"summary": "Duck Creek issue wrap — do not call issue if halt", "security": [{"BearerAuth": []}]}
                },
                "/v1/pas/bind-ticket/redeem": {
                    "post": {
                        "summary": "Consume a single-use bind ticket bound to one spend fingerprint. Stale/replay/wrong write/dead parent → HALT.",
                        "security": [{"BearerAuth": []}],
                    }
                },
                "/v1/pas/licenses/{license_id}/charge": {
                    "post": {
                        "summary": "CHARGE-only resurrection of a license parent. UNSIGNED/DEAD → LIVE. Not admin CHARGE. Not a second bind-only write.",
                        "security": [{"BearerAuth": []}],
                    }
                },
                "/v1/pas/licenses/{license_id}/dead": {
                    "post": {
                        "summary": "Blow the license parent. Outstanding tickets cannot redeem until CHARGE.",
                        "security": [{"BearerAuth": []}],
                    }
                },
                "/v1/pas/licenses/{license_id}": {
                    "get": {
                        "summary": "License parent snapshot. UNSIGNED until CHARGE. ARMED = LIVE with unredeemed children.",
                        "security": [{"BearerAuth": []}],
                    }
                },
                "/v1/pas/bind-appendix": {
                    "get": {"summary": "On-request examiner appendix: job_id + verify_url. Not the SERFF filing.", "security": [{"BearerAuth": []}]}
                },
                "/v1/ocsp": {"get": {"summary": "OCSP alias for fuse lookup — 503 halt if unreachable", "security": [{"BearerAuth": []}]}},
                "/v1/execute-gate/demo": {"post": {"summary": "PERMIT/DENY demo", "security": [{"BearerAuth": []}]}},
                "/v1/classify": {"post": {"summary": "Classify → signed receipt", "security": [{"BearerAuth": []}]}},
                "/v1/me": {"get": {"summary": "Key metadata + usage", "security": [{"BearerAuth": []}]}},
                "/demo/hop": {"post": {"summary": "Public demo hop (no key, rate limited)", "security": []}},
                "/demo/lookup": {"get": {"summary": "Public demo lookup", "security": []}},
                "/demo/act": {"post": {"summary": "Public welded act on drill fuse (no key)", "security": []}},
                "/demo/pas/bind-check": {"post": {"summary": "Public PAS BIND/BLOCK demo (no key)", "security": []}},
                "/demo/pas/policycenter/pre-bind": {"post": {"summary": "Public PolicyCenter pre-bind weld (no key)", "security": []}},
                "/demo/pas/mga-authority": {"post": {"summary": "Public MGA authority check (no key)", "security": []}},
                "/bind-room": {"get": {"summary": "Officer pack + appendix + weld — $1,750"}},
                "/diligence": {"get": {"summary": "Diligence — collateral, duty to defend, binder authority — $2,500 deposit"}},
                "/diligence/offer.json": {"get": {"summary": "Diligence offer machine-readable"}},
                "/diligence/one-pager.txt": {"get": {"summary": "Diligence one-pager plaintext"}},
                "/register": {"get": {"summary": "Infrastructure register. Mouth on irreversible spend. Not SaaS."}},
                "/operator": {"get": {"summary": "Weld checkout. One production write. Then max(floor, 10 bps, $0.10/hop)."}},
                "/clear": {"get": {"summary": "One-word settlement truth — FINAL / REVERSIBLE / DENIED"}},
                "/v1/clear": {"get": {"summary": "Clear API — ?rail= or ?payout_hash=", "security": []}},
                "/.well-known/clear.json": {"get": {"summary": "Clear discovery manifest"}},
                "/seal": {"get": {"summary": "One-word custody — HOLDS / BROKEN / UNSIGNED"}},
                "/v1/seal": {"get": {"summary": "Seal API — ?event_id=", "security": []}},
                "/v1/seal/job": {"get": {"summary": "GATE.SEAL(job_id). Latest print is the composite. anchor.published.locator is the Base transaction a stranger fetches.", "security": []}},
                "/.well-known/seal-anchor.json": {"get": {"summary": "How to check a seal root on Base and OpenTimestamps"}},
                "/blotter": {"get": {"summary": "Open acts with the settlement clock on the row"}},
                "/v1/blotter": {"get": {"summary": "Blotter JSON", "security": []}},
                "/.well-known/seal.json": {"get": {"summary": "Seal discovery manifest"}},
                "/go": {"get": {"summary": "One-word pre-finality — GO / NO GO / HOLD"}},
                "/v1/go": {"post": {"summary": "Go API — public demo evaluate", "security": []}},
                "/.well-known/go.json": {"get": {"summary": "Go discovery manifest"}},
                "/never": {"get": {"summary": "One-word spend exclusion — NEVER / SPENT"}},
                "/v1/never": {"get": {"summary": "Never API — ?job_id=", "security": []}},
                "/.well-known/never.json": {"get": {"summary": "Never discovery manifest"}},
                "/positive-clear": {"get": {"summary": "May this irreversible unlock proceed?"}},
                "/scenario-3": {"get": {"summary": "FIN-2016-A003 Scenario 3 check"}},
                "/uapa-seal": {"get": {"summary": "TCH UAPA post-send classification"}},
                "/admt": {"get": {"summary": "CPPA ADMT significant-decision notice Seal"}},
                "/trusted-contact": {"get": {"summary": "Unlock without sealed trusted-contact hold?"}},
                "/fednow-prepush": {"get": {"summary": "May this irrevocable FedNow/RTP push proceed? Known name≠number is NEVER (UCC 4A-207)."}},
                "/nacha-false-pretenses": {"get": {"summary": "May this ACH credit proceed under False Pretenses risk?"}},
                "/cl7-handoff": {"get": {"summary": "Was the AIS/ECDIS handoff noticed within 15 days?"}},
                "/stair": {"get": {"summary": "Occupied egress — Gate will not weld fail-closed on that door"}},
                "/dsp-reject": {
                    "get": {
                        "summary": "DOJ DSP § 202.1104 — rejected prohibited data-brokerage → 14-day NSD report?"
                    }
                },
                "/.well-known/register.json": {"get": {"summary": "Infrastructure register. Mouth + scale. Not SaaS."}},
                "/.well-known/operator.json": {"get": {"summary": "Operator invoice contract. One write. Licensed only."}},
                "/.well-known/rail-truth.json": {"get": {"summary": "Rail finality + loss oracle"}},
                "/.well-known/qusfi.json": {
                    "get": {
                        "summary": "QUSFI list dates + PDF hashes. Model 785 LOC issuers, not a bank score."
                    }
                },
                "/.well-known/crin.json": {
                    "get": {
                        "summary": "CRIN passport lists. Reciprocal 0% collateral vs certified reduced. Not a rating."
                    }
                },
                "/.well-known/jdx.json": {
                    "get": {
                        "summary": "Reciprocal and Qualified Jurisdiction PDF hashes. 2026-17-L perimeter. Not a rating. Proposal not in force."
                    }
                },
                "/.well-known/keep.json": {
                    "get": {
                        "summary": "Nisaba keep: live copy must name the current QUSFI month, not a stale one."
                    }
                },
                "/v1/qusfi": {
                    "get": {
                        "summary": "QUSFI lookup ?aba=26014685. Current vs prior list. Grandfather is Model 786 §11A(3).",
                        "security": [],
                    }
                },
                "/v1/crin": {
                    "get": {
                        "summary": "CRIN lookup ?id=RJ-1320178&state=NY. Reciprocal 0% or certified reduced. Blank state is HALT.",
                        "security": [],
                    }
                },
                "/v1/crin/check": {
                    "post": {
                        "summary": "CRIN + named state. Off book, expired, or not passported in that state is HALT. Not a rating.",
                        "security": [],
                    }
                },
                "/v1/jdx": {
                    "get": {
                        "summary": "JDX lookup ?q=Cayman+Islands. Reciprocal book or HALT. Bermuda class required. Not a rating.",
                        "security": [],
                    }
                },
                "/v1/jdx/check": {
                    "post": {
                        "summary": "JDX + optional Bermuda class and collateral words. Non-reciprocal is HALT. Proposal 2026-17-L is not in force.",
                        "security": [],
                    }
                },
                "/.well-known/iid.json": {
                    "get": {
                        "summary": "IID Quarterly Listing PDF hash. Surplus lines alien eligibility. Not a rating."
                    }
                },
                "/v1/iid": {
                    "get": {
                        "summary": "IID lookup ?q=AA-1344102. On the dated Quarterly Listing or HALT. Not a rating.",
                        "security": [],
                    }
                },
                "/v1/iid/check": {
                    "post": {
                        "summary": "IID alien insurer or Lloyd's syndicate. Off the hashed book is HALT. Not a rating.",
                        "security": [],
                    }
                },
                "/.well-known/gsib.json": {
                    "get": {
                        "summary": "FSB 2026 G-SIB PDF hash. Extra CET1 bucket from 1 January 2028. Not a credit score."
                    }
                },
                "/v1/gsib": {
                    "get": {
                        "summary": "G-SIB lookup ?q=JP+Morgan+Chase. On the hashed FSB list with bucket, or HALT. Not a credit score.",
                        "security": [],
                    }
                },
                "/v1/gsib/check": {
                    "post": {
                        "summary": "G-SIB bank name. Off the hashed FSB list is HALT. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/ires.json": {
                    "get": {
                        "summary": "FSB 2026 insurer resolution list hash. Not a G-SII. Not a credit score."
                    }
                },
                "/v1/ires": {
                    "get": {
                        "summary": "IRES lookup ?q=Athora. On the hashed FSB resolution-planning list, or HALT. Not a G-SII.",
                        "security": [],
                    }
                },
                "/v1/ires/check": {
                    "post": {
                        "summary": "Insurer name. Off the hashed FSB resolution book is HALT. Not a G-SII. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/pdeal.json": {
                    "get": {
                        "summary": "NY Fed primary-dealer list hash. NatWest withdrew 16 Oct 2026. Not a credit score."
                    }
                },
                "/v1/pdeal": {
                    "get": {
                        "summary": "Primary dealer lookup ?q=Jefferies. On the hashed NY Fed list, or HALT. Not a credit score.",
                        "security": [],
                    }
                },
                "/v1/pdeal/check": {
                    "post": {
                        "summary": "Dealer name. Off the hashed NY Fed primary-dealer list is HALT. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/fail.json": {
                    "get": {
                        "summary": "FDIC Failed Bank List hash. Closed charter is HALT. Not a credit score."
                    }
                },
                "/v1/fail": {
                    "get": {
                        "summary": "Failed-bank lookup ?q=59017. On the hashed FDIC list is HALT. Not on the book is not a pass.",
                        "security": [],
                    }
                },
                "/v1/fail/check": {
                    "post": {
                        "summary": "FDIC name or cert. Closed is HALT. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/far405.json": {
                    "get": {
                        "summary": "FAR 9.405 ownership-tie head. Virtual-office overlap is HALT. Same-UEI is GAO-26-107466, not this product."
                    }
                },
                "/v1/far405": {
                    "get": {
                        "summary": "Ownership-tie lookup ?q=WADZBN1EZ4S6. Unique virtual-office collision is HALT. Off book is not a pass.",
                        "security": [],
                    }
                },
                "/v1/far405/check": {
                    "post": {
                        "summary": "SAM exclusion versus a different paid UEI. Not a fraud finding. Not GAO same-UEI.",
                        "security": [],
                    }
                },
                "/.well-known/chips.json": {
                    "get": {
                        "summary": "CHIPS participant hash. Direct HVPS settler. Not a credit score."
                    }
                },
                "/v1/chips": {
                    "get": {
                        "summary": "CHIPS lookup ?q=0002. On the hashed book is ON LIST. Off or not unique is HALT.",
                        "security": [],
                    }
                },
                "/v1/chips/check": {
                    "post": {
                        "summary": "CHIPS routing number or name. Direct participant is ON LIST. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/chaps.json": {
                    "get": {
                        "summary": "CHAPS participant hash. Direct sterling HVPS settler. Not a credit score."
                    }
                },
                "/v1/chaps": {
                    "get": {
                        "summary": "CHAPS lookup ?q=Modulr. On the hashed Bank of England book is ON LIST. Off or not unique is HALT.",
                        "security": [],
                    }
                },
                "/v1/chaps/check": {
                    "post": {
                        "summary": "CHAPS name. Direct participant is ON LIST. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/mdb.json": {
                    "get": {
                        "summary": "Basel CRE20.14 0% MDB hash. IDB Invest from 30 Nov 2026. Not a credit score."
                    }
                },
                "/v1/mdb": {
                    "get": {
                        "summary": "0% MDB lookup ?q=World Bank. On the hashed CRE20.14 book is ON LIST. IMF is HALT.",
                        "security": [],
                    }
                },
                "/v1/mdb/check": {
                    "post": {
                        "summary": "MDB name. 0% risk-weight eligible is ON LIST. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/tree.json": {
                    "get": {
                        "summary": "Bounded QUSFI × FDIC control-tree hash. RSSD parent. Not the whole NIC dump. Not a credit score."
                    }
                },
                "/v1/tree": {
                    "get": {
                        "summary": "Control tree ?q=JPMorgan. Unique charter is ON TREE. Agribank is NOT ON BOOK. First National Bank is HALT.",
                        "security": [],
                    }
                },
                "/v1/tree/check": {
                    "post": {
                        "summary": "QUSFI name to RSSD parent. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/parent.json": {
                    "get": {
                        "summary": "Bounded GLEIF ultimate-parent hash. Not the Golden Copy. Not a credit score."
                    }
                },
                "/v1/parent": {
                    "get": {
                        "summary": "Ultimate parent ?q=JPMorgan. Unique is ON PARENT. Agribank is NOT ON BOOK.",
                        "security": [],
                    }
                },
                "/v1/parent/check": {
                    "post": {
                        "summary": "QUSFI charter to GLEIF ultimate parent. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/mismatch.json": {
                    "get": {
                        "summary": "FDIC high holder vs GLEIF ultimate parent. Finding, not a list. Not a credit score."
                    }
                },
                "/v1/mismatch": {
                    "get": {
                        "summary": "Parent compare ?q=JPMorgan. Unique on both hops is MATCH or MISMATCH. Agribank is NOT ON BOOK.",
                        "security": [],
                    }
                },
                "/v1/mismatch/check": {
                    "post": {
                        "summary": "FDIC high holder versus GLEIF ultimate parent. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/conflict.json": {
                    "get": {
                        "summary": "CHIPS participant vs FDIC failed. Finding, not a list. Not a credit score."
                    }
                },
                "/v1/conflict": {
                    "get": {
                        "summary": "CHIPS vs failed ?q=JPMorgan. Unique answers that are not both true is CLEAR.",
                        "security": [],
                    }
                },
                "/v1/conflict/check": {
                    "post": {
                        "summary": "CHIPS versus FDIC failed. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/stale.json": {
                    "get": {
                        "summary": "QUSFI paste vs keep pulse PDF hash. Not ingest. Not a credit score."
                    }
                },
                "/v1/stale": {
                    "get": {
                        "summary": "Pulse vs bound ?q=JPMorgan. CURRENT, STALE, or UNPROBED.",
                        "security": [],
                    }
                },
                "/v1/stale/check": {
                    "post": {
                        "summary": "QUSFI versus keep pulse. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/open.json": {
                    "get": {
                        "summary": "QUSFI paste vs open OCC institution action. Finding, not a dump. Not a credit score."
                    }
                },
                "/v1/open": {
                    "get": {
                        "summary": "Open OCC vs QUSFI ?q=Citibank. Unique ON LIST with an open action is OPEN.",
                        "security": [],
                    }
                },
                "/v1/open/check": {
                    "post": {
                        "summary": "Open OCC institution action versus QUSFI. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/lei.json": {
                    "get": {
                        "summary": "QUSFI paste vs GLEIF registrationStatus. ISSUED or LAPSED. Not the Golden Copy. Not a credit score."
                    }
                },
                "/v1/lei": {
                    "get": {
                        "summary": "LEI clock ?q=JPMorgan. Unique ON LIST with ISSUED is ISSUED. Peapack Private Bank is LAPSED.",
                        "security": [],
                    }
                },
                "/v1/lei/check": {
                    "post": {
                        "summary": "GLEIF registrationStatus versus QUSFI. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/exception.json": {
                    "get": {
                        "summary": "QUSFI paste vs GLEIF ultimate-parent reporting exception vs FDIC named parent. EXCEPTION or NAMED. Not the Golden Copy. Not a credit score."
                    }
                },
                "/v1/exception": {
                    "get": {
                        "summary": "Exception clock ?q=First National Bank of Omaha. Unique ON LIST with a GLEIF exception and an FDIC named parent is EXCEPTION. JPMorgan is NAMED.",
                        "security": [],
                    }
                },
                "/v1/exception/check": {
                    "post": {
                        "summary": "GLEIF reporting exception versus FDIC named parent. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/uk.json": {
                    "get": {
                        "summary": "OpenAI Help vs EU Terms provider. MATCH or MISMATCH. Not a catalog. Not a credit score."
                    }
                },
                "/v1/uk": {
                    "get": {
                        "summary": "UK provider ?q=UK. Unique UK with Help silent and Terms naming OpCo is MISMATCH. Switzerland is MATCH.",
                        "security": [],
                    }
                },
                "/v1/uk/check": {
                    "post": {
                        "summary": "OpenAI Help versus EU Terms provider. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/inc.json": {
                    "get": {
                        "summary": "Stripe consumer page vs SSA. Stripe, Inc. vs Stripe, LLC. MATCH or MISMATCH. Not a catalog. Not a credit score."
                    }
                },
                "/v1/inc": {
                    "get": {
                        "summary": "Inc clock ?q=Financial Connections. Unique leftover Stripe, Inc. is MISMATCH. Link is MATCH.",
                        "security": [],
                    }
                },
                "/v1/inc/check": {
                    "post": {
                        "summary": "Stripe, Inc. versus Stripe, LLC. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/began.json": {
                    "get": {
                        "summary": "Google Cloud header start vs addendum start. MATCH or MISMATCH. Not a status dashboard. Not a credit score."
                    }
                },
                "/v1/began": {
                    "get": {
                        "summary": "Began clock ?q=J5ia5t9p3g9Q5Wi7r8Ev. Unique header 07:42 vs addendum 07:41 is MISMATCH.",
                        "security": [],
                    }
                },
                "/v1/began/check": {
                    "post": {
                        "summary": "Google Cloud header versus addendum start. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/theraplay.json": {
                    "get": {
                        "summary": "Thera-Play payable check. OPEN or UNPAID. Disbursements, not a verdict. Not a fraud finding."
                    }
                },
                "/v1/theraplay": {
                    "get": {
                        "summary": "Thera-Play ?q=1851558738. Unique paid NPI is OPEN. Unique unpaid NPI 1104165307 is UNPAID.",
                        "security": [],
                    }
                },
                "/v1/theraplay/check": {
                    "post": {
                        "summary": "Arkansas Medicaid payable join. Not a fraud finding.",
                        "security": [],
                    }
                },
                "/.well-known/house.json": {
                    "get": {
                        "summary": "This desk's house head. QUSFI ON LIST is not enough. Not a credit score."
                    }
                },
                "/v1/house": {
                    "get": {
                        "summary": "House lookup ?seat=&q=. On this desk is ON HOUSE. Off this desk is HALT even if QUSFI is ON LIST.",
                        "security": [],
                    }
                },
                "/v1/house/put": {
                    "post": {
                        "summary": "Put a unique QUSFI ON LIST issuer on this seat. Not a credit score.",
                        "security": [],
                    }
                },
                "/v1/house/check": {
                    "post": {
                        "summary": "Check a name against this desk's house. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/ceded.json": {
                    "get": {
                        "summary": "This ceding desk's states. CRIN ON LIST in another state is not enough. Not a credit score."
                    }
                },
                "/v1/ceded": {
                    "get": {
                        "summary": "Ceded lookup ?seat=&q=. Passported in this desk's states is ON DESK. Else HALT.",
                        "security": [],
                    }
                },
                "/v1/ceded/put": {
                    "post": {
                        "summary": "Put a US state this ceding desk writes. Not a credit score.",
                        "security": [],
                    }
                },
                "/v1/ceded/check": {
                    "post": {
                        "summary": "Check a CRIN name against this desk's states. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/object.json": {
                    "get": {
                        "summary": "One paste as an object with a node per live book. Not the receipt hop graph. Not a credit score."
                    }
                },
                "/v1/object": {
                    "get": {
                        "summary": "Object lookup ?q=JPMorgan. Center node plus edges to each hashed book.",
                        "security": [],
                    }
                },
                "/v1/object/check": {
                    "post": {
                        "summary": "Build the object and stamp a receipt. Not a credit score.",
                        "security": [],
                    }
                },
                "/.well-known/file.json": {
                    "get": {
                        "summary": "Desk file head. One paste across the live hashed books. Not a credit score."
                    }
                },
                "/v1/file": {
                    "get": {
                        "summary": "Desk file lookup ?q=0002. Each book answers. Ambiguous is HALT. Off a book is not a pass.",
                        "security": [],
                    }
                },
                "/v1/file/check": {
                    "post": {
                        "summary": "One paste, every live book, one receipt. Not a credit score.",
                        "security": [],
                    }
                },
                "/v1/qusfi/diff": {
                    "get": {
                        "summary": "QUSFI dropped/added ABAs between two dated lists. Not a bank score.",
                        "security": [],
                    }
                },
                "/v1/qusfi/check": {
                    "post": {
                        "summary": "QUSFI + confirmation channel. Phone/email HALT. lloyds_fal=yes applies Y5410 six-month issuing-bank confirm (FAL, not NAIC surplus credit).",
                        "security": [],
                    }
                },
                "/.well-known/evidence-witness.json": {
                    "get": {
                        "summary": "C2SP tlog-witness origin + last stored checkpoint. Cosign is add-checkpoint, not a free sign.",
                    }
                },
                "/v1/evidence-witness/add-checkpoint": {
                    "post": {
                        "summary": "Cosign evidence checkpoint after consistency vs last stored size (C2SP tlog-witness subset).",
                        "security": [],
                    }
                },
                "/.well-known/deny-registry.json": {"get": {"summary": "Negative deny registry discovery"}},
                "/bound": {"get": {"summary": "A no that holds — narrow, enforced, provable"}},
                "/only": {"get": {"summary": "Exclusive timing — the act that never happens"}},
                "/floor": {"get": {"summary": "The floor. Unrepeatable. Not only yours. No cleverer layer."}},
                "/v1/verify": {"get": {"summary": "Public verify — re-derive hash. Key is published env, not named in the receipt.", "security": []}},
                "/this": {"get": {"summary": "A particular. Name one. Let it try to spend. Not a deeper idea."}},
                "/inhabitant": {"get": {"summary": "The someone who has to live there. They did not have to ask."}},
                "/afterward": {"get": {"summary": "Including later. Missing letter is a hole, not a spared world."}},
                "/capture": {"get": {"summary": "PolicyCenter spend writes. bind-only is already Bound."}},
                "/scanner": {"get": {"summary": "Spend protocol — the scanner. One write. Fingerprint or no print."}},
                "/uplink": {"get": {"summary": "Command radiation — may this CLTU still be radiated, in this now?"}},
                "/.well-known/spend-protocol.json": {"get": {"summary": "Public spend protocol. Implementors hash the write they forward."}},
                "/.well-known/command-radiation.json": {"get": {"summary": "Public command-radiation spec. Redeem must present UTC now."}},
                "/.well-known/license-fuse.json": {"get": {"summary": "License Fuse. Parent must be LIVE. Children cannot outlive it. CHARGE-only resurrection."}},
                "/.well-known/restraint.json": {"get": {"summary": "Inventory of production nos. HALT/BLOCK, no PII, not demo."}},
                "/.well-known/officer-attest.json": {"get": {"summary": "Officer-held receipt attest. Gate verifies; does not custody the key."}},
                "/v1/restraint/officer-attest": {
                    "get": {"summary": "Fetch officer attest by receipt_hash"},
                    "post": {"summary": "Verify officer Ed25519 over receipt_hash. Optional liveness digest. Optional Rekor."},
                },
                "/.well-known/link-graph.json": {"get": {"summary": "Item 132 — cross-receipt link graph spec"}},
                "/v1/link-graph": {"get": {"summary": "Expand ingredient/co-signer graph from a receipt, actor, or org"}},
                "/.well-known/anomaly.json": {"get": {"summary": "Item 133 — population anomaly spec. Never auto-acted."}},
                "/v1/anomaly-flags": {"get": {"summary": "Cohort sigma flags. Empty below min sample size."}},
                "/.well-known/atlas.json": {"get": {"summary": "Item 136 — MITRE ATLAS refs. Soft labels, not hash proof."}},
                "/v1/atlas-ref": {"get": {"summary": "ATLAS technique ref for a bind event_id"}},
                "/chain": {"get": {"summary": "Receipt chain explorer — signed bind events, newest first"}},
                "/v1/chain": {"get": {"summary": "Chain JSON", "security": []}},
                "/rules": {"get": {"summary": "No-code gate rules. JSON field/op/value. Not production policy."}},
                "/v1/gate-rules": {
                    "get": {"summary": "List no-code rules", "security": []},
                    "post": {"summary": "Add a no-code rule", "security": []},
                },
                "/v1/gate-rules/preview": {"post": {"summary": "Preview which rules hit a sample body", "security": []}},
                "/embed/trust.js": {"get": {"summary": "Embeddable trust widget"}},
                "/embed/trust.json": {"get": {"summary": "Widget JSON for a fuse_id", "security": []}},
                "/.well-known/agent-receipt-protocol.json": {"get": {"summary": "ARP v0.1 dated 2026-11-10"}},
                "/badge/verify.svg": {"get": {"summary": "Green/red receipt badge ?event_id=", "security": []}},
                "/map": {"get": {"summary": "Live restraint map — pan/zoom, chain edges, roles, deep links"}},
                "/v1/restraint-map": {"get": {"summary": "Restraint map JSON", "security": []}},
                "/board": {"get": {"summary": "Public agent counts. Not CDPI items 75–79."}},
                "/v1/cdpi-board": {"get": {"summary": "Event-count leaderboard", "security": []}},
                "/sports": {"get": {"summary": "Prediction-market / sports BLOCK feed"}},
                "/exposure": {"get": {"summary": "Ungated-agent exposure calculator. Not a quote."}},
                "/sandbox": {"get": {"summary": "Digital-twin dry run. No receipt written."}},
                "/v1/sandbox/twin": {"post": {"summary": "MGA rule engine against a posted hop", "security": []}},
                "/companion": {"get": {"summary": "Companion-AI receipt check. Not emergency services."}},
                "/dating": {"get": {"summary": "Dating receipt presence. Not a catfish model."}},
                "/check": {"get": {"summary": "Restraint feed plus signed liveness and self-incident receipts."}},
                "/ticker": {"get": {"summary": "Dating receipt ticker. Not a catfish detector."}},
                "/wire": {"get": {"summary": "BLOCK/HOLD/ALLOW mixed with named dockets. Not a Reuters wire."}},
                "/v1/wire": {"get": {"summary": "Wire ticker JSON. Filter with ?vertical=. Not a scrape."}},
                "/v1-gauge": {"get": {"summary": "V1-distance gauge. Remaining room before the named irreversible instant."}},
                "/legit": {"get": {"summary": "Resale legit check via receipt. Not CV."}},
                "/worker": {"get": {"summary": "Own-score event counts. Not FCRA."}},
                "/wati": {"get": {"summary": "Worker Algorithm Transparency Index (named employers only)"}},
                "/radar": {"get": {"summary": "Named AI/payment dockets. Not a live scrape."}},
                "/v1/shifts/anomaly": {"post": {"summary": "Own-shift 3-sigma flags. Never auto-acted.", "security": []}},
                "/v1/shadow": {"post": {"summary": "Crowdsourced hashed feature→outcome rows", "security": []}},
                "/research/liveness": {"get": {"summary": "Item 45 research stub — no model"}},
                "/research/reverse-image": {"get": {"summary": "Item 46 research stub — no model"}},
                "/research/cv-auth": {"get": {"summary": "Item 47 research stub — no model"}},
                "/v1/listing-anomaly": {"post": {"summary": "Price sigma on a posted series. Not CV.", "security": []}},
                "/parametric": {"get": {"summary": "No parametric product. Needs an underwriter."}},
                "/agents": {"get": {"summary": "Register a key-bound DID. Not session-scoped."}},
                "/v1/agents/register": {"post": {"summary": "Mint did:gate from a public key", "security": []}},
                "/cdpi": {"get": {"summary": "CDPI lookup. Composite null until a dispute closes."}},
                "/v1/trust-record": {"get": {"summary": "Pay-per-query trust record. Demo unkeyed.", "security": []}},
                "/disputes": {"get": {"summary": "FCRA-style dispute log. History is never erased."}},
                "/zk": {"get": {"summary": "Item 51 ZK linkage stub. built:false"}},
                "/agent-registration": {"get": {"summary": "Item 55 registration spec. Adopters empty."}},
                "/erra-curve": {"get": {"summary": "Item 118 — empty per-vertical P/R curve. Operating point null."}},
                "/v1/erra-curve": {
                    "get": {"summary": "Empty Erra curve JSON. Not ORES numbers.", "security": []},
                    "post": {"summary": "Refuses numeric precision/recall until live labels exist.", "security": []},
                },
                "/step-up": {"get": {"summary": "Item 121 — frictionless vs challenge. No ACS score."}},
                "/v1/step-up": {
                    "get": {"summary": "Step-up schema. acs is false.", "security": []},
                    "post": {"summary": "Evaluate bind step-up. Numeric ACS scores 409.", "security": []},
                },
                "/assumptions": {"get": {"summary": "Item 122 — verified receipts name their assumption set."}},
                "/ledger": {"get": {"summary": "Item 125 — per-action ledger. Points at a receipt. No rate card."}},
                "/v1/ledger": {
                    "get": {"summary": "Ledger entries", "security": []},
                    "post": {"summary": "Post a line. Same idempotency_key replays. 126–128 are 409.", "security": []},
                },
                "/calibration": {"get": {"summary": "Item 130 — Brier calibration. sample_size gates Kudurru."}},
                "/v1/calibration": {
                    "get": {"summary": "Score for ?operator_id=. feeds_kudurru false below the named floor.", "security": []},
                    "post": {"summary": "Resolve a stated_confidence against CORRECT/INCORRECT.", "security": []},
                },
                "/v1/assumptions": {
                    "post": {"summary": "Refuse verified:true without under_assumptions.", "security": []}
                },
                "/tns": {"get": {"summary": "Item 104 — T&S vertical. Provenance is not abuse. No CV."}},
                "/kudurru": {"get": {"summary": "Items 129/129b/131 — card hashes receipts. Streak policy unset."}},
                "/cases": {"get": {"summary": "Items 134–135 / 143 / 146 — workspace, OSINT corroboration, ACH gate."}},
                "/campaigns": {"get": {"summary": "Items 137/144/149 — DISARM cluster. FIMI tier waits on confounders."}},
                "/opsec": {"get": {"summary": "Items 138/145 — OPSEC reviews and canary receipts. Never scored."}},
                "/ido": {"get": {"summary": "Items 139/140 — inbound integrity and PIR/feedback. Empty list is unused."}},
                "/stix": {"get": {"summary": "Items 141/147 — STIX 2.1 export. Not TAXII."}},
                "/tlog": {"get": {"summary": "Items 150/151 — RFC 9162 tree + C2PA. Gossip is an outsider."}},
                "/v1/opsec": {
                    "get": {"summary": "Disclosure reviews. 118 banding is APPLIED.", "security": []},
                    "post": {"summary": "NSDD-298 five-step review. Incomplete 409.", "security": []},
                },
                "/v1/canary-receipts": {
                    "get": {"summary": "Decoy receipts. real_receipt_id is null.", "security": []},
                    "post": {"summary": "Plant a decoy. Distinct from bypass canaries.", "security": []},
                },
                "/v1/inbound": {
                    "get": {"summary": "Inbound integrity checks. 137 pointed inward.", "security": []},
                    "post": {"summary": "TRUSTED/QUARANTINED/REJECTED. REJECTED needs a 137 cluster.", "security": []},
                },
                "/v1/ido": {
                    "get": {"summary": "PIR catalog. Empty is an unused table.", "security": []},
                    "post": {"summary": "State a PIR. SATISFIED needs a closed 134 case.", "security": []},
                },
                "/v1/stix": {
                    "get": {"summary": "STIX 2.1 bundles. taxii is false.", "security": []},
                    "post": {"summary": "Serialize 136/137 labels. Needs receipts + a named technique.", "security": []},
                },
                "/v1/tlog": {
                    "get": {"summary": "Snapshotted RFC 9162 trees. Split-view needs gossip.", "security": []},
                    "post": {"summary": "Snapshot a Merkle tree over receipt hashes. Does not rotate 142 keys.", "security": []},
                },
                "/v1/media-provenance": {
                    "get": {"summary": "C2PA checks. Nulls when no manifest.", "security": []},
                    "post": {"summary": "Record media provenance. No CV model.", "security": []},
                },
                "/v1/playbooks": {
                    "get": {"summary": "Item 152 — reversible playbooks. No bind/liquidate action.", "security": []},
                    "post": {"summary": "Register enqueue/notify/tag/temp brake. Irreversible enum values 409.", "security": []},
                },
                "/v1/vrs": {
                    "get": {"summary": "Item 155 — empty directory is valid.", "security": []},
                    "post": {"summary": "Register a counterparty responder. Not a shared ledger.", "security": []},
                },
                "/v1/ontology": {
                    "get": {"summary": "Item 156 — declared link types. Coded resolvers stay.", "security": []},
                    "post": {"summary": "Register property_match or coded_resolver.", "security": []},
                },
                "/v1/revocation": {
                    "get": {"summary": "Item 157 — registry schema. Bit/witness check not built.", "security": []},
                    "post": {"summary": "Open a registry. Mechanism stored, not executed.", "security": []},
                },
                "/v1/bridging": {
                    "get": {"summary": "Item 158 — dormant until two reviewing orgs.", "security": []},
                    "post": {"summary": "Rate a flag from a reviewer org.", "security": []},
                },
                "/v1/live-channel": {
                    "get": {"summary": "Item 161 — callback contacts. Not ISO 30107.", "security": []},
                    "post": {"summary": "Pre-register a callback identity.", "security": []},
                },
                "/v1/pop-breaker": {
                    "get": {"summary": "Item 162 — population-velocity breaker. Not item 19.", "security": []},
                    "post": {"summary": "Name level 1/2/3 thresholds. Not traffic-tuned.", "security": []},
                },
                "/v1/zkml": {
                    "get": {"summary": "Item 153 — EZKL spike. Prover not shipped.", "security": []},
                    "post": {"summary": "Record three measurements. Invented numbers refused if omitted.", "security": []},
                },
                "/v1/exposure-bond": {
                    "get": {"summary": "Item 163 — exposure-capped permission. Not slash-after.", "security": []},
                    "post": {"summary": "Post a bond. Coverage is per attestation value_at_risk.", "security": []},
                },
                "/v1/head-lease": {
                    "get": {"summary": "Item 164 — evidence-head lease. Not bitstring/accumulator.", "security": []},
                    "post": {"summary": "Issue a short lease bound to a tree head.", "security": []},
                },
                "/v1/hinge": {
                    "get": {"summary": "Item 165 — small-N hinge. No helpfulness score.", "security": []},
                    "post": {"summary": "Rate with a falsifier. Missing falsifier 409.", "security": []},
                },
                "/v1/stranger-graph": {
                    "get": {"summary": "Item 166 — match (1 hop) or ingredient chain (2 hops). Past that 409.", "security": []},
                },
                "/v1/media-untrusted": {
                    "get": {"summary": "Item 167 — live media is not evidence. Detector not built.", "security": []},
                },
                "/v1/keydir": {
                    "get": {"summary": "R3 — signing-fingerprint directory. Not an HSM.", "security": []},
                    "post": {"summary": "Publish a fingerprint for an epoch. Equivocation is two fps.", "security": []},
                },
                "/v1/absence": {
                    "post": {"summary": "R2 — no ALLOW/LIVE for this fuse in [t0,t1]. Not ZK.", "security": []},
                },
                "/v1/policy-transcript": {
                    "get": {"summary": "R7 — policy hash. zk_circuit false.", "security": []},
                    "post": {"summary": "Replay Gate rules on public inputs. Not EZKL.", "security": []},
                },
                "/v1/exclusive-session": {
                    "post": {"summary": "R1 — compose 161/163/R2/R3/R7. write_executed always false.", "security": []},
                },
                "/v1/signing-custody": {
                    "get": {"summary": "Item 142 — single-admin online key, named honestly.", "security": []},
                    "post": {"summary": "Record a ceremony. Cannot flip hsm or quorum.", "security": []},
                },
                "/v1/export/audit-pack": {
                    "get": {
                        "summary": "SOC2/ISO-42001-style zip of receipts + Merkle proofs for from/to. Not a certificate.",
                        "security": [],
                    }
                },
                "/v1/export/stripe-dispute": {
                    "get": {
                        "summary": "One receipt + inclusion proof for card-network chargeback evidence.",
                        "security": [],
                    }
                },
                "/sdk/issuing/worker.mjs": {
                    "get": {
                        "summary": "Drop-in Cloudflare Worker for issuing_authorization.request.",
                        "security": [],
                    }
                },
                "/v1/backup/run": {
                    "post": {"summary": "Encrypted DB+Merkle snapshot to S3/R2 or GATE_BACKUP_DIR.", "security": []}
                },
                "/policies/{hash}": {
                    "get": {"summary": "Read-only ruleset for policy_version_hash (RFC 8785).", "security": []}
                },
                "/.well-known/external-sth.json": {
                    "get": {"summary": "Live root vs external GitHub STH. Not this host.", "security": []}
                },
                "/v1/campaigns": {
                    "get": {"summary": "Clusters + causal reviews. hard_binding false.", "security": []},
                    "post": {"summary": "Open SUSPECTED cluster from 132/133 sources.", "security": []},
                },
                "/v1/campaigns/fimi": {
                    "post": {"summary": "EEAS FIMI actor tier. Above unattributed needs item 144.", "security": []},
                },
                "/v1/cases": {
                    "get": {"summary": "List cases", "security": []},
                    "post": {"summary": "Open a case. Needs a hypothesis and at least one receipt or flag.", "security": []},
                },
                "/v1/osint": {
                    "get": {"summary": "OSINT corroboration. CORROBORATING_ONLY, never hash proof.", "security": []},
                    "post": {"summary": "Attach public corroboration to a case or 137 cluster.", "security": []},
                },
                "/v1/triage": {
                    "get": {"summary": "Triage queue. Severity is null until enrich.", "security": []},
                    "post": {"summary": "Ingest. Severity in the body is 409.", "security": []},
                },
                "/v1/kudurru": {"post": {"summary": "Mint a Kudurru card. streak_policy in the body is 409.", "security": []}},
                "/v1/kudurru/watch": {"post": {"summary": "CreditWatch status. Stakes 409.", "security": []}},
                "/v1/kudurru/glyph": {"post": {"summary": "Spoiler-safe glyph. No operator, no cause id.", "security": []}},
                "/v1/tns": {
                    "get": {"summary": "T&S schema. cv_model is false.", "security": []},
                    "post": {"summary": "Evaluate abuse vs generated. Flat harm_detected is 409.", "security": []},
                },
                "/harm-tiers": {"get": {"summary": "Item 120 — Thorn three-tier harm split. No detector."}},
                "/v1/harm-tiers": {
                    "get": {"summary": "Harm-tier schema. Classifier never auto-acts.", "security": []},
                    "post": {"summary": "Classify a tier. 409 if classifier auto-act is requested.", "security": []},
                },
                "/precedence": {"get": {"summary": "Regulatory precedence. First matching higher-rank rule wins."}},
                "/v1/precedence": {"post": {"summary": "Resolve which rule governs a BLOCK body", "security": []}},
                "/interlock": {"get": {"summary": "Item 119 — IEC 61511 map. SIL unset. Untested BLOCK assumed failed."}},
                "/v1/interlock": {"get": {"summary": "Interlock status JSON. sil is null until a hazard analysis exists.", "security": []}},
                "/v1/interlock/proof-test": {
                    "get": {"summary": "Logged BLOCK drills", "security": []},
                    "post": {"summary": "Run a known-BLOCK hop through triple vote and log whether it tripped.", "security": []},
                },
                "/custody": {"get": {"summary": "Specimen lineage over prev_receipt_hash"}},
                "/v1/custody": {"get": {"summary": "Chain-of-custody walk. UNSIGNED is contamination.", "security": []}},
                "/.well-known/commit-auth.json": {"get": {"summary": "Bind tickets, epoch lock, license fuse, exclusion proofs"}},
                "/.well-known/exclusion.json": {"get": {"summary": "Sorted Merkle proof this job has no redeemed spend leaf"}},
                "/.well-known/bound-answer.json": {"get": {"summary": "Bound-answer manifesto"}},
                "/.well-known/exclusive-timing.json": {"get": {"summary": "Exclusive-timing manifesto. Receipt is not the product."}},
                "/.well-known/floor.json": {"get": {"summary": "The floor. cleverer_layer is null."}},
                "/.well-known/particular.json": {"get": {"summary": "Particular manifesto. An event, not a question."}},
                "/.well-known/capture.json": {"get": {"summary": "Complete Cloud API spend map. bind-only leak."}},
                "/mcp": {"post": {"summary": "Streamable HTTP MCP — Kong / TrueFoundry / AWS AgentCore. Tools include verify_receipt.", "security": []}},
                "/health": {"get": {"summary": "Service health. 503 if production still advertises localhost."}},
                "/.well-known/gate.json": {"get": {"summary": "Agent discovery manifest"}},
                "/.well-known/ard.json": {"get": {"summary": "Agentic Resource Discovery (ARD v0.91) — MCP + x402 + prefinality"}},
                "/.well-known/ai-catalog.json": {"get": {"summary": "ARD predecessor path (same body as ard.json; Google announcement name)"}},
                "/.well-known/mcp.json": {"get": {"summary": "MCP tool discovery"}},
                "/.well-known/x402.json": {"get": {"summary": "x402 resource catalog"}},
                "/.well-known/listings.json": {"get": {"summary": "Date-all listing map (MCP, CF, x402, Guidewire, Duck Creek)"}},
            },
        }
    )


if __name__ == "__main__":
    init()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5001")), debug=GATE_DEV_MODE)
